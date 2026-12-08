"""Strict, bounded native Critic response contract; no provider dependencies."""
import json

from planforge.schemas import CriticReview, PlanCandidate


def validate_review(value: object, candidate: PlanCandidate, secret: str = "") -> bool:
    def text(v):
        return isinstance(v, str) and 0 < len(v) <= 1200 and bool(v.strip()) and v.isprintable()

    def refs(v, known):
        return (isinstance(v, list) and len(v) <= 128
                and all(isinstance(x, str) and x in known for x in v)
                and len(set(v)) == len(v))

    if not isinstance(value, dict) or set(value) != {"verdict", "summary", "findings"}:
        return False
    if value["verdict"] not in ("approve", "revise") or not text(value["summary"]):
        return False
    findings = value["findings"]
    if not isinstance(findings, list) or len(findings) > 5:
        return False
    tasks = {t["id"] for t in candidate["tasks"]}
    reqs = {r["id"] for r in candidate["requirements"]}
    for finding in findings:
        if (not isinstance(finding, dict)
                or set(finding) != {"severity","issue","recommendation","task_ids","requirement_ids"}
                or finding["severity"] not in ("major","minor")
                or not text(finding["issue"]) or not text(finding["recommendation"])
                or not refs(finding["task_ids"], tasks) or not refs(finding["requirement_ids"], reqs)):
            return False
    major = any(f["severity"] == "major" for f in findings)
    if major != (value["verdict"] == "revise"):
        return False
    return not (secret and secret in json.dumps(value, ensure_ascii=False))
