import os, sys, tempfile, pathlib
tmp = tempfile.mkdtemp()
os.environ["RESOLVEAI_DATA_DIR"] = tmp
os.environ.pop("GROQ_API_KEY", None)
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app import db

@pytest.fixture(scope="session")
def client():
    db.init_db()
    with TestClient(app) as c:
        yield c
