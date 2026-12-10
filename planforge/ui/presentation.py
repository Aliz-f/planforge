"""Local, theme-aware presentation helpers. No dynamic HTML or external assets."""
from collections import Counter
import csv
import io
import math

import streamlit as st

# Static CSS only; no model/user content is interpolated. Native widget
# labels, focus rings, color scheme and responsive behavior remain intact.
STYLE = """
<style>
.stApp [data-testid="stMainBlockContainer"] {max-width: 1320px; padding-top: 1.5rem; padding-bottom: 3rem;}
[data-testid="stSidebar"] [role="radiogroup"] {gap: .35rem;}
[data-testid="stSidebar"] [role="radiogroup"] label {padding: .28rem .4rem; border-radius: .5rem;}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {background: rgba(147,197,253,.16);}
[data-testid="stSidebar"] [data-testid="stSidebarContent"] {padding-top: .75rem;}
[data-testid="stSidebar"] [data-testid="stHeading"] h1 {color: #E8EFF8;}
[data-testid="stMetric"] {border: 1px solid rgba(127,127,127,.23); border-radius: .8rem; padding: .8rem 1rem;}
[data-testid="stMetricValue"] {font-variant-numeric: tabular-nums;}
[data-testid="stText"] pre {white-space: pre-wrap; overflow-wrap: anywhere;}
[data-testid="stSidebar"] [data-testid="stHeading"] h1 {font-size: 1.65rem; letter-spacing: -.04em;}
[data-testid="stMainBlockContainer"] h1 {font-size: clamp(2rem,4vw,2.65rem); letter-spacing: -.035em;}
[data-testid="stMainBlockContainer"] h2 {letter-spacing: -.025em;}
[data-testid="stMainBlockContainer"] [data-testid="stCaptionContainer"] {line-height: 1.45;}
[data-testid="stTabs"] [role="tablist"] {gap: .4rem; overflow-x: auto;}
[data-testid="stExpander"] {border-radius: .7rem;}
@media (max-width: 700px) {
  .stApp [data-testid="stMainBlockContainer"] {padding-top: 1rem; padding-left: 1rem; padding-right: 1rem;}
  [data-testid="stMetric"] {padding: .5rem .65rem;}
}
@media (prefers-reduced-motion: reduce) {
  .stApp * {scroll-behavior: auto !important;}
}
</style>
"""

TEMPLATES = {
    "Task manager": ("Design a local task manager with task CRUD, input validation, unit and integration tests. Prefer a simple modular monolith with SQLite. Notifications are optional.",40),
    "Booking API": ("Design a REST API for appointment booking with availability checks, prevention of duplicate bookings, authentication, input validation and tests. Prefer FastAPI and PostgreSQL.",60),
    "Knowledge assistant": ("Plan a document question-answering service with ingestion, retrieval, cited answers, evaluation and tests. Specify privacy constraints, failure handling and a local development architecture.",60),
    "Monitoring service": ("Plan a small monitoring service with metric ingestion, storage, alert rules, a dashboard and tests. Include failure handling and deployment assumptions.",50),
}


def apply_style():
    st.html(STYLE)


def heading(title,subtitle):
    st.header(title)
    st.caption(subtitle)


def number(value,suffix=""):
    return f"{value:,.1f}".removesuffix(".0")+suffix if type(value) in (int,float) and math.isfinite(value) else "Unavailable"


def plan_stats(plan):
    tasks = plan.get("tasks",[])
    reqs = plan.get("requirements",[])
    covered = {rid for task in tasks for rid in task["requirement_ids"]}
    must = [r for r in reqs if r["priority"]=="must"]
    effort = sum(t["estimated_hours"] for t in tasks)
    capacity = plan.get("capacity_hours") if "capacity_hours" in plan else (plan.get("validation") or {}).get("capacity_hours")
    return {"effort":effort,"capacity":capacity,"remaining":None if capacity is None else capacity-effort,
            "tasks":len(tasks),"requirements":len(reqs),"must":len(must),
            "must_mapped":sum(r["id"] in covered for r in must),
            "mapped":sum(r["id"] in covered for r in reqs),
            "priority_hours":{p:sum(t["estimated_hours"] for t in tasks if t["priority"]==p)
                              for p in ("must","should","could")}}


def recent_stats(rows):
    states = Counter(r["state"] for r in rows)
    return [{"State":state,"Runs":count} for state,count in sorted(states.items())]


def bar_chart(rows,category,value,*,title=None,color=None,height=220):
    if not rows:
        st.caption("No recorded values.")
        return
    encoding = {"y":{"field":category,"type":"nominal","sort":"-x"},
                "x":{"field":value,"type":"quantitative","scale":{"zero":True}},
                "tooltip":[{"field":category},{"field":value}]}
    if color:
        encoding["color"]={"field":color,"type":"nominal"}
    if value in ("Runs","Requirements"):
        encoding["x"]["axis"]={"tickMinStep":1,"format":"d"}
    spec={"data":{"values":rows},"mark":{"type":"bar","cornerRadiusEnd":4,"size":24},
          "height":min(height,max(70,36*len(rows))),"encoding":encoding}
    if title:
        spec["title"]=title
    st.vega_lite_chart(spec=spec,width="stretch")


def task_csv(tasks):
    """Spreadsheet-safe diagnostic export; preserve exact data in JSON."""
    out=io.StringIO(newline="")
    fields=("id","title","priority","estimated_hours","depends_on","requirement_ids","acceptance_criteria")
    writer=csv.writer(out)
    writer.writerow(fields)
    for task in tasks:
        row=[]
        for key in fields:
            v=task[key]
            if isinstance(v,list):
                v=" | ".join(v)
            if isinstance(v,str) and v.lstrip().startswith(("=","+","-","@","\t","\r","\n")):
                v="'"+v
            row.append(v)
        writer.writerow(row)
    return out.getvalue()


def span_timing(events):
    """Intervals only for matched observed start/end spans; never fake durations."""
    starts={}
    rows=[]
    for event in events:
        sid=event.get("span_id")
        if not sid:
            continue
        if event["kind"] in ("agent_start","tool_requested"):
            starts.setdefault(sid,event)
        if event["kind"] in ("agent_end","tool_end","tool_blocked") and sid in starts:
            start=starts.pop(sid)
            a,b=start.get("elapsed_ms"),event.get("elapsed_ms")
            if type(a) is int and type(b) is int and 0<=a<=b:
                rows.append({"Activity":f"#{start['seq']} · {start['actor']} · {start['kind']}",
                             "Start":a/1000,"End":b/1000,"Status":event["status"]})
    return rows
