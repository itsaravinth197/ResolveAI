"""ResolveAI API (FastAPI)."""
from __future__ import annotations
import os
from pathlib import Path
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from . import db, service, llm, report, documents
from .schemas import CaseIn, EvidenceItem, ReviewIn, WhatIfIn
from .sample_data import SAMPLES
from .whatif import TEMPLATES, build_items
from pydantic import BaseModel

try:  # optional .env support
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
except Exception:
    pass

from contextlib import asynccontextmanager


@asynccontextmanager
async def lifespan(_):
    db.init_db()
    yield


app = FastAPI(lifespan=lifespan, title="ResolveAI", version="1.0.0", description="Explainable multi-agent e-commerce dispute investigation")
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(","), allow_methods=["*"], allow_headers=["*"])


@app.exception_handler(service.NotFound)
async def _nf(_, e):
    from fastapi.responses import JSONResponse
    return JSONResponse(status_code=404, content=dict(detail=str(e)))


@app.exception_handler(ValueError)
async def _ve(_, e):
    from fastapi.responses import JSONResponse
    return JSONResponse(status_code=400, content=dict(detail=str(e)))


@app.get("/api/health")
def health():
    return dict(status="ok", llm_enabled=llm.enabled(), llm_provider="groq" if llm.enabled() else None, ocr_available=documents.ocr_available(), decision_engine="rule-based")


@app.get("/api/dashboard")
def dashboard():
    return service.dashboard()


@app.get("/api/samples")
def samples():
    return [dict(id=s["id"], name=s["name"], category=s["category"], summary=s["summary"], expected_outcome=s["expected_outcome"], expected_notes=s["expected_notes"], amount=s["case"]["order"]["amount"]) for s in SAMPLES]


@app.post("/api/samples/{sid}/load")
def load_sample(sid: str, investigate: bool = False):
    s = next((x for x in SAMPLES if x["id"] == sid), None)
    if not s: raise HTTPException(404, "Unknown sample")
    case = CaseIn(**s["case"]).model_dump()
    created = service.create_case(case, actor="Sample loader", source=f"sample {sid}")
    for d in s.get("documents", []):
        service.add_document(created["id"], d["filename"], d["text"].encode(), d["kind"], actor="Sample loader")
    return service.run_investigation(created["id"], trigger="initial investigation") if investigate else service.get_case(created["id"])


@app.get("/api/cases")
def cases():
    return service.list_cases()


@app.post("/api/cases", status_code=201)
def create_case(c: CaseIn):
    return service.create_case(c.model_dump())


@app.get("/api/cases/{cid}")
def get_case(cid: str):
    return service.get_case(cid)


@app.put("/api/cases/{cid}")
def update_case(cid: str, c: CaseIn):
    return service.update_case(cid, c.model_dump())


@app.delete("/api/cases/{cid}", status_code=204)
def delete_case(cid: str):
    service.delete_case(cid)


@app.post("/api/cases/{cid}/documents", status_code=201)
async def upload(cid: str, file: UploadFile = File(...), kind: str = Form("other")):
    service.load_case(cid)
    return service.add_document(cid, file.filename or "upload", await file.read(), kind)


@app.get("/api/cases/{cid}/documents/{did}/text")
def doc_text(cid: str, did: str):
    d = db.one("SELECT filename, text, extracted, warnings FROM documents WHERE id=? AND case_id=?", (did, cid))
    if not d: raise HTTPException(404, "Document not found")
    return d


@app.post("/api/cases/{cid}/investigate")
def investigate(cid: str):
    service.load_case(cid)
    return service.run_investigation(cid, trigger="manual run" if service.latest_investigation(cid) else "initial investigation", actor="Reviewer")


@app.get("/api/cases/{cid}/investigations")
def investigations(cid: str):
    service.load_case(cid)
    return [dict(id=r["id"], created_at=r["created_at"], simulated=bool(r["simulated"]), label=r["label"], trigger=r["trigger"], outcome=r["outcome"], sufficiency=r["sufficiency"])
            for r in db.rows("SELECT id,created_at,simulated,label,trigger,outcome,sufficiency FROM investigations WHERE case_id=? ORDER BY created_at, rowid", (cid,))]


@app.post("/api/cases/{cid}/evidence")
def add_evidence(cid: str, e: EvidenceItem):
    service.load_case(cid)
    return service.add_evidence(cid, e.model_dump())


@app.get("/api/whatif/templates")
def whatif_templates():
    return TEMPLATES


class SimSel(BaseModel):
    template: str
    params: dict = {}


class SimIn(BaseModel):
    selections: list[SimSel]


@app.post("/api/cases/{cid}/whatif")
def whatif(cid: str, body: SimIn):
    case = service.load_case(cid)
    ids = {t["id"] for t in TEMPLATES}
    if not body.selections or any(s.template not in ids for s in body.selections): raise HTTPException(400, "Choose at least one valid hypothetical evidence item.")
    items = build_items([s.model_dump() for s in body.selections], float(case["order"]["amount"]))
    return service.simulate(cid, items)


@app.post("/api/cases/{cid}/review")
def review(cid: str, r: ReviewIn):
    return service.review(cid, r.action, r.reviewer, r.note)


@app.get("/api/cases/{cid}/audit")
def audit(cid: str):
    service.load_case(cid)
    return dict(events=db.audit_events(cid), verification=db.verify_chain(cid))


@app.get("/api/cases/{cid}/audit/verify")
def verify(cid: str):
    service.load_case(cid)
    return db.verify_chain(cid)


@app.get("/api/cases/{cid}/report.pdf")
def report_pdf(cid: str):
    cv = service.get_case(cid)
    sims = [dict(created_at=r["created_at"], label=r["label"], outcome=r["outcome"]) for r in db.rows("SELECT created_at,label,outcome FROM investigations WHERE case_id=? AND simulated=1 ORDER BY created_at", (cid,))]
    docs = service.docs_for(cid, with_text=False)
    pdf = report.build_pdf(cv, docs, db.audit_events(cid), db.verify_chain(cid), sims)
    db.audit(cid, "Reviewer", "REPORT_GENERATED", dict(bytes=len(pdf), investigation_id=cv["investigation_id"]))
    return Response(pdf, media_type="application/pdf", headers={"Content-Disposition": f'inline; filename="ResolveAI-{cid}.pdf"'})


DIST = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{path:path}")
    def spa(path: str):
        if path.startswith("api/"):
            raise HTTPException(404, "Unknown API route")
        f = DIST / path
        return FileResponse(f if path and f.is_file() else DIST / "index.html")
