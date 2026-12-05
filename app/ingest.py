"""python -m app.ingest                         load sample jobs
python -m app.ingest greenhouse <board-token>   load a company's public Greenhouse board"""
import html
import json
import re
import sys
from pathlib import Path

import httpx

from . import db
from .schemas import Job
from .skills import extract_skills


def sample_jobs() -> list[Job]:
    return [Job(**j) for j in json.loads((Path(__file__).parent.parent / "data/jobs.json").read_text())]


def greenhouse_jobs(board: str) -> list[Job]:
    r = httpx.get(f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs",
                  params={"content": "true"}, timeout=30)
    r.raise_for_status()
    jobs = []
    for j in r.json()["jobs"]:
        text = re.sub(r"<[^>]+>", " ", html.unescape(j.get("content") or ""))
        years = re.search(r"(\d+)\+?\s*years", text.lower())
        jobs.append(Job(id=f"gh-{j['id']}", title=j["title"], company=board,
                        location=(j.get("location") or {}).get("name", ""), description=text[:4000],
                        skills=extract_skills(text), min_years=min(int(years[1]), 20) if years else 0))
    return jobs


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "greenhouse":
        print(db.sync_jobs(greenhouse_jobs(sys.argv[2]), f"greenhouse:{sys.argv[2]}"))
    else:
        print(db.sync_jobs(sample_jobs(), "sample"))
