"""python -m evals.run  : compares vector-only ranking against vector + skill reranking."""
import json
import math
import os
import tempfile
from pathlib import Path

os.environ["DB_PATH"] = str(Path(tempfile.mkdtemp()) / "eval.db")

from app import db, ingest, parsing, ranking  # noqa: E402
from app.embeddings import backend  # noqa: E402

K = 5


def ndcg(hits: list[int], total: int) -> float:
    dcg = sum(h / math.log2(i + 2) for i, h in enumerate(hits))
    ideal = sum(1 / math.log2(i + 2) for i in range(min(total, len(hits))))
    return dcg / ideal if ideal else 0


def main():
    jobs = ingest.sample_jobs()
    db.sync_jobs(jobs, "sample")
    cases = json.loads((Path(__file__).parent / "cases.json").read_text())
    print(f"embedder={backend()}, {len(jobs)} jobs, {len(cases)} cases")
    for label, use_skills in (("vector only", False), ("with reranking", True)):
        p, n = [], []
        for c in cases:
            db.save_user(c["name"], profile=parsing.rule_profile(c["resume"]))
            got = ranking.search(c["name"], limit=K, use_skills=use_skills)
            hits = [int(m.job.title in c["relevant"]) for m in got]
            total = sum(j.title in c["relevant"] for j in jobs)
            p.append(sum(hits) / K)
            n.append(ndcg(hits, total))
        print(f"{label:15} precision@{K}={sum(p)/len(p):.2f}  ndcg@{K}={sum(n)/len(n):.2f}")


if __name__ == "__main__":
    main()
