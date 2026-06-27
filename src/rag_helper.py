import re
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_FILES = [
    PROJECT_ROOT / "PROJECT_STATE.md",
    PROJECT_ROOT / "queries.txt",
    PROJECT_ROOT / "prompts" / "whatsapp_message.txt",
    PROJECT_ROOT / "src" / "pipeline_runner.py",
]


def tokenize(text: str) -> set[str]:
    return {
        token
        for token in re.findall(r"[a-zA-Z0-9_]+", text.lower())
        if len(token) > 2
    }


def chunk_text(source: Path, text: str) -> list[dict]:
    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]
    chunks = []

    for index, paragraph in enumerate(paragraphs, 1):
        chunks.append(
            {
                "source": str(source.relative_to(PROJECT_ROOT)),
                "chunk": index,
                "text": paragraph[:900],
                "tokens": tokenize(paragraph),
            }
        )

    return chunks


def load_corpus() -> list[dict]:
    corpus = []
    for source in SOURCE_FILES:
        if not source.exists():
            continue

        corpus.extend(chunk_text(source, source.read_text(encoding="utf-8", errors="ignore")))

    return corpus


def retrieve(question: str, limit: int = 3) -> list[dict]:
    question_tokens = tokenize(question)
    if not question_tokens:
        return []

    scored = []
    for chunk in load_corpus():
        overlap = question_tokens & chunk["tokens"]
        if overlap:
            scored.append((len(overlap), chunk))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [chunk for _, chunk in scored[:limit]]


def answer_question(question: str) -> dict:
    question = question.strip()
    if not question:
        return {"answer": "Ask a question about this project first.", "sources": []}

    matches = retrieve(question)
    if not matches:
        return {
            "answer": "I could not find matching context in the local project notes.",
            "sources": [],
        }

    source_names = ", ".join(match["source"] for match in matches)
    answer = (
        "Based on the retrieved project context, the most relevant notes are below. "
        f"Sources checked: {source_names}."
    )

    return {
        "answer": answer,
        "sources": [
            {
                "source": match["source"],
                "snippet": match["text"],
            }
            for match in matches
        ],
    }
