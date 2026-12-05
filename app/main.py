import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse

from . import agent, db, ingest, llm, parsing, ranking
from .embeddings import backend
from .schemas import ChatIn, Match, Profile

logging.basicConfig(level=logging.INFO)
MAX_BYTES = 5 * 1024 * 1024
UserId = Query(min_length=1, max_length=64)


@asynccontextmanager
async def lifespan(_):
    if not db.active_jobs():
        db.sync_jobs(ingest.sample_jobs(), "sample")
    yield


app = FastAPI(title="JobMatch", lifespan=lifespan)


@app.get("/")
def home():
    return FileResponse(Path(__file__).parent / "index.html")


@app.get("/health")
def health():
    return {"jobs": len(db.active_jobs()), "embedder": backend(), "llm": llm.enabled()}


@app.post("/resume", response_model=Profile)
def resume(file: UploadFile, user_id: str = UserId):
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "File is over 5 MB")
    try:
        text = parsing.read_file(file.filename or "", data)
    except Exception:
        raise HTTPException(400, "Could not read that file. Use a PDF, DOCX or TXT.")
    if not text.strip():
        raise HTTPException(400, "No text found. Scanned images are not supported.")
    profile = parsing.parse_resume(text)
    db.save_user(user_id, profile=profile)
    return profile


@app.get("/matches", response_model=list[Match])
def matches(user_id: str = UserId, query: str = "", location: str = ""):
    return ranking.search(user_id, query, location)


@app.post("/chat")
def chat(body: ChatIn):
    return {"reply": agent.respond(body.user_id, body.message)}


@app.delete("/users/{user_id}")
def delete(user_id: str):
    db.delete_user(user_id)
    return {"deleted": True}
