# JobMatch

Upload a resume, get ranked jobs with reasons, and refine them by chatting with an agent that remembers your choices.

## Run

    python -m venv .venv
    source .venv/bin/activate        # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    uvicorn app.main:app --reload    # open http://localhost:8000

## Turn on the real AI parts

Set these before starting (any OpenAI-compatible provider):

    LLM_API_KEY=...
    LLM_MODEL=...          # a model that supports tool calling
    LLM_BASE_URL=...       # only if not OpenAI

(Windows PowerShell: `$env:LLM_API_KEY="..."`)

For semantic search: `pip install sentence-transformers`, restart, then run `python -m app.ingest` to re-embed.
When an LLM is on, resume text is sent to that provider. Tell your users.

## Real jobs

    python -m app.ingest greenhouse <board-token>

The token is the last part of a company's Greenhouse careers URL. Check the terms before using the data.
Then remove the invented sample jobs:

    python -c "from app import db; db.sync_jobs([], 'sample')"

(They reload on startup only if no active jobs are left.)
To refresh daily, schedule the ingest command with cron or Windows Task Scheduler.

## Test and evaluate

    pytest
    python -m evals.run

The eval uses 210 invented jobs and 5 invented resumes. It checks the harness works; do not quote its scores
on your resume. Label 20+ real cases first.

## How it works

resume -> profile (Pydantic) -> filters (location, experience, hidden) -> top 50 by vector -> rerank by skills and saved jobs

## Docker

    docker build -t jobmatch .
    docker run -p 8000:8000 jobmatch

## Limits (good next steps)

- No login: the browser's random user id is the only protection. Add authentication before real users.
- SQLite with in-memory vector comparison suits a few thousand jobs. Next: PostgreSQL + pgvector.
- The database is lost when a container is replaced unless you mount a volume.
- No rate limiting, so a public deploy can run up your LLM bill.
- Skill list and experience detection are simple rules without an LLM.
- Plain HTML instead of React.
