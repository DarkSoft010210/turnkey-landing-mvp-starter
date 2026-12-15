"""Fictional workshop catalogue. The server owns every amount on a submitted request."""

from __future__ import annotations

import csv
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

DOCS = Path(__file__).resolve().parents[1] / "docs"
PRICES = json.loads((DOCS / "pricing.json").read_text(encoding="utf-8"))


class Configuration(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    columns: int = Field(ge=2, le=5)
    rows: int = Field(ge=2, le=5)
    doors: list[str] = Field(max_length=25)
    finish: Literal["moss", "clay", "chalk"]
    assembly: bool

    @model_validator(mode="after")
    def check_cells(self):
        valid = {f"{chr(65 + col)}{row + 1}" for col in range(self.columns) for row in range(self.rows)}
        if not set(self.doors) <= valid or len(self.doors) != len(set(self.doors)):
            raise ValueError("A door must refer to a unique cell in this configuration")
        self.doors.sort()
        return self


def calculate(config: Configuration) -> dict:
    cols, rows = config.columns, config.rows
    sizes = PRICES["module"]
    dimensions = {
        "width": cols * sizes["width"] + sizes["board"],
        "height": rows * sizes["height"] + sizes["board"] + sizes["feet"],
        "depth": sizes["depth"],
    }
    parts = [
        ("base", 1, PRICES["base"]),
        ("shelves", rows + 1, PRICES["shelfEnd"] + cols * PRICES["shelfPerColumn"]),
        ("dividers", (cols + 1) * rows, PRICES["divider"]),
        ("doors", len(config.doors), PRICES["finishes"][config.finish]["price"]),
        ("assembly", int(config.assembly), PRICES["assembly"]),
    ]
    lines = [{"id": key, "qty": qty, "unit_rub": rate, "sum_rub": qty * rate} for key, qty, rate in parts if qty]
    return {
        "revision": PRICES["revision"],
        "dimensions_cm": dimensions,
        "parts": lines,
        "total_rub": sum(item["sum_rub"] for item in lines),
    }


class WorkshopRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    request_id: UUID
    configuration: Configuration
    revision: str = Field(min_length=1, max_length=32)
    expected_rub: int = Field(strict=True, gt=0)
    name: str = Field(min_length=2, max_length=80, pattern=r"^[^\x00-\x1f]+$")
    contact: str = Field(min_length=3, max_length=120, pattern=r"^[^\x00-\x1f]+$")


class ChangedRequest(ValueError):
    """The quote has changed or the same request ID was used for a different payload."""


def save_request(path: Path, request: WorkshopRequest) -> dict:
    quote = calculate(request.configuration)
    reference = str(request.request_id)
    body = request.model_dump_json()
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path, timeout=5)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS projects (
            number INTEGER PRIMARY KEY,
            reference TEXT UNIQUE NOT NULL,
            requested TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            payload TEXT NOT NULL,
            quote TEXT NOT NULL
        )""")
        db.execute("BEGIN IMMEDIATE")
        stored = db.execute("SELECT number, payload, quote FROM projects WHERE reference = ?", (reference,)).fetchone()
        if stored:
            if stored[1] != body:
                raise ChangedRequest("This reference is already used for a different request")
            return {"number": stored[0], "quote": json.loads(stored[2]), "repeat": True}
        if quote["total_rub"] != request.expected_rub or quote["revision"] != request.revision:
            raise ChangedRequest("Recalculate using the current price list")
        inserted = db.execute(
            "INSERT INTO projects(reference, payload, quote) VALUES (?, ?, ?)",
            (reference, body, json.dumps(quote)),
        )
        return {"number": inserted.lastrowid, "quote": quote, "repeat": False}


def export_requests(source: Path, path: Path) -> int:
    def literal(text):
        return "'" + text if text.lstrip().startswith(("=", "+", "-", "@")) else text

    count = 0
    with closing(sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        rows = db.execute("SELECT number,requested,payload,quote FROM projects ORDER BY number")
        with path.open("x", encoding="utf-8-sig", newline="") as stream:
            out = csv.writer(stream, delimiter=";")
            out.writerow(
                [
                    "number",
                    "utc",
                    "name",
                    "contact",
                    "width_cm",
                    "height_cm",
                    "depth_cm",
                    "doors",
                    "finish",
                    "assembly",
                    "total_rub",
                    "revision",
                ]
            )
            for number, created, body, stored in rows:
                detail = json.loads(body)
                item, quote = detail["configuration"], json.loads(stored)
                sizes = quote["dimensions_cm"]
                out.writerow(
                    [
                        number,
                        created,
                        literal(detail["name"]),
                        literal(detail["contact"]),
                        sizes["width"],
                        sizes["height"],
                        sizes["depth"],
                        ", ".join(item["doors"]),
                        item["finish"],
                        int(item["assembly"]),
                        quote["total_rub"],
                        quote["revision"],
                    ]
                )
                count += 1
    return count
