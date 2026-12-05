import re

# canonical name -> ways people write it
SKILLS = {
    "python": ["python"], "java": ["java"], "javascript": ["javascript"],
    "typescript": ["typescript"], "react": ["react", "react.js", "reactjs"],
    "node.js": ["node.js", "nodejs"], "fastapi": ["fastapi"], "django": ["django"],
    "sql": ["sql", "mysql", "postgresql", "postgres", "sqlite"],
    "docker": ["docker"], "kubernetes": ["kubernetes", "k8s"], "aws": ["aws"],
    "git": ["git", "github"], "llm": ["llm", "llms", "large language model"],
    "agents": ["agents", "ai agent", "tool use"], "rag": ["rag", "retrieval augmented"],
    "embeddings": ["embeddings", "vector search", "semantic search"],
    "machine learning": ["machine learning"], "pytorch": ["pytorch"],
    "pandas": ["pandas"], "rest apis": ["rest api", "rest apis", "restful"],
    "spark": ["spark", "pyspark"], "figma": ["figma"], "excel": ["excel"],
}


def extract_skills(text: str) -> list[str]:
    low = text.lower()
    return sorted(
        name for name, aliases in SKILLS.items()
        if any(re.search(rf"(?<![a-z0-9]){re.escape(a)}(?![a-z0-9])", low) for a in aliases)
    )
