from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import csv
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from src.furniture import PRICES, Configuration, WorkshopRequest, calculate, export_requests, save_request
from src.server import app

client = TestClient(app)


@pytest.fixture()
def database(tmp_path):
    path = tmp_path / "workshop.sqlite3"
    original = app.state.workshop_db
    app.state.workshop_db = path
    try:
        yield path
    finally:
        app.state.workshop_db = original


def order():
    return {
        "request_id": str(uuid4()),
        "configuration": deepcopy(PRICES["default"]),
        "name": "Покупатель",
        "contact": "sample@example.test",
        "expected_rub": 31660,
        "revision": PRICES["revision"],
    }


def test_default_matches_rendered_shelving():
    config = PRICES["default"]
    result = client.post("/api/furniture/quote", json=config)
    assert result.status_code == 200
    quote = result.json()
    assert quote["total_rub"] == 31660
    assert quote["dimensions_cm"] == {"width": 162, "height": 120, "depth": 34}
    assert [p["qty"] for p in quote["parts"]] == [1, 4, 15, 4]
    assert sum(line["unit_rub"] * line["qty"] for line in quote["parts"]) == 31660


@pytest.mark.parametrize(
    "data",
    [
        {"columns": 1},
        {"columns": True},
        {"rows": 6},
        {"rows": "5"},
        {"finish": "rose"},
        {"doors": ["A1", "A1"]},
        {"doors": ["A0"]},
        {"doors": ["A4"]},
        {"doors": ["E1"]},
        {"assembly": 1},
        {"total_rub": 1},
    ],
)
def test_bad_configuration_is_rejected(data):
    response = client.post("/api/furniture/quote", json={**PRICES["default"], **data})
    assert response.status_code == 422


def test_minimum_and_maximum_sizes():
    small = Configuration(columns=2, rows=2, doors=[], finish="chalk", assembly=False)
    assert calculate(small)["total_rub"] == 12520
    full = Configuration(
        columns=5,
        rows=5,
        doors=[f"{letter}{n}" for letter in "ABCDE" for n in range(1, 6)],
        finish="clay",
        assembly=True,
    )
    total = calculate(full)
    assert total["dimensions_cm"] == {"width": 202, "height": 192, "depth": 34}
    assert total["total_rub"] == 4600 + 3520 * 6 + 580 * 30 + 2050 * 25 + 2600


@pytest.mark.parametrize("change", [{"name": "   "}, {"contact": "  "}, {"name": "A\nB"}, {"expected_rub": "1"}])
def test_empty_or_wrong_types_are_rejected(database, change):
    assert client.post("/api/furniture/requests", json={**order(), **change}).status_code == 422
    assert not database.exists()


@pytest.mark.parametrize("change", [{"expected_rub": 1}, {"revision": "old"}])
def test_a_stale_quote_is_not_saved(database, change, tmp_path):
    payload = {**order(), **change}
    assert client.post("/api/furniture/requests", json=payload).status_code == 409
    assert export_requests(database, tmp_path / "empty.csv") == 0


def test_retry_returns_one_record_and_no_contact(database, tmp_path):
    request = order()
    url = "/api/furniture/requests"
    first = client.post(url, json=request)
    assert first.status_code == 200
    assert first.json()["number"] == 1 and not first.json()["repeat"]
    request["configuration"]["doors"].reverse()
    retry = client.post(url, json=request)
    assert retry.json()["repeat"] and retry.json()["number"] == 1
    assert request["contact"] not in retry.text
    assert client.get(url).status_code in (404, 405)
    assert client.post(url, json={**request, "name": "Другой"}).status_code == 409
    target = tmp_path / "operator.csv"
    assert export_requests(database, target) == 1
    with target.open(encoding="utf-8-sig", newline="") as stream:
        row = next(csv.DictReader(stream, delimiter=";"))
        assert row["total_rub"] == "31660" and row["doors"] == "A1, B1, D1, D2"
        assert row["contact"] == request["contact"]
    with pytest.raises(FileExistsError):
        export_requests(database, target)


def test_same_reference_from_independent_connections(database, tmp_path):
    req = WorkshopRequest(**order())
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(lambda _: save_request(database, req), range(12)))
    assert {r["number"] for r in results} == {1}
    assert sum(not r["repeat"] for r in results) == 1
    assert export_requests(database, tmp_path / "result.csv") == 1


def test_saved_price_survives_catalogue_change(database, monkeypatch):
    req = WorkshopRequest(**order())
    assert save_request(database, req)["quote"]["total_rub"] == 31660
    monkeypatch.setitem(PRICES, "base", PRICES["base"] + 100)
    assert calculate(req.configuration)["total_rub"] == 31760
    assert save_request(database, req)["quote"]["total_rub"] == 31660


def test_export_preserves_formula_like_contact_as_text(database, tmp_path):
    req = WorkshopRequest(**{**order(), "contact": "=1+2"})
    save_request(database, req)
    path = tmp_path / "workshop.csv"
    export_requests(database, path)
    assert "'=1+2" in path.read_text(encoding="utf-8-sig")
