"""Turnkey Landing Page & Web MVP backend with interactive quote calculator and lead capture API."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from src.furniture import DOCS, ChangedRequest, Configuration, WorkshopRequest, calculate, save_request

app = FastAPI(title="Workshop landing and quote API", version="2.0.0")
app.state.workshop_db = Path("data/workshop.sqlite3")

LEADS: list[dict[str, Any]] = []

BASE_RATES_USD = {
    "landing": 150,
    "telegram_bot": 120,
    "ai_rag": 250,
    "scraper": 100,
}


class QuoteRequest(BaseModel):
    service: str
    include_deploy: bool = False
    urgent: bool = False


class LeadSubmission(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    name: str = Field(min_length=2, max_length=80)
    contact: str = Field(min_length=3, max_length=120)
    project_brief: str = Field(min_length=10, max_length=2000)


@app.get("/", response_class=HTMLResponse)
def landing_page() -> str:
    html = (DOCS / "index.html").read_text(encoding="utf-8")
    return html.replace('data-mode="preview"', 'data-mode="local"', 1)


@app.post("/api/furniture/quote")
def quote_furniture(req: Configuration) -> dict:
    return calculate(req)


@app.post("/api/furniture/requests")
def request_furniture(req: WorkshopRequest) -> dict:
    try:
        return save_request(app.state.workshop_db, req)
    except ChangedRequest as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.get("/legacy", response_class=HTMLResponse)
def legacy_example() -> str:
    return (Path(__file__).resolve().parent.parent / "web" / "index.html").read_text(encoding="utf-8")


@app.post("/api/quote")
def estimate_quote(req: QuoteRequest) -> dict[str, Any]:
    if req.service not in BASE_RATES_USD:
        raise HTTPException(status_code=400, detail="Unsupported service type")
    price = BASE_RATES_USD[req.service]
    if req.include_deploy:
        price += 50
    if req.urgent:
        price = int(round(price * 1.25))
    return {"service": req.service, "estimated_usd": price, "include_deploy": req.include_deploy, "urgent": req.urgent}


@app.post("/api/leads")
def submit_lead(req: LeadSubmission) -> dict[str, Any]:
    entry = {
        "id": len(LEADS) + 1,
        "name": req.name.strip(),
        "contact": req.contact.strip(),
        "project_brief": req.project_brief.strip(),
    }
    LEADS.append(entry)
    return {"ok": True, "lead_id": entry["id"]}


@app.get("/api/leads")
def list_leads() -> dict[str, Any]:
    # The public demo exposes a count, never submitted contact details.
    return {"count": len(LEADS)}


app.mount("/", StaticFiles(directory=DOCS), name="assets")
