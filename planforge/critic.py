"""Strict, bounded native Critic response contract; no provider dependencies."""
import json

from planforge.schemas import PlanCandidate


def review_errors(value: object, candidate: PlanCandidate, secret: str = "") -> list[str]:
    """Fixed diagnostic strings only; never return rejected values or field names."""
    def text(v):
        return isinstance(v, str) and 0 < len(v) <= 1200 and bool(v.strip()) and v.isprintable()

    def refs(v, known):
        return (isinstance(v, list) and len(v) <= 128
                and all(isinstance(x, str) and x in known for x in v)
                and len(set(v)) == len(v))

    if not isinstance(value, dict) or set(value) != {"verdict", "summary", "findings"}:
        return ["critic: expected exactly verdict, summary and findings"]
    if secret and secret in json.dumps(value, ensure_ascii=False):
        return ["critic: unsafe credential content"]
    errors = []
    if value["verdict"] not in ("approve", "revise"):
        errors.append("critic.verdict: expected approve or revise")
    if not text(value["summary"]):
        errors.append("critic.summary: expected nonblank printable single-line text up to 1200 characters")
    findings = value["findings"]
    if not isinstance(findings, list) or len(findings) > 5:
        return [*errors, "critic.findings: expected array of at most five findings"]
    tasks = {t["id"] for t in candidate["tasks"]}
    reqs = {r["id"] for r in candidate["requirements"]}
    major = False
    for i, finding in enumerate(findings):
        path = f"critic.findings[{i}]"
        if (not isinstance(finding, dict)
                or set(finding) != {"severity", "issue", "recommendation", "task_ids", "requirement_ids"}):
            errors.append(path + ": expected exactly severity, issue, recommendation, task_ids and requirement_ids")
            continue
        if finding["severity"] not in ("major", "minor"):
            errors.append(path + ".severity: expected major or minor")
        major = major or finding["severity"] == "major"
        for key in ("issue", "recommendation"):
            if not text(finding[key]):
                errors.append(path + "." + key + ": expected nonblank printable single-line text up to 1200 characters")
        for key, known in (("task_ids", tasks), ("requirement_ids", reqs)):
            if not refs(finding[key], known):
                errors.append(path + "." + key + ": expected unique existing IDs as an array; use [] for project-wide findings")
    if major != (value["verdict"] == "revise"):
        errors.append("critic.verdict: revise requires a major finding; approve forbids major findings")
    return errors[:16]


def validate_review(value: object, candidate: PlanCandidate, secret: str = "") -> bool:
    return not review_errors(value, candidate, secret)
