"""SQLite persistence, including the hash-chained audit log."""
from __future__ import annotations
import json, os, sqlite3, threading
from contextlib import contextmanager
from pathlib import Path
from .util import now_iso, canonical, sha256_text

DATA_DIR = Path(os.getenv("RESOLVEAI_DATA_DIR", Path(__file__).resolve().parent.parent / "data"))
DB_PATH = Path(os.getenv("RESOLVEAI_DB", DATA_DIR / "resolveai.db"))
UPLOAD_DIR = DATA_DIR / "uploads"
GENESIS = "0" * 64
_lock = threading.RLock()

SCHEMA = """
CREATE TABLE IF NOT EXISTS cases(
  id TEXT PRIMARY KEY, created_at TEXT, updated_at TEXT, title TEXT, category TEXT,
  status TEXT, review_status TEXT, data TEXT);
CREATE TABLE IF NOT EXISTS documents(
  id TEXT PRIMARY KEY, case_id TEXT, filename TEXT, kind TEXT, mime TEXT, size INTEGER,
  sha256 TEXT, stored_path TEXT, text TEXT, extracted TEXT, warnings TEXT, uploaded_at TEXT);
CREATE TABLE IF NOT EXISTS investigations(
  id TEXT PRIMARY KEY, case_id TEXT, created_at TEXT, simulated INTEGER, label TEXT,
  trigger TEXT, outcome TEXT, sufficiency TEXT, result TEXT);
CREATE TABLE IF NOT EXISTS audit_events(
  id INTEGER PRIMARY KEY AUTOINCREMENT, case_id TEXT, seq INTEGER, ts TEXT, actor TEXT,
  event_type TEXT, payload TEXT, prev_hash TEXT, hash TEXT);
CREATE INDEX IF NOT EXISTS ix_inv_case ON investigations(case_id, created_at);
CREATE INDEX IF NOT EXISTS ix_aud_case ON audit_events(case_id, seq);
CREATE INDEX IF NOT EXISTS ix_doc_case ON documents(case_id);
"""


@contextmanager
def conn():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB_PATH, timeout=30)
    c.row_factory = sqlite3.Row
    try:
        with _lock:
            yield c
            c.commit()
    finally:
        c.close()


def init_db():
    with conn() as c:
        c.executescript(SCHEMA)


def rows(sql, args=()):
    with conn() as c:
        return [dict(r) for r in c.execute(sql, args).fetchall()]


def one(sql, args=()):
    r = rows(sql, args)
    return r[0] if r else None


def execute(sql, args=()):
    with conn() as c:
        c.execute(sql, args)


# ---------------- audit chain ----------------
def _event_hash(prev: str, case_id: str, seq: int, ts: str, actor: str, etype: str, payload: dict) -> str:
    body = canonical({"case_id": case_id, "seq": seq, "ts": ts, "actor": actor, "type": etype, "payload": payload})
    return sha256_text(prev + body)


def audit(case_id: str, actor: str, event_type: str, payload: dict) -> dict:
    """Append an event; hash = SHA-256(prev_hash + canonical(event))."""
    with conn() as c:
        last = c.execute("SELECT seq, hash FROM audit_events WHERE case_id=? ORDER BY seq DESC LIMIT 1", (case_id,)).fetchone()
        seq = (last["seq"] + 1) if last else 1
        prev = last["hash"] if last else GENESIS
        ts = now_iso()
        h = _event_hash(prev, case_id, seq, ts, actor, event_type, payload)
        c.execute("INSERT INTO audit_events(case_id,seq,ts,actor,event_type,payload,prev_hash,hash) VALUES(?,?,?,?,?,?,?,?)",
                  (case_id, seq, ts, actor, event_type, json.dumps(payload, default=str), prev, h))
    return {"seq": seq, "hash": h}


def audit_events(case_id: str) -> list[dict]:
    out = rows("SELECT * FROM audit_events WHERE case_id=? ORDER BY seq", (case_id,))
    for e in out:
        e["payload"] = json.loads(e["payload"])
    return out


def verify_chain(case_id: str) -> dict:
    """Recompute every hash and cross-check stored investigation results and uploaded files.

    This detects *modification after the fact* of audit rows, stored results and files.
    It does NOT prove the original evidence was authentic when first submitted.
    """
    events = audit_events(case_id)
    prev, ok, results = GENESIS, True, []
    inv_hashes = {r["id"]: sha256_text(r["result"]) for r in rows("SELECT id, result FROM investigations WHERE case_id=?", (case_id,))}
    doc_hashes = {d["id"]: d for d in rows("SELECT id, stored_path, sha256 FROM documents WHERE case_id=?", (case_id,))}
    for e in events:
        problems = []
        if e["prev_hash"] != prev:
            problems.append("prev_hash does not match previous event")
        recomputed = _event_hash(e["prev_hash"], case_id, e["seq"], e["ts"], e["actor"], e["event_type"], e["payload"])
        if recomputed != e["hash"]:
            problems.append("event content does not match its stored hash")
        p = e["payload"]
        if e["event_type"] == "INVESTIGATION_RUN" and p.get("investigation_id"):
            if inv_hashes.get(p["investigation_id"]) != p.get("result_sha256"):
                problems.append("stored investigation result differs from the hash recorded at run time")
        if e["event_type"] == "DOCUMENT_UPLOADED" and p.get("document_id") in doc_hashes:
            d = doc_hashes[p["document_id"]]
            try:
                from .util import sha256_bytes
                if sha256_bytes(Path(d["stored_path"]).read_bytes()) != p.get("sha256"):
                    problems.append("stored file no longer matches the SHA-256 recorded at upload")
            except OSError:
                problems.append("stored file is missing")
        if problems:
            ok = False
        results.append({"seq": e["seq"], "ok": not problems, "problems": problems})
        prev = e["hash"]
    return {"valid": ok, "events": len(events), "head": prev if events else GENESIS, "details": results,
            "scope": ("Integrity check only: confirms that audit rows, stored investigation results and uploaded files "
                      "are unchanged since they were recorded. It does not prove that the evidence itself was authentic "
                      "when it was submitted.")}
