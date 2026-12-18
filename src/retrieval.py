"""Deterministic answers from reviewed, public Advantage service information."""
import json
import re
from pathlib import Path

KNOWLEDGE = json.loads(Path(__file__).with_name("knowledge.json").read_text())
CONTACT = "https://advantageaisolutions.pro/contact"
STOP_WORDS = set("what which is are the a an do does can could would you your me my i we our it to for of and about how please tell with on in as have has need want more some this that information ai advantage solutions".split())


def answer_question(question: str) -> dict:
    tokens = set(re.findall(r"[a-z0-9]+", question.lower())) - STOP_WORDS
    ranked = []
    for topic in KNOWLEDGE["topics"]:
        matches = tokens.intersection(topic["keywords"])
        # General service terms should never displace a specific question.
        score = len(matches) * (0.4 if topic["id"] == "overview" else 1)
        if score:
            ranked.append((score, topic))
    ranked.sort(key=lambda row: row[0], reverse=True)
    selected = [row[1] for row in ranked[:2] if row[0] >= ranked[0][0] * 0.75] if ranked else []
    # Quotes, scheduling and governance need their published limitations first.
    priority = ["engagement", "contact", "governance"]
    for topic_id in priority:
        match = next((topic for score, topic in ranked if topic["id"] == topic_id), None)
        if match and topic_id == "engagement":
            selected = [match] + [t for t in selected if t["id"] != topic_id][:1]
            break
    return {
        "business": KNOWLEDGE["business"],
        "answer": "\n\n".join(t["answer"] for t in selected) if selected else "I don't have verified Advantage service information that answers that question. Please request a Systems Evaluation so the team can confirm your specific requirements.",
        "supported": bool(selected),
        "mode": "curated_retrieval",
        "sources": [{"title": t["title"], "url": t["url"]} for t in selected],
        "contact_url": CONTACT,
        "knowledge_reviewed_on": KNOWLEDGE["reviewed_on"],
    }
