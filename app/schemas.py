"""Validated shapes for everything that goes in or comes out (structured outputs)."""
from pydantic import BaseModel, Field


class Profile(BaseModel):
    skills: list[str] = Field(default_factory=list)
    years_experience: float = Field(0, ge=0, le=60)
    education: list[str] = Field(default_factory=list)
    summary: str = ""


class Job(BaseModel):
    id: str
    title: str
    company: str
    location: str
    description: str
    skills: list[str] = Field(default_factory=list)
    min_years: float = 0


class Match(BaseModel):
    job: Job
    score: float
    matched_skills: list[str]
    missing_skills: list[str]
    reason: str


class ChatIn(BaseModel):
    user_id: str = Field(min_length=1, max_length=64)
    message: str = Field(min_length=1, max_length=2000)
