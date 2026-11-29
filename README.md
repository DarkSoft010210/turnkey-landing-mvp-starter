# Turnkey Landing Page & Web MVP Starter (FastAPI + Responsive UI)

![Tests](https://img.shields.io/badge/pytest-1_passed-2ea44f?style=flat-square&logo=pytest&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![HTML/CSS/JS](https://img.shields.io/badge/Responsive_UI-F7DF1E?style=flat-square)

Lightweight starter kit for **turnkey landing pages, interactive price calculators, and fast web MVPs**:
- Clean responsive landing page (`web/index.html`) with live estimate calculator.
- Validated Pydantic REST API (`src/server.py`) for quotes and inbound lead capture.

```bash
pip install -r requirements.txt pytest
pytest -v
uvicorn src.server:app --reload
```
