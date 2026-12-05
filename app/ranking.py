"""Hard filters -> vector retrieval -> rerank with skills and preferences."""
from . import db
from .embeddings import embed
from .schemas import Match


def search(user_id: str, query: str = "", location: str = "", limit: int = 10,
           use_skills: bool = True) -> list[Match]:
    profile, prefs = db.get_user(user_id)
    location = (location or prefs.get("location", "")).lower()
    hidden = set(prefs.get("hidden", []))
    saved = [j for j in (db.get_job(i) for i in prefs.get("saved", [])) if j]
    liked = {s for j in saved for s in j.skills}
    q = embed(f"{query} {profile.summary} {' '.join(profile.skills)}")

    # 1. hard requirements
    pool = [(job, vec) for job, vec in db.active_jobs()
            if job.id not in hidden
            and job.min_years <= profile.years_experience + 1
            and (not location or location in job.location.lower())]
    # 2. retrieve the 50 closest
    top = sorted(((float(q @ vec), job) for job, vec in pool), key=lambda x: -x[0])[:50]
    # 3. rerank
    out = []
    have = set(profile.skills)
    for sim, job in top:
        need = set(job.skills)
        matched, missing = sorted(need & have), sorted(need - have)
        score = sim
        if use_skills:
            overlap = len(matched) / len(need) if need else 0
            bonus = len(need & liked) / len(need) if need else 0
            score = 0.5 * sim + 0.4 * overlap + 0.1 * bonus
        # built from data, so the explanation cannot invent facts
        reason = (f"You have {len(matched)} of {len(need)} listed skills"
                  + (f" ({', '.join(matched)})" if matched else "")
                  + f". It asks for {job.min_years:g}+ years; your resume shows {profile.years_experience:g}.")
        out.append(Match(job=job, score=round(score, 4), matched_skills=matched,
                         missing_skills=missing, reason=reason))
    return sorted(out, key=lambda m: (-m.score, m.job.id))[:limit]
