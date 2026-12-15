"""Test the local request form against disposable SQLite, including a lost server response."""

from contextlib import contextmanager
import csv
import os
from pathlib import Path
import socket
import sys
from tempfile import TemporaryDirectory
import threading
import time

from playwright.sync_api import sync_playwright
import uvicorn

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.furniture import export_requests  # noqa: E402
from src.server import app  # noqa: E402


@contextmanager
def local_site(database):
    original = app.state.workshop_db
    app.state.workshop_db = database
    server = uvicorn.Server(uvicorn.Config(app, access_log=False, log_level="error", ws="none", loop="asyncio"))
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            deadline = time.monotonic() + 10
            while not server.started:
                if not thread.is_alive() or time.monotonic() >= deadline:
                    raise RuntimeError("The test server did not start")
                time.sleep(0.02)
            yield f"http://127.0.0.1:{port}/"
        finally:
            server.should_exit = True
            thread.join(5)
            app.state.workshop_db = original


def check_print_from_page(page, expected):
    assert page.is_hidden("#estimate")
    page.emulate_media(media="print")
    assert page.is_visible("#grand") and page.inner_text("#grand") == expected
    assert page.is_visible("#sketch") and page.is_hidden("#download")
    heading = page.locator("#estimate").evaluate("el => getComputedStyle(el, '::before').content")
    assert "Стык" in heading and page.get_attribute("#estimate", "data-revision") in heading
    assert page.is_hidden("#submitForm") and page.is_hidden("main")
    page.emulate_media(media="screen")
    assert page.is_hidden("#estimate") and page.is_visible("main")


def check(page, base, work):
    calls = []

    def lost_ack(route):
        calls.append(route.request.post_data_json)
        response = route.fetch()
        assert response.status == 200 and response.json()["number"] == (2 if len(calls) == 4 else 1)
        if len(calls) == 1:
            # SQLite has committed the order but the browser receives no confirmation.
            route.abort("failed")
        else:
            route.fulfill(response=response)

    page.set_default_timeout(10000)
    page.route("**/api/furniture/requests", lost_ack)
    page.goto(base)
    page.wait_for_selector(".cell")
    check_print_from_page(page, "31 660 ₽")
    page.click("#review")
    page.fill("input[name=name]", "Покупатель")
    page.fill("input[name=contact]", "buyer@example.test")
    page.click("#submit")
    page.get_by_text("Не удалось проверить сохранение", exact=False).wait_for()
    page.click("#close")
    page.click('#columns [data-choice="4"]')
    page.click("#review")
    page.fill("input[name=contact]", " buyer@example.test ")
    page.click("#submit")
    page.get_by_text("Заявка № 1 уже была сохранена", exact=False).wait_for()
    page.click("#close")
    page.check("#assembly")
    page.uncheck("#assembly")
    page.click("#review")
    page.click("#submit")
    page.get_by_text("Заявка № 1 уже была сохранена", exact=False).wait_for()
    assert len(calls) == 3 and calls[0] == calls[1] == calls[2]
    page.emulate_media(media="print")
    assert page.is_hidden("#submitForm") and page.is_visible("#grand")
    page.emulate_media(media="screen")
    page.click("#close")
    page.check("#assembly")
    check_print_from_page(page, "34 260 ₽")
    page.click("#review")
    page.click("#submit")
    page.get_by_text("Заявка № 2 сохранена локально", exact=False).wait_for()
    assert len(calls) == 4 and calls[-1]["request_id"] != calls[0]["request_id"]
    assert "buyer" not in page.url and calls[0]["request_id"] not in page.url
    page.fill("input[name=name]", "Второй покупатель")
    assert page.inner_text("#outcome") == ""
    report = work / "quotes.csv"
    assert export_requests(app.state.workshop_db, report) == 2
    with report.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter=";"))
    assert [r["total_rub"] for r in rows] == ["31660", "34260"]
    assert [r["contact"] for r in rows] == ["buyer@example.test"] * 2


def main():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("BROWSER_EXECUTABLE"))
        for width in (390, 1366):
            with TemporaryDirectory() as work, local_site(Path(work) / "workshop.db") as base:
                page = browser.new_page(viewport={"width": width, "height": 850}, reduced_motion="reduce")
                check(page, base, Path(work))
                page.close()
        browser.close()
    print("Passed: browser print, lost acknowledgement, two retries, changed quote, private contact and CSV at two widths")


if __name__ == "__main__":
    main()
