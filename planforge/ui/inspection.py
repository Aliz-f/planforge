"""Read-only projections of recorded execution, never execution or acceptance.

All input is already storage-redacted diagnostic data. No model or network call,
no recovery of omitted text, no consent or live acceptance reconstruction.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
import difflib
import json

from planforge.journal import MAX_EVENTS

TERMINAL = frozenset(("completed","incomplete","failed","timed_out","cancelled","interrupted"))
MESSAGE_KINDS = frozenset(("request","clarification","agent_start","agent_end",
                          "model_request","model_response","model_error"))
TOOL_KINDS = frozenset(("tool_requested","tool_start","tool_result","tool_end","tool_blocked"))
FEEDBACK_KINDS = frozenset(("validation","feedback","limit","error","clarification"))
USAGE_KEYS = ("input_token_count","output_token_count","total_token_count")


def mapping(value):
    return value if isinstance(value,dict) else {}


def payload(event):
    value = mapping(event.get("payload"))
    return mapping(value.get("metadata")) if value.get("omitted")=="metadata_only" else value


@dataclass
class JournalView:
    """One bounded per-session cursor; evict when the selected run changes."""
    run_id: str
    cursor: int = 0
    run: dict | None = None
    control: dict | None = None
    events: list = field(default_factory=list)
    artifacts: list = field(default_factory=list)
    more: bool = True

    def append(self,page):
        if page is None:
            self.run = None
            self.control = None
            self.events.clear()
            self.artifacts.clear()
            self.cursor = 0
            self.more = False
            return
        if page["run"]["run_id"]!=self.run_id:
            raise ValueError("Mismatched journal run")
        if page["cursor"]<self.cursor:
            raise ValueError("Invalid journal cursor")
        fresh = [e for e in page["events"] if e["seq"]>self.cursor]
        seqs = [e["seq"] for e in fresh]
        if (len(self.events)+len(fresh)>MAX_EVENTS or seqs!=sorted(set(seqs))
                or any(e["run_id"]!=self.run_id for e in fresh)
                or page["cursor"]!=(seqs[-1] if seqs else self.cursor)):
            raise ValueError("Invalid journal event page")
        new_seqs = set(seqs)
        artifacts = [a for a in page["artifacts"] if a["seq"] in new_seqs]
        if (len(artifacts)>len(fresh) or len({a["seq"] for a in artifacts})!=len(artifacts)
                or any(a["run_id"]!=self.run_id for a in artifacts)):
            raise ValueError("Invalid journal artifact page")
        self.events.extend(fresh)
        self.artifacts.extend(artifacts)
        self.cursor = page["cursor"]
        self.run = page["run"]
        self.control = page["control"]
        self.more = page["more"]

    def refresh(self,query,*,pages=4):
        # At most 400 events per refresh; retained replays may need another
        # explicit load, active runs continue through fragment polling.
        for _ in range(pages):
            self.append(query("inspection",self.run_id,self.cursor))
            if not self.more:
                break
        return self


def filtered(events,*,actors=(),kinds=(),statuses=(),search=""):
    term = search.strip().casefold()
    return [e for e in events
            if (not actors or e["actor"] in actors)
            and (not kinds or e["kind"] in kinds)
            and (not statuses or e["status"] in statuses)
            and (not term or term in json.dumps(e,ensure_ascii=False).casefold())]


def observed_spans(events,terminal=False):
    """Actual start/end span IDs and parent IDs. Missing ends stay unresolved."""
    spans = {}
    starts = {"agent_start":"agent","tool_requested":"tool"}
    ends = {"agent_end","tool_end","tool_blocked"}
    for e in events:
        sid = e.get("span_id")
        if not sid:
            continue
        if e["kind"] in starts and sid not in spans:
            spans[sid] = {"id":sid,"parent":e.get("parent_span_id"),"kind":starts[e["kind"]],
                          "actor":e["actor"],"label":payload(e).get("tool_name") or e["actor"],
                          "seq":e["seq"],"status":"end unavailable" if terminal else "open",
                          "duration_ms":None,"dispatched":None}
        if sid in spans and e["kind"] in ends:
            node = spans[sid]
            node["status"] = e["status"]
            meta = payload(e)
            node["duration_ms"] = meta.get("duration_ms")
            node["dispatched"] = meta.get("dispatched")
    return list(spans.values())


def graph_dot(spans):
    """Only application-generated node identifiers and JSON-quoted inert labels."""
    ids = {s["id"]:f"n{i}" for i,s in enumerate(spans)}
    lines = ["digraph execution {","rankdir=LR;","graph [bgcolor=transparent, ranksep=0.55];",
             'node [shape=box, style="rounded,filled", fontname=Helvetica, fontcolor="#172554"];',
             'edge [color="#64748B"];']
    for s in spans:
        label = f"{s['label']}\\n{s['status']}"
        # Graphviz interprets escapes; JSON quotes protect delimiters and
        # remove control characters. No HTML labels, URL or model syntax.
        fill = {"ok":"#DCFCE7","error":"#FEE2E2","blocked":"#FEF3C7","open":"#DBEAFE"}.get(s["status"],"#E2E8F0")
        lines.append(f'{ids[s["id"]]} [label={json.dumps(label,ensure_ascii=True)}, fillcolor="{fill}"];')
        if s["parent"] in ids:
            lines.append(f"{ids[s['parent']]} -> {ids[s['id']]};")
    return "\n".join(lines+["}"])


def observed_metrics(run,events,*,partial=False):
    """Final trusted counters win. Live counters are explicitly observed only.

    An incomplete capture or missing token field is never filled with zero.
    Live tool/model counts are requests, not charged budget consumption.
    """
    summary = mapping(run.get("summary"))
    metrics = mapping(mapping(summary.get("metadata",summary)).get("metrics"))
    if metrics:
        return {"source":"Recorded summary","metrics":metrics}
    c = Counter(e["kind"] for e in events)
    responses = [e for e in events if e["kind"]=="model_response"]
    totals = {}
    coverage = {}
    subtotal = {}
    for key in USAGE_KEYS:
        values = [payload(e).get("usage",{}) for e in responses]
        known = [v[key] for v in values if isinstance(v,dict) and type(v.get(key)) is int]
        subtotal[key] = sum(known) if known else None
        coverage[key] = {"observed_turns":len(known),"total_turns":c["model_request"]}
        totals[key] = sum(known) if known and len(known)==c["model_request"] and not partial else None
    last_charge = next((payload(e).get("counters",{}).get("charged_tool_calls")
                        for e in reversed(events) if e["kind"]=="tool_start"
                        and isinstance(payload(e).get("counters"),dict)
                        and type(payload(e)["counters"].get("charged_tool_calls")) is int),None)
    return {"source":"Observed events (partial)" if partial else "Observed events",
            "metrics":{"agent_invocations":c["agent_start"],"agent_ends":c["agent_end"],
                "agent_errors":sum(e["kind"]=="agent_end" and e["status"]=="error" for e in events),
                "model_turns":c["model_request"],"model_responses":c["model_response"],
                "model_errors":c["model_error"],"tool_requests":c["tool_requested"],
                "tool_admitted":c["tool_start"],"tool_ok":sum(e["kind"]=="tool_end" and e["status"]=="ok" for e in events),
                "tool_error":sum(e["kind"]=="tool_end" and e["status"]=="error" for e in events),
                "tool_blocked":c["tool_blocked"],"transport_attempts":c["provider_attempt"] or None,
                "transport_retries":c["provider_retry"] if c["provider_attempt"] else None,
                "validation_callbacks":c["validation"],
                "token_usage":totals,"usage_coverage":coverage,"usage_observed_subtotal":subtotal,
                "runtime_counters":{"charged_tool_calls":last_charge,"charged_model_turns":None}}}


def comparable_artifacts(artifacts):
    """Only compare visible snapshots of the same kind; never infer revisions."""
    return [a for a in artifacts if a["kind"] in ("requirements","architecture","candidate","review","plan_result")
            and a.get("omissions")==0 and a.get("payload") is not None
            and not mapping(a["payload"]).get("omitted")]


def artifact_diff(before,after,*,limit=200):
    if before["kind"]!=after["kind"] or any(a.get("omissions",0) or mapping(a.get("payload")).get("omitted")
                                           for a in (before,after)):
        raise ValueError("Comparable visible artifacts required")
    def lines(a):
        return json.dumps(a["payload"],ensure_ascii=False,sort_keys=True,indent=2).splitlines()
    result = []
    for line in difflib.unified_diff(lines(before),lines(after),fromfile=str(before["seq"]),tofile=str(after["seq"]),n=2):
        if len(result)>=limit:
            result.append("… diff truncated for display …")
            break
        result.append(line)
    return "\n".join(result) or "No visible differences."


def historical_result(view):
    """Recorded plan result for inspection, not a live receipt or save grant."""
    run = view.run or {}
    summary = mapping(run.get("summary"))
    ref = mapping(summary.get("metadata",summary)).get("result_artifact_id")
    for a in view.artifacts:
        if a["artifact_id"]==ref and a["kind"]=="plan_result":
            return a
    return None


def journal_bytes(export):
    return json.dumps(export,ensure_ascii=True,indent=2,allow_nan=False).encode("utf-8")


def journal_jsonl(export):
    """Lossless typed JSON Lines representation of the existing redacted export."""
    header = {k:v for k,v in export.items() if k not in ("events","artifacts")}
    rows = [{"type":"header","data":header}]
    rows.extend({"type":"event","data":e} for e in export["events"])
    rows.extend({"type":"artifact","data":a} for a in export["artifacts"])
    return ("\n".join(json.dumps(row,ensure_ascii=True,allow_nan=False) for row in rows)+"\n").encode("utf-8")
