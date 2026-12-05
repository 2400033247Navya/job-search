import json

import pytest
from fastapi.testclient import TestClient

from app import agent, db, ingest, llm
from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "t.db"))
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    with TestClient(app) as c:
        yield c


def upload(c, text="B.Tech. Python, FastAPI, LLM and RAG projects.", name="cv.txt"):
    return c.post("/resume?user_id=u1", files={"file": (name, text.encode())})


def test_upload_and_match(client):
    assert "python" in upload(client).json()["skills"]
    top = client.get("/matches?user_id=u1").json()
    assert top[0]["job"]["title"] == "AI Engineer"
    assert all(m["job"]["min_years"] <= 1 for m in top)


def test_bad_files(client):
    assert upload(client, name="cv.exe").status_code == 400
    assert upload(client, text="  ").status_code == 400
    assert upload(client, name="cv.pdf").status_code == 400


def test_memory_and_delete(client):
    upload(client)
    first = client.get("/matches?user_id=u1").json()[0]["job"]["id"]
    client.post("/chat", json={"user_id": "u1", "message": f"hide {first}"})
    client.post("/chat", json={"user_id": "u1", "message": "location Pune"})
    got = client.get("/matches?user_id=u1").json()
    assert first not in [m["job"]["id"] for m in got]
    assert {m["job"]["location"] for m in got} == {"Pune"}
    client.delete("/users/u1")
    assert db.get_user("u1")[1] == {}


def test_index_changes(client):
    jobs = ingest.sample_jobs()
    jobs[0].title = "Senior AI Engineer"
    stats = db.sync_jobs(jobs[:-1], "sample")
    assert stats == {"added": 0, "updated": 1, "unchanged": len(jobs) - 2, "expired": 1}
    assert db.get_job(jobs[-1].id) is None


def test_llm_tool_loop_with_fake_model(client, monkeypatch):
    replies = iter([
        {"role": "assistant", "content": None, "tool_calls": [{"id": "1", "type": "function",
         "function": {"name": "save_job", "arguments": json.dumps({"job_id": "s1"})}}]},
        {"role": "assistant", "content": "Saved."},
    ])
    monkeypatch.setattr(llm, "enabled", lambda: True)
    monkeypatch.setattr(llm, "chat", lambda *a, **k: next(replies))
    assert agent.respond("u1", "save the first one") == "Saved."
    assert db.get_user("u1")[1]["saved"] == ["s1"]
