"""Offline end-to-end execution through the real native SDK and loopback HTTP.

The local HTTP server simulates Chat Completions, including SSE specialist
streams. No external API or university credentials are used.
"""
import asyncio
from collections import Counter
from contextlib import contextmanager
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading
import time
import unittest
from unittest.mock import patch

from agent_framework.openai import OpenAIChatCompletionClient

from planforge.agents import ARCHITECT_TOOL, PLANNER_TOOL, VALIDATION_TOOL, CRITIC_TOOL
from planforge.config import Settings
from planforge.orchestration import run_plan
from test_schemas import sample


class SyntheticGateway:
    def __init__(self, scenario="success"):
        self.scenario = scenario
        self.candidate = sample()
        self.candidate["deferred_requirements"][0]["reason"] = "Not scheduled in the proposed tasks; review before implementation."
        self.validation_schema = None
        self.requests = Counter()
        self.tool_results = []
        self.failure = None
        self.reference = None
        self.received_refs = []
        self.supervisor_messages = []
        self.planner_messages = []
        self.architect_messages = []
        self.critic_messages = []
        self.critic_tool_names = []
        self.stream_usage = False
        self.wire_requests = 0
        self.faults = {}
        self.advisory = False
        self.rag_queries = []
        self.memory_calls = []
        self.rag_cite = False
        self.rag_inline_citation = False
        self.rag_tool_schemas = []
        self.advisory_status_calls = 1
        self.advisory_malformed = False
        self.advisory_coverage_sequence = []
        self.estimate_revision = None
        self.arrival_times = []
        if scenario in ("scope_reduce","scope_blocked","critic_scope","critic_echo_scope"):
            self.candidate["requirements"][1]["description"] = "Send email reminders"
            self.candidate["architecture"]["components"][0]["requirement_ids"].append("R2")
            self.candidate["tasks"].append({
                "id":"T2","title":"Implement reminders","estimated_hours":4,
                "priority":"should","depends_on":["T1"],"requirement_ids":["R2"],
                "acceptance_criteria":["Reminder sent"],
            })
            self.candidate["deferred_requirements"] = []
            if scenario == "scope_blocked":
                self.candidate["tasks"][0]["depends_on"] = ["T2"]
                self.candidate["tasks"][1]["depends_on"] = []
        if scenario in ("coverage_mandatory","fallback_missing_must"):
            self.candidate["requirements"][1]["priority"] = "must"
            self.candidate["architecture"]["components"][0]["requirement_ids"].append("R2")
            self.candidate["tasks"].append({
                "id":"T2","title":"Implement reminders","estimated_hours":2,
                "priority":"must","depends_on":["T1"],"requirement_ids":["R2"],
                "acceptance_criteria":["Reminder sent"],
            })
            self.candidate["deferred_requirements"] = []

    @staticmethod
    def tool_args(candidate):
        return {key: candidate[key] for key in ("requirements", "assumptions", "tasks", "decisions")}

    def reply(self, body):
        names = {t["function"]["name"] for t in body.get("tools", [])}
        role = "supervisor" if ARCHITECT_TOOL in names else "planner" if VALIDATION_TOOL in names else "critic" if any("Independent PlanCritic" in str(m.get("content")) for m in body["messages"] if m["role"]=="system") else "architect"
        if role == "planner":
            self.validation_schema = next(t["function"]["parameters"] for t in body["tools"] if t["function"]["name"] == VALIDATION_TOOL)
        self.requests[role] += 1
        n = self.requests[role]
        messages = body["messages"]
        if role == "critic":
            self.critic_messages.append(messages)
            self.critic_tool_names.append(names)
        if role == "architect":
            self.architect_messages.append(messages)
            self.rag_tool_schemas.append(body.get("tools", []))
        if role == "planner":
            self.planner_messages.append(messages)
        if role == "supervisor":
            self.supervisor_messages.append(messages)
            if self.scenario == "clarification" and n > 1:
                n -= 1  # first supervisor request was a separate clarification turn
        for message in messages:
            if message["role"] == "tool":
                content = message.get("content")
                self.tool_results.append(content)
                if isinstance(content, str):
                    try:
                        parsed = json.loads(content)
                        if isinstance(parsed, dict) and isinstance(parsed.get("candidate_ref"), str):
                            self.reference = parsed["candidate_ref"]
                            if self.reference not in self.received_refs:
                                self.received_refs.append(self.reference)
                    except ValueError:
                        pass
        c = self.candidate
        call = None
        text = None
        if role == "supervisor" and self.memory_calls:
            if n <= len(self.memory_calls):
                call = self.memory_calls[n-1]
            else:
                n -= len(self.memory_calls)
        if role == "architect" and self.rag_queries:
            if self.rag_cite:
                for message in messages:
                    if message["role"] == "tool" and isinstance(message.get("content"), str):
                        try:
                            result = json.loads(message["content"])
                            if isinstance(result, dict) and result.get("ok") is True and "chunks" in result:
                                c["architecture"]["source_ids"] = [row["id"] for row in result["chunks"][:1]]
                                if self.rag_inline_citation and c["architecture"]["source_ids"]:
                                    ident = c["architecture"]["source_ids"][0]
                                    c["architecture"]["rationale"] = f"Small local application (R1). Recorded reference [{ident}]."
                        except (ValueError, KeyError, TypeError):
                            pass
            if n <= len(self.rag_queries):
                call = ("search_knowledge", self.rag_queries[n-1])
            else:
                n -= len(self.rag_queries)
        # Optional native calls are inserted before the existing role-specific
        # fixture sequence; keep the original scenarios unchanged by default.
        advice_count = (self.advisory_status_calls if role=="supervisor" else
                        len(self.advisory_coverage_sequence) if role=="architect" and self.advisory_coverage_sequence
                        else 1 if role in ("architect","planner") else 0) if self.advisory else 0
        if call is not None:
            pass
        elif n <= advice_count:
            if role == "supervisor":
                call = ("get_run_status",{"capacity_hours":100} if self.advisory_malformed else {})
            elif role == "architect":
                arch = dict(c["architecture"])
                if self.advisory_malformed:
                    arch["rationale"] = "synthetic-key"
                requirements = c["requirements"]
                if self.advisory_coverage_sequence:
                    mode = self.advisory_coverage_sequence[n-1]
                    if mode == "type":
                        requirements = [{"id":req["id"],"type":req["priority"]} for req in requirements]
                    elif mode == "ids":
                        requirements = [req["id"] for req in requirements]
                call = ("check_architecture_coverage",{"requirements":requirements,"architecture":arch})
            else:
                args = {"tasks":c["tasks"]}
                if self.advisory_malformed:
                    args["capacity_hours"] = 100
                call = ("analyze_task_schedule",args)
        else:
            n -= advice_count
        if call is not None:
            pass
        elif role == "architect":
            architecture = dict(c["architecture"])
            if ((self.scenario in ("architect_gate_repair","architect_gate_loop") and n == 1)
                    or (self.scenario == "failed_arch_revision" and n == 2)):
                architecture = json.loads(json.dumps(architecture))
                architecture["components"][0]["requirement_ids"] = []
                for i in range(1,7):
                    architecture["components"].append({
                        "id":f"C{i+1}","name":f"Component {i+1}",
                        "responsibility":"Enables the task manager",
                        "requirement_ids":["R1"] if i < 6 else ["R1","R1"],
                    })
                architecture["components"][0]["name"] = "rejected-raw-marker"
            elif self.scenario in ("transactional_architecture","fallback_missing_must") and n > 1:
                architecture.pop("alternatives")
                architecture["rejected-private-field-marker"] = "rejected-raw-marker"
            elif self.scenario == "no_accepted_arch_cap":
                architecture.pop("alternatives")
            elif self.scenario in ("coverage_mandatory","fallback_missing_must") and n == 1:
                architecture = json.loads(json.dumps(architecture))
                architecture["components"][0]["requirement_ids"].remove("R2")
            elif self.scenario == "different_architecture":
                architecture["rationale"] = "Different specialist architecture"
            elif self.scenario == "unsafe_architecture":
                architecture["rationale"] = "synthetic-key"
            elif self.scenario == "invented_architecture_source":
                architecture["source_ids"] = ["unobserved-source"]
            elif self.scenario == "critic_empty_after_repair" and n == 2:
                architecture["rationale"] = "Corrected selected architecture"
                c["architecture"] = architecture
            elif self.scenario == "missing_comparison" or (self.scenario == "repair_comparison" and n == 1):
                architecture.pop("alternatives")
            elif self.scenario == "duplicate_comparison":
                architecture["alternatives"] = [dict(option) for option in architecture["alternatives"]]
                architecture["alternatives"][0]["pattern"] = architecture["pattern"]
            text = json.dumps(architecture)
        elif role == "critic":
            review = {"verdict":"approve","summary":"The proposed scope is suitable for human review.","findings":[]}
            if ((self.scenario in ("critic_revise","critic_changed","critic_downgrade","critic_major",
                                  "critic_same_revise_empty","critic_memory_rereview") and n == 1)
                    or (self.scenario == "critic_empty_after_repair" and n == 2)):
                review = {"verdict":"revise","summary":"One material acceptance gap.","findings":[{
                    "severity":"major","issue":"Access checks not explicit",
                    "recommendation":"Add unauthorized access tests within existing task",
                    "task_ids":["T1"],"requirement_ids":["R1"],
                }]}
            if self.scenario in ("critic_bad","critic_echo_bad_review"):
                review["findings"] = [{"severity":"minor","issue":"Gap","recommendation":"Fix",
                                       "task_ids":["T99"],"requirement_ids":["R1"]}]
            if self.scenario == "critic_secret":
                review["summary"] = "synthetic-key"
            if self.scenario in ("critic_argument_recovery","critic_argument_missing","critic_argument_type"):
                review["summary"] = "The plan fits 29\u202fh of 30\u00a0h."
            if self.scenario == "critic_format_repair" and n == 2:
                review["findings"] = [{"severity":"minor","issue":"Gap","recommendation":"Fix",
                                       "task_ids":["private-unknown-marker"],"requirement_ids":["R1"]}]
            text = ("private-format-marker" if self.scenario == "critic_format_repair" and n == 1
                    else "" if ((self.scenario == "critic_empty_after_repair" and n in (1,3))
                                or (self.scenario == "critic_same_revise_empty" and n == 2))
                    else json.dumps(review))
        elif role == "planner":
            if self.scenario in ("validation_extra_repair","validation_extra_after_success"):
                if n == 1 or n == 2:
                    args = self.tool_args(c)
                    if n == (1 if self.scenario=="validation_extra_repair" else 2):
                        args["capacity_hours"] = 100
                    call = (VALIDATION_TOOL,args)
                else:
                    text = json.dumps({"publish":True})
            elif self.scenario == "critic_empty_after_repair":
                if n in (1,3,4):
                    draft = json.loads(json.dumps(c))
                    if n > 1:
                        draft["tasks"][0]["acceptance_criteria"].append("Corrected implementation")
                    if n == 3:
                        draft["tasks"][0]["estimated_hours"] -= 1
                    call = (VALIDATION_TOOL,self.tool_args(draft))
                else:
                    text = json.dumps({"publish":True})
            elif self.scenario in ("critic_fixed","critic_echo","critic_echo_scope","critic_echo_bad_review",
                                 "critic_echo_skip","critic_ambiguous","critic_latest_failed","critic_stale_ref",
                                 "critic_declined","critic_no_validation","critic_malformed_echo","critic_multi_exact",
                                 "critic_duplicate_same","critic_forged_supervisor","critic_fixed_recover"):
                mode = self.scenario
                if mode == "critic_no_validation":
                    text = json.dumps({"publish":True})
                elif mode == "critic_stale_ref":
                    if n in (1,3):
                        if n == 3:
                            c["tasks"][0]["acceptance_criteria"].append("Revised candidate")
                        call = (VALIDATION_TOOL,self.tool_args(c))
                    else:
                        text = json.dumps({"publish":True} if n == 2 else {"candidate_ref":self.received_refs[0]})
                elif n == 1:
                    call = (VALIDATION_TOOL,self.tool_args(c))
                elif n == 2 and mode in ("critic_ambiguous","critic_latest_failed","critic_multi_exact","critic_duplicate_same"):
                    other = json.loads(json.dumps(c))
                    if mode == "critic_latest_failed":
                        other["tasks"][0]["requirement_ids"] = []
                    elif mode != "critic_duplicate_same":
                        other["tasks"][0]["acceptance_criteria"].append("Second distinct candidate")
                    call = (VALIDATION_TOOL,self.tool_args(other))
                elif mode in ("critic_echo","critic_echo_scope","critic_echo_bad_review","critic_echo_skip","critic_ambiguous","critic_latest_failed"):
                    text = json.dumps({"candidate_ref":"CAND-" + "f"*24})
                elif mode == "critic_malformed_echo":
                    text = json.dumps({"candidate_ref":"CAND-invented"})
                elif mode == "critic_declined":
                    text = json.dumps({"reason":"Planner is blocked.","next_action":"Clarify request."})
                elif mode == "critic_multi_exact":
                    text = json.dumps({"candidate_ref":self.reference})
                else:
                    text = json.dumps({"publish":True})
            elif self.scenario.startswith("critic_"):
                if n % 2:
                    if n > 1:
                        c["tasks"][0]["acceptance_criteria"].append("Unauthorized access rejected")
                        if self.scenario == "critic_downgrade":
                            c["requirements"][0]["priority"] = "should"
                        if self.estimate_revision:
                            c["tasks"][0]["estimated_hours"] -= 1
                            if self.estimate_revision == "documented":
                                c["decisions"].append("Estimate revision T1: reuse existing test fixture to avoid setup")
                    call = (VALIDATION_TOOL,self.tool_args(c))
                else:
                    text = json.dumps({"candidate_ref":self.reference or "CAND-invented"})
            elif self.scenario == "coverage_optional":
                if n == 1:
                    bad = json.loads(json.dumps(c))
                    bad["tasks"].append({"id":"T2","title":"Reminders","estimated_hours":2,
                        "priority":"should","depends_on":["T1"],"requirement_ids":["R2"],
                        "acceptance_criteria":["Reminder sent"]})
                    call = (VALIDATION_TOOL,self.tool_args(bad))
                elif n == 2:
                    call = (VALIDATION_TOOL,self.tool_args(c))
                else:
                    text = json.dumps({"candidate_ref":self.reference or "CAND-invented"})
            elif self.scenario == "fallback_missing_must":
                if n == 1:
                    call = (VALIDATION_TOOL,self.tool_args(c))
                else:
                    text = json.dumps({"reason":"Mandatory architecture mapping missing.",
                                       "next_action":"Revise architecture to cover all mandatory requirements."})
            elif self.scenario == "coverage_mandatory":
                if n in (1,3):
                    call = (VALIDATION_TOOL,self.tool_args(c))
                elif n == 2:
                    text = json.dumps({"reason":"R2 is mandatory but unmapped",
                                       "next_action":"Revise the architecture to cover R2"})
                else:
                    text = json.dumps({"candidate_ref":self.reference or "CAND-invented"})
            elif self.scenario in ("persistent_invalid","persistent_invalid_changed"):
                bad = json.loads(json.dumps(c))
                bad["tasks"][0]["requirement_ids"] = []
                if self.scenario == "persistent_invalid_changed":
                    bad["tasks"][0]["title"] += f" revision {n}"
                call = (VALIDATION_TOOL, self.tool_args(bad))
            elif self.scenario == "structured" and n == 1:
                call = (VALIDATION_TOOL, self.tool_args(c))
            elif self.scenario == "repair_mapping" and n == 1:
                bad = json.loads(json.dumps(c))
                bad["tasks"][0]["requirement_ids"] = []
                call = (VALIDATION_TOOL, self.tool_args(bad))
            elif (n == 1 and self.scenario not in ("skip_validation","invalid_mapping","forged_ref")) or (n == 2 and self.scenario in ("budget_limit","repair_mapping")):
                call = (VALIDATION_TOOL, self.tool_args(c))
            elif self.scenario == "scope_blocked":
                text = json.dumps({"reason":"Protected work exceeds capacity.",
                                   "next_action":"Revise scope or increase capacity."})
            elif self.scenario == "fixed_selection":
                text = json.dumps({"publish":True})
            elif self.scenario in ("reference","repair_mapping","forged_ref","structured","scope_reduce","architect_gate_repair","planner_first","failed_arch_revision","transactional_architecture"):
                text = json.dumps({"candidate_ref": self.reference or "CAND-invented"})
            elif self.scenario == "invalid_mapping":
                text = "Planner could not prepare mapped tasks."
            else:
                planning = {k:c[k] for k in ("tasks","deferred_requirements","decisions")}
                if self.scenario == "different_planner":
                    planning["decisions"] = ["Different specialist decision"]
                text = json.dumps(planning)
        elif self.scenario in ("questions_always", "questions_invalid", "questions_sensitive") or (self.scenario == "clarification" and self.requests["supervisor"] == 1) or (self.scenario == "questions_late" and n == 2):
            notice = {"reason":"The storage choice is unclear.","next_action":"Answer the question to continue.","questions":["Should the app use SQLite or PostgreSQL?"]}
            if self.scenario == "questions_invalid":
                notice["questions"] = ["", "invalid"]
            elif self.scenario == "questions_sensitive":
                notice["questions"] = ["synthetic-key"]
            text = json.dumps(notice)
        elif self.scenario == "no_delegation":
            text = json.dumps(c)
        elif self.scenario == "notice":
            text = json.dumps({"reason":"Clarification needed.","next_action":"Specify database constraints."})
        elif self.scenario == "malformed":
            text = "not valid JSON"
        elif self.scenario.startswith("critic_"):
            orders = {
                "critic_approve":[ARCHITECT_TOOL,PLANNER_TOOL,CRITIC_TOOL],
                "critic_revise":[ARCHITECT_TOOL,PLANNER_TOOL,CRITIC_TOOL,PLANNER_TOOL,CRITIC_TOOL],
                "critic_empty_after_repair":[ARCHITECT_TOOL,PLANNER_TOOL,CRITIC_TOOL,CRITIC_TOOL,ARCHITECT_TOOL,PLANNER_TOOL,CRITIC_TOOL],
                "critic_same_revise_empty":[ARCHITECT_TOOL,PLANNER_TOOL,CRITIC_TOOL,CRITIC_TOOL],
                "critic_stale_approved":[ARCHITECT_TOOL,PLANNER_TOOL,CRITIC_TOOL,PLANNER_TOOL],
                "critic_changed":[ARCHITECT_TOOL,PLANNER_TOOL,CRITIC_TOOL,PLANNER_TOOL],
                "critic_memory_rereview":[ARCHITECT_TOOL,PLANNER_TOOL,CRITIC_TOOL,PLANNER_TOOL],
                "critic_downgrade":[ARCHITECT_TOOL,PLANNER_TOOL,CRITIC_TOOL,PLANNER_TOOL,CRITIC_TOOL],
                "critic_major":[ARCHITECT_TOOL,PLANNER_TOOL,CRITIC_TOOL],
                "critic_skip":[ARCHITECT_TOOL,PLANNER_TOOL],
                "critic_recover":[ARCHITECT_TOOL,PLANNER_TOOL],
                "critic_recover_forged":[ARCHITECT_TOOL,PLANNER_TOOL],
                "critic_bad":[ARCHITECT_TOOL,PLANNER_TOOL,CRITIC_TOOL],
                "critic_format_repair":[ARCHITECT_TOOL,PLANNER_TOOL,CRITIC_TOOL,CRITIC_TOOL,CRITIC_TOOL],
                "critic_secret":[ARCHITECT_TOOL,PLANNER_TOOL,CRITIC_TOOL],
                "critic_first":[CRITIC_TOOL,ARCHITECT_TOOL,PLANNER_TOOL,CRITIC_TOOL],
                "critic_cap":[ARCHITECT_TOOL,PLANNER_TOOL,CRITIC_TOOL,CRITIC_TOOL],
                "critic_scope":[ARCHITECT_TOOL,PLANNER_TOOL,CRITIC_TOOL],
                **{scenario:[ARCHITECT_TOOL,PLANNER_TOOL,CRITIC_TOOL] for scenario in (
                   "critic_fixed","critic_echo","critic_echo_scope","critic_echo_bad_review","critic_ambiguous",
                   "critic_latest_failed","critic_declined","critic_no_validation","critic_malformed_echo",
                   "critic_multi_exact","critic_duplicate_same","critic_forged_supervisor")},
                "critic_echo_skip":[ARCHITECT_TOOL,PLANNER_TOOL],
                "critic_fixed_recover":[ARCHITECT_TOOL,PLANNER_TOOL],
                "critic_stale_ref":[ARCHITECT_TOOL,PLANNER_TOOL,PLANNER_TOOL,CRITIC_TOOL],
                **{scenario:[ARCHITECT_TOOL,ARCHITECT_TOOL,PLANNER_TOOL,CRITIC_TOOL,CRITIC_TOOL]
                   for scenario in ("critic_argument_recovery","critic_argument_missing","critic_argument_type")},
            }
            order = orders[self.scenario]
            if (self.scenario in ("critic_recover","critic_fixed_recover") and n == 4
                    or self.scenario == "critic_memory_rereview" and n == 6):
                call = (CRITIC_TOOL,{"task":"Review the published candidate."})
            elif self.scenario == "critic_recover_forged" and n >= 3:
                text = json.dumps({"candidate_ref":"CAND-invented"})
            elif n <= len(order):
                args = {"task":"Review or prepare the actual project candidate."}
                if self.scenario in ("critic_argument_recovery","critic_argument_missing","critic_argument_type") and n in (1,4):
                    if self.scenario == "critic_argument_recovery":
                        args["summary" if n == 4 else "requirements"] = "unsupported-private-marker"
                    elif self.scenario == "critic_argument_missing":
                        args = {}
                    else:
                        args = {"task":42}
                call = (order[n-1],args)
            else:
                if self.scenario in ("critic_empty_after_repair","critic_same_revise_empty"):
                    text = json.dumps({"reason":"Critic review attempts exhausted without approval.",
                                       "next_action":"Request clarification or adjustment."})
                elif self.scenario == "critic_stale_approved":
                    text = json.dumps({"candidate_ref":self.received_refs[0]})
                elif self.scenario == "critic_forged_supervisor":
                    text = json.dumps({"candidate_ref":"CAND-" + "e"*24})
                elif self.scenario in ("critic_fixed","critic_echo","critic_echo_scope","critic_echo_bad_review",
                                       "critic_echo_skip","critic_ambiguous","critic_latest_failed","critic_stale_ref",
                                       "critic_declined","critic_no_validation","critic_malformed_echo","critic_multi_exact",
                                       "critic_duplicate_same","critic_fixed_recover"):
                    text = json.dumps({"select":"latest_published_candidate"})
                else:
                    text = json.dumps({"candidate_ref":self.reference or "CAND-invented"})
        elif self.scenario == "coverage_mandatory":
            if n in (1,3):
                call = (ARCHITECT_TOOL,{"task":"Design the supplied requirements."})
            elif n in (2,4):
                call = (PLANNER_TOOL,{"task":"Plan and validate the supplied candidate."})
            else:
                text = json.dumps({"candidate_ref":self.reference or "CAND-invented"})
        elif self.scenario in ("architect_gate_repair","planner_first","failed_arch_revision","architect_gate_loop",
                               "transactional_architecture","fallback_missing_must","no_accepted_arch_cap","accepted_arch_cap_loop"):
            orders = {
                "architect_gate_repair": [ARCHITECT_TOOL, PLANNER_TOOL, ARCHITECT_TOOL, PLANNER_TOOL],
                "planner_first": [PLANNER_TOOL, ARCHITECT_TOOL, PLANNER_TOOL],
                "failed_arch_revision": [ARCHITECT_TOOL, ARCHITECT_TOOL, PLANNER_TOOL],
                "architect_gate_loop": [ARCHITECT_TOOL] + [PLANNER_TOOL]*20,
                "transactional_architecture": [ARCHITECT_TOOL]*4 + [PLANNER_TOOL],
                "fallback_missing_must": [ARCHITECT_TOOL]*4 + [PLANNER_TOOL],
                "no_accepted_arch_cap": [ARCHITECT_TOOL]*20,
                "accepted_arch_cap_loop": [ARCHITECT_TOOL]*20,
            }
            order = orders[self.scenario]
            if n <= len(order):
                task = "Use the original requirements and repair any invalid fields."
                if self.scenario in ("transactional_architecture","fallback_missing_must"):
                    task += f" Focused revision {n}."
                call = (order[n-1],{"task":task})
            elif self.scenario == "fallback_missing_must":
                text = json.dumps({"reason":"Mandatory architecture mapping missing.","next_action":"Repair architecture."})
            else:
                text = json.dumps({"candidate_ref":self.reference or "CAND-invented"})
        elif self.scenario == "repair_comparison":
            if n <= 2:
                call = (ARCHITECT_TOOL, {"task":"Design and compare the supplied requirements."})
            elif n == 3:
                call = (PLANNER_TOOL, {"task":"Plan and validate the selected architecture."})
            else:
                text = json.dumps(c)
        elif self.scenario == "unsafe_delegation" and n == 1:
            call = (ARCHITECT_TOOL,{"task":"synthetic-key"})
        elif n == 1 or (self.scenario == "revision_limit" and n == 2):
            call = (ARCHITECT_TOOL, {"task":"Design the supplied requirements."})
        elif n == 2:
            call = (PLANNER_TOOL, {"task":"Plan and validate the supplied candidate."})
        elif self.scenario == "scope_blocked":
            text = json.dumps({"reason":"Protected work exceeds capacity.",
                               "next_action":"Revise scope or increase capacity."})
        elif self.scenario in ("fixed_selection","validation_extra_repair","validation_extra_after_success"):
            text = json.dumps({"select":"latest_published_candidate"})
        elif self.scenario in ("reference","repair_mapping","forged_ref","unpublished_ref","structured","coverage_optional","scope_reduce"):
            text = json.dumps({"candidate_ref": self.reference or "CAND-invented"})
        else:
            result = json.loads(json.dumps(c))
            if self.scenario == "changed":
                result["assumptions"] = ["Changed after validation"]
            elif self.scenario == "tampered_comparison":
                result["architecture"]["alternatives"][0]["reason_not_selected"] = "Altered after validation"
            elif self.scenario == "invalid":
                result["tasks"][0]["estimated_hours"] = 100
            elif self.scenario == "invalid_mapping":
                result["tasks"][0]["requirement_ids"] = []
            text = json.dumps(result)
        if call:
            name, args = call
            function = {"name": name, "arguments": json.dumps(args)}
            calls = [{"id":f"{role}-{n}-call","type":"function","function":function}]
            message = {"role":"assistant","content":None,"tool_calls":calls}
            delta = {"role":"assistant","tool_calls":[{"index":0, **calls[0]}]}
            finish = "tool_calls"
        else:
            message = {"role":"assistant","content":text}
            delta = message
            finish = "stop"
        common = {"id":f"test-{role}-{n}","created":1,"model":"offline-test"}
        if body.get("stream"):
            chunks = [
                {**common,"object":"chat.completion.chunk","choices":[{"index":0,"delta":delta,"finish_reason":None}]},
                {**common,"object":"chat.completion.chunk","choices":[{"index":0,"delta":{},"finish_reason":finish}]},
            ]
            if self.stream_usage:
                chunks.append({**common,"object":"chat.completion.chunk","choices":[],
                               "usage":{"prompt_tokens":10,"completion_tokens":10,"total_tokens":20}})
            return "text/event-stream", ("".join("data: "+json.dumps(x)+"\n\n" for x in chunks)+"data: [DONE]\n\n").encode()
        response = {**common,"object":"chat.completion","choices":[{"index":0,"message":message,"finish_reason":finish}],
                    "usage":{"prompt_tokens":10,"completion_tokens":10,"total_tokens":20}}
        return "application/json", json.dumps(response).encode()


@contextmanager
def local_gateway(scenario):
    gateway = SyntheticGateway(scenario)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            try:
                payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                gateway.wire_requests += 1
                gateway.arrival_times.append(time.monotonic())
                fault = gateway.faults.get(gateway.wire_requests)
                if fault is not None:
                    status, headers, error = fault
                    content = json.dumps(error).encode()
                    self.send_response(status)
                    self.send_header("Content-Type","application/json")
                    self.send_header("Content-Length",str(len(content)))
                    for key,value in headers.items():
                        self.send_header(key,value)
                    self.end_headers()
                    self.wfile.write(content)
                    return
                content_type, content = gateway.reply(payload)
                self.send_response(200)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(content)))
                self.end_headers()
                self.wfile.write(content)
            except (BrokenPipeError,ConnectionResetError) as exc:
                # The explicit cancellation fixture expects the peer to close
                # its socket. Sending another response would fail again.
                if not getattr(gateway,"expected_disconnect",False):
                    gateway.failure = type(exc).__name__
            except Exception as exc:
                gateway.failure = type(exc).__name__
                self.send_error(500)
    server = ThreadingHTTPServer(("127.0.0.1",0), Handler)
    worker = threading.Thread(target=server.serve_forever, kwargs={"poll_interval":0.01}, daemon=True)
    worker.start()
    gateway.base_url = f"http://127.0.0.1:{server.server_port}/v1"
    try:
        client = OpenAIChatCompletionClient(model="offline-test", api_key="synthetic-key",
                                          base_url=f"http://127.0.0.1:{server.server_port}/v1")
        yield gateway, client
    finally:
        server.shutdown()
        server.server_close()
        worker.join(timeout=2)


class OrchestrationTests(unittest.TestCase):
    def setUp(self):
        self.settings = Settings.from_env({"LEHMUS_API_KEY":"synthetic-key"})

    def run_scenario(self, scenario="success", **overrides):
        settings = replace(self.settings, **overrides)
        with local_gateway(scenario) as (gateway, client):
            with patch("planforge.agents.create_client",return_value=client):
                result = asyncio.run(run_plan("Build a task manager",None,False,settings,capacity_hours=10))
            self.assertIsNone(gateway.failure)
        return result, gateway

    def test_native_end_to_end(self):
        result, gateway = self.run_scenario()
        self.assertEqual(result["status"],"complete",result)
        self.assertEqual(result["validation"]["total_hours"],8)
        self.assertEqual(gateway.requests,{"supervisor":3,"architect":1,"planner":2})
        starts = [e["tool_name"] for e in result["trace"] if e["event"]=="tool_start"]
        self.assertEqual(starts,[ARCHITECT_TOOL,PLANNER_TOOL,VALIDATION_TOOL])
        agents = {e["agent"] for e in result["trace"] if e["event"]=="agent_start"}
        self.assertEqual(agents,{"RequirementsEngineer","SoftwareArchitect","ProjectPlanner"})
        self.assertNotIn("synthetic-key",json.dumps(result))
        self.assertNotIn("Build a task manager",json.dumps(result["trace"]))

    def test_native_architecture_with_escaped_configured_credential_is_rejected(self):
        secret = 'fixture"secret'
        settings = replace(self.settings,api_key=secret)
        with local_gateway("success") as (gateway,client):
            gateway.candidate["architecture"]["rationale"] = secret
            with patch("planforge.agents.create_client",return_value=client):
                result = asyncio.run(run_plan("Build a task manager",None,False,
                                             settings,capacity_hours=10))
            self.assertIsNone(gateway.failure)
            self.assertEqual(gateway.requests["planner"],0)
            self.assertFalse(any(secret in json.dumps(message,ensure_ascii=False).replace('\\\"','"')
                                 for message in gateway.supervisor_messages))
        self.assertNotEqual(result["status"],"complete")
        self.assertEqual(result["tasks"],[])
        self.assertNotIn(json.dumps(secret)[1:-1],json.dumps(result))

    def test_rejects_candidate_without_native_calls(self):
        result, gateway = self.run_scenario("no_delegation")
        self.assertEqual(result["status"],"incomplete",result)
        self.assertFalse(result["validation"]["valid"])
        self.assertEqual(gateway.requests,{"supervisor":1})

    def test_rejects_missing_validation(self):
        result, _ = self.run_scenario("skip_validation")
        self.assertEqual(result["status"],"incomplete",result)
        self.assertIn("Final candidate was not checked successfully by the planner tool",result["validation"]["errors"])

    def test_rejects_changed_candidate(self):
        result, _ = self.run_scenario("changed")
        self.assertEqual(result["status"],"incomplete",result)
        self.assertIn("Final candidate was not checked successfully by the planner tool",result["validation"]["errors"])

    def test_rejects_invalid_candidate(self):
        result, _ = self.run_scenario("invalid")
        self.assertEqual(result["status"],"incomplete",result)
        self.assertIn("Estimated effort exceeds capacity",result["validation"]["errors"])
        self.assertEqual(result["tasks"],[])

    def test_revision_limit(self):
        result, gateway = self.run_scenario("no_accepted_arch_cap",max_revisions=0)
        self.assertNotEqual(result["status"],"complete",result)
        self.assertEqual(gateway.requests["architect"],1)
        self.assertTrue(any(e["event"]=="limit" for e in result["trace"]))

    def test_aggregate_tool_budget(self):
        # Two delegate calls and first validation use the entire minimum budget.
        # A second nested validation attempt must not reach its callback.
        result, gateway = self.run_scenario("budget_limit",max_tool_calls=3)
        self.assertNotEqual(result["status"],"complete",result)
        self.assertEqual(len([e for e in result["trace"] if e["event"]=="tool_start"]),3)
        self.assertTrue(any(e["event"]=="limit" for e in result["trace"]))

    def test_final_architecture_must_match_native_specialist(self):
        result, _ = self.run_scenario("different_architecture")
        self.assertEqual(result["status"],"incomplete",result)
        self.assertIn("Final architecture differs from successful architect output",result["validation"]["errors"])

    def test_final_plan_must_match_native_specialist(self):
        result, _ = self.run_scenario("different_planner")
        self.assertEqual(result["status"],"incomplete",result)
        self.assertIn("Final tasks, deferrals or decisions differ from successful planner output",result["validation"]["errors"])

    def test_minimum_budget_allows_exactly_three_tools(self):
        result, _ = self.run_scenario(max_tool_calls=3,max_revisions=0)
        self.assertEqual(result["status"],"complete",result)

    def test_notice(self):
        result, _ = self.run_scenario("notice")
        self.assertEqual(result["status"],"incomplete")
        self.assertEqual(result["next_action"],"Specify database constraints.")

    def test_malformed(self):
        result, _ = self.run_scenario("malformed")
        self.assertEqual(result["status"],"incomplete")
        self.assertEqual(result["tasks"],[])

    def test_preflight_never_builds_agents(self):
        for request,project,save,capacity in (
            ("",None,False,10),("x"*8001,None,False,10),("ok",None,False,None),
            ("ok",None,False,True),("ok","project1",False,10),
            ("ok",None,True,10),("synthetic-key",None,False,10)):
            with self.subTest(case=(project,save,type(capacity).__name__)):
                with patch("planforge.orchestration.build_agents") as build:
                    result = asyncio.run(run_plan(request,project,save,self.settings,capacity_hours=capacity))
                build.assert_not_called()
                self.assertEqual(result["status"],"incomplete")
                self.assertEqual(result["trace"],[])

    def test_unvalidated_mode_rejected(self):
        settings = replace(self.settings,api_mode="responses")
        with patch("planforge.orchestration.build_agents") as build:
            result = asyncio.run(run_plan("task",None,False,settings,capacity_hours=10))
        build.assert_not_called()
        self.assertEqual(result["status"],"error")

    def test_provider_error_sanitized(self):
        with patch("planforge.orchestration.build_agents",side_effect=RuntimeError("secret header synthetic-key")):
            result = asyncio.run(run_plan("task",None,False,self.settings,capacity_hours=10))
        self.assertEqual(result["status"],"error")
        self.assertNotIn("synthetic-key",json.dumps(result))
        self.assertNotIn("secret header",json.dumps(result))

    def test_wall_timeout(self):
        from types import SimpleNamespace
        async def slow(_prompt):
            await asyncio.sleep(10)
        settings = replace(self.settings,run_timeout_seconds=0.01)
        with patch("planforge.orchestration.build_agents",return_value=SimpleNamespace(supervisor=SimpleNamespace(run=slow))):
            result = asyncio.run(run_plan("task",None,False,settings,capacity_hours=10))
        self.assertEqual(result["status"],"error")
        self.assertIn("deadline",result["reason"])
        self.assertTrue(any(e["event"]=="limit" for e in result["trace"]))

    def test_reference_handoff_uses_exact_checked_candidate(self):
        result, gateway = self.run_scenario("reference")
        self.assertEqual(result["status"],"complete",result)
        self.assertEqual(result["tasks"],gateway.candidate["tasks"])
        self.assertIsNotNone(gateway.reference)
        self.assertNotIn(gateway.reference,json.dumps(result))

    def test_planner_repairs_empty_requirement_mapping(self):
        result, gateway = self.run_scenario("repair_mapping")
        self.assertEqual(result["status"],"complete",result)
        checks = [e["status"] for e in result["trace"] if e["tool_name"]==VALIDATION_TOOL and e["event"]=="tool_end"]
        self.assertEqual(checks,["error","ok"])
        self.assertEqual(gateway.requests["planner"],3)

    def test_live_failure_pattern_stays_incomplete(self):
        result, _ = self.run_scenario("invalid_mapping")
        self.assertEqual(result["status"],"incomplete",result)
        self.assertIn("tasks[0].requirement_ids: invalid value",result["validation"]["errors"])
        self.assertIn("consult_planner returned no accepted specialist artifact",result["validation"]["errors"])
        self.assertFalse(any(e["tool_name"]==VALIDATION_TOOL for e in result["trace"]))

    def test_forged_reference_rejected(self):
        result, _ = self.run_scenario("forged_ref")
        self.assertEqual(result["status"],"incomplete",result)
        self.assertIn("unverified candidate reference",result["reason"])

    def test_unpublished_reference_rejected(self):
        result, gateway = self.run_scenario("unpublished_ref")
        self.assertIsNotNone(gateway.reference)
        self.assertEqual(result["status"],"incomplete",result)
        self.assertIn("unverified candidate reference",result["reason"])

    def test_typed_planning_uses_observed_architecture(self):
        result, gateway = self.run_scenario("structured")
        self.assertEqual(result["status"],"complete",result)
        self.assertEqual(result["architecture"],gateway.candidate["architecture"])
        self.assertEqual(gateway.requests["planner"],2)

    def test_persistent_invalid_mapping_stops_after_three_changed_attempts(self):
        result, gateway = self.run_scenario("persistent_invalid_changed")
        self.assertNotEqual(result["status"],"complete",result)
        starts = [e for e in result["trace"] if e["tool_name"]==VALIDATION_TOOL and e["event"]=="tool_start"]
        self.assertEqual(len(starts),3,result)
        self.assertIn("Planner validation attempt limit exhausted",result["reason"])
        self.assertIn("tasks[0].requirement_ids: invalid value",result["validation"]["errors"])
        self.assertTrue(any(e["event"]=="limit" for e in result["trace"]))
        self.assertLessEqual(gateway.requests["planner"],4)

    def test_timeout_preserves_actual_validation_errors(self):
        from types import SimpleNamespace
        from planforge.agents import evaluate_candidate_json
        bad = sample()
        bad["tasks"][0]["requirement_ids"] = []
        def build(*args, **kwargs):
            async def slow(_prompt):
                candidate_json = json.dumps(bad)
                kwargs["validation_observer"](candidate_json, evaluate_candidate_json(candidate_json,10))
                await asyncio.sleep(10)
            return SimpleNamespace(supervisor=SimpleNamespace(run=slow))
        settings = replace(self.settings,run_timeout_seconds=0.01)
        with patch("planforge.orchestration.build_agents",side_effect=build):
            result = asyncio.run(run_plan("task",None,False,settings,capacity_hours=10))
        self.assertEqual(result["status"],"error")
        self.assertIn("Execution deadline exceeded.",result["validation"]["errors"])
        self.assertIn("tasks[0].requirement_ids: invalid value",result["validation"]["errors"])
        self.assertEqual(result["tasks"],[])

    def test_actual_wire_schema_declares_nested_fields(self):
        result, gateway = self.run_scenario("structured")
        self.assertEqual(result["status"],"complete",result)
        schema = gateway.validation_schema
        self.assertEqual(set(schema["properties"]),{"requirements","assumptions","tasks","decisions"})
        self.assertEqual(set(schema["required"]),set(schema["properties"]))
        self.assertFalse(schema["additionalProperties"])
        def resolve(node):
            while "$ref" in node:
                reference = node["$ref"]
                self.assertTrue(reference.startswith("#/"))
                node = schema
                for part in reference[2:].split("/"):
                    node = node[part]
            return node
        req = resolve(resolve(schema["properties"]["requirements"])["items"])
        task = resolve(resolve(schema["properties"]["tasks"])["items"])
        self.assertEqual(set(req["required"]),{"id","description","priority"})
        self.assertFalse(req["additionalProperties"])
        self.assertFalse(task["additionalProperties"])
        self.assertEqual(set(task["required"]),{"id","title","estimated_hours","priority","depends_on","requirement_ids","acceptance_criteria"})
        self.assertEqual(resolve(task["properties"]["requirement_ids"])["type"],"array")
        self.assertEqual(result["deferred_requirements"],[{"requirement_id":"R2","reason":"Not scheduled in the proposed tasks; review before implementation."}])

    def test_comparison_retained_by_candidate_reference(self):
        result, gateway = self.run_scenario("reference")
        self.assertEqual(result["status"],"complete",result)
        self.assertEqual(result["architecture"],gateway.candidate["architecture"])
        self.assertEqual(gateway.requests,{"supervisor":3,"architect":1,"planner":2})
        self.assertIn("### Architecture comparison",result["markdown"])
        self.assertIn("microservices — not selected",result["markdown"])

    def test_malformed_comparison_not_accepted_as_architect_evidence(self):
        for scenario, diagnostic in (
            ("missing_comparison","architecture: missing or unexpected fields"),
            ("duplicate_comparison","Architecture comparison patterns must be distinct"),
        ):
            with self.subTest(scenario=scenario):
                result, _ = self.run_scenario(scenario)
                self.assertEqual(result["status"],"incomplete",result)
                self.assertIsNone(result["architecture"])
                self.assertIn(diagnostic,result["validation"]["errors"])
                self.assertFalse(any(e["tool_name"]==ARCHITECT_TOOL and e["event"]=="tool_end"
                                     and e["status"]=="ok" for e in result["trace"]))

    def test_supervisor_can_retry_architect_comparison(self):
        result, gateway = self.run_scenario("repair_comparison")
        self.assertEqual(result["status"],"complete",result)
        self.assertEqual(gateway.requests["architect"],2)
        self.assertEqual(result["architecture"],gateway.candidate["architecture"])
        ends = [e["status"] for e in result["trace"]
                if e["tool_name"]==ARCHITECT_TOOL and e["event"]=="tool_end"]
        self.assertEqual(ends,["error","ok"])

    def test_comparison_tampering_fails_execution_evidence(self):
        result, _ = self.run_scenario("tampered_comparison")
        self.assertEqual(result["status"],"incomplete",result)
        self.assertIn("Final architecture differs from successful architect output",result["validation"]["errors"])
        self.assertIsNone(result["architecture"])

    def test_exact_selected_architecture_reaches_planner_wire_payload(self):
        result,gateway = self.run_scenario("reference")
        self.assertEqual(result["status"],"complete",result)
        self.assertEqual(gateway.requests,{"supervisor":3,"architect":1,"planner":2})
        # Verify the actual outgoing provider messages, not just Python state.
        messages = gateway.planner_messages[0]
        text = "\n".join(m["content"] for m in messages if isinstance(m.get("content"),str))
        marker = "Application-supplied selected architecture data"
        self.assertIn(marker,text)
        injected = next(m["content"] for m in messages
                        if isinstance(m.get("content"),str) and marker in m["content"])
        data = json.loads(injected[injected.index('{"selected_architecture"'):])
        expected = {k:v for k,v in gateway.candidate["architecture"].items() if k != "alternatives"}
        self.assertEqual(data["selected_architecture"],expected)
        self.assertEqual(data["covered_requirement_ids"],["R1"])
        self.assertNotIn("covered_requirement_ids",json.dumps(result["trace"]))

    def test_unmapped_optional_requirement_is_deferred_after_feedback(self):
        result,gateway = self.run_scenario("coverage_optional")
        self.assertEqual(result["status"],"complete",result)
        self.assertEqual(result["requirements"],gateway.candidate["requirements"])
        self.assertEqual(result["deferred_requirements"][0]["requirement_id"],"R2")
        self.assertEqual(gateway.requests,{"supervisor":3,"architect":1,"planner":3})
        self.assertTrue(any("coverage_feedback" in c and "unmapped_scheduled_optional" in c
                            for c in gateway.tool_results if isinstance(c,str)))
        self.assertNotIn("coverage_feedback",json.dumps(result))
        self.assertEqual([e["status"] for e in result["trace"]
                          if e["tool_name"]==VALIDATION_TOOL and e["event"]=="tool_end"],
                         ["error","ok"])

    def test_unmapped_mandatory_requirement_returns_to_architect(self):
        result,gateway = self.run_scenario("coverage_mandatory")
        self.assertEqual(result["status"],"complete",result)
        self.assertEqual(gateway.requests["architect"],2)
        self.assertEqual(result["requirements"][1]["priority"],"must")
        self.assertEqual(result["deferred_requirements"],[])
        self.assertEqual(result["validation"]["total_hours"],10)
        self.assertTrue(any("unmapped_mandatory" in c and 'R2' in c
                            for c in gateway.tool_results if isinstance(c,str)))
        self.assertEqual([e["status"] for e in result["trace"]
                          if e["tool_name"]==VALIDATION_TOOL and e["event"]=="tool_end"],
                         ["error","ok"])

    def test_native_scope_optimization_and_reference(self):
        result, gateway = self.run_scenario("scope_reduce")
        self.assertEqual(result["status"],"complete",result)
        self.assertEqual(gateway.requests,{"supervisor":3,"architect":1,"planner":2})
        self.assertEqual(result["validation"]["total_hours"],8)
        self.assertEqual(result["requirements"],gateway.candidate["requirements"])
        self.assertEqual([task["id"] for task in result["tasks"]],["T1"])
        self.assertEqual(result["scope_optimization"]["removed_task_ids"],["T2"])
        self.assertEqual(result["scope_optimization"]["original_effort_hours"],12)
        self.assertEqual(result["scope_optimization"]["newly_deferred_requirement_ids"],["R2"])
        self.assertEqual(result["planning_analysis"]["critical_path"],["T1"])
        self.assertEqual(result["planning_analysis"]["remaining_capacity_hours"],2)
        self.assertEqual(result["planning_analysis"]["ideal_parallel_hours"],8)
        self.assertIn("Deferred by capacity-aware scope selection",result["deferred_requirements"][0]["reason"])
        self.assertEqual([e["status"] for e in result["trace"] if e["tool_name"]==VALIDATION_TOOL and e["event"]=="tool_end"],["ok"])
        self.assertIn("## Critical path and dependency analysis",result["markdown"])
        self.assertIn("## Scope optimization",result["markdown"])
        self.assertNotIn(gateway.reference,json.dumps(result))

    def test_native_protected_dependency_cannot_be_removed(self):
        result, gateway = self.run_scenario("scope_blocked")
        self.assertEqual(result["status"],"incomplete",result)
        self.assertIsNone(gateway.reference)
        self.assertIn("Estimated effort exceeds capacity",result["validation"]["errors"])
        self.assertEqual(result["tasks"],[])
        self.assertIsNone(result["planning_analysis"])
        self.assertIsNone(result["scope_optimization"])
        self.assertTrue(any('"status": "blocked"' in c and "protected_effort_hours" in c
                            for c in gateway.tool_results if isinstance(c,str)))

    def test_native_feasible_plan_unchanged_and_analyzed(self):
        result, gateway = self.run_scenario("reference")
        self.assertEqual(result["status"],"complete",result)
        self.assertEqual(result["tasks"],gateway.candidate["tasks"])
        self.assertEqual(result["planning_analysis"]["total_effort_hours"],8)
        self.assertIsNone(result["scope_optimization"])
        self.assertEqual(gateway.requests,{"supervisor":3,"architect":1,"planner":2})

    def test_invalid_architecture_feedback_and_prerequisite_recovery(self):
        result,gateway = self.run_scenario("architect_gate_repair",max_revisions=1)
        self.assertEqual(result["status"],"complete",result)
        self.assertEqual(gateway.requests,{"supervisor":5,"architect":2,"planner":2})
        self.assertEqual(result["architecture"],gateway.candidate["architecture"])
        self.assertIsNotNone(result["planning_analysis"])
        errors = ["architecture.components[0].requirement_ids: invalid value",
                  "architecture.components[6].requirement_ids: invalid value"]
        def failure_notices(messages):
            return [json.loads(m["content"]) for m in messages if m["role"]=="tool"
                    and isinstance(m.get("content"),str) and m["content"].startswith('{"valid": false')]
        notices = failure_notices(gateway.supervisor_messages[2])
        self.assertEqual(len(notices),2,notices)
        for notice in notices:
            self.assertEqual(notice["errors"],errors)
            self.assertIn("Call consult_architect",notice["next_action"])
        repair = json.dumps(gateway.architect_messages[1])
        self.assertIn("Application validation feedback",repair)
        for error in errors:
            self.assertIn(error,repair)
        self.assertNotIn("rejected-raw-marker",json.dumps(gateway.supervisor_messages))
        self.assertNotIn("rejected-raw-marker",json.dumps(result))
        self.assertEqual([e["status"] for e in result["trace"] if e["tool_name"]==PLANNER_TOOL
                          and e["event"]=="tool_end"],["error","ok"])
        self.assertEqual(len([e for e in result["trace"] if e["agent"]=="ProjectPlanner"
                              and e["event"]=="agent_start"]),1)

    def test_premature_planner_does_not_consume_specialist_revision(self):
        result,gateway = self.run_scenario("planner_first",max_revisions=0,max_tool_calls=4)
        self.assertEqual(result["status"],"complete",result)
        self.assertEqual(gateway.requests,{"supervisor":4,"architect":1,"planner":2})
        self.assertEqual([e["status"] for e in result["trace"] if e["tool_name"]==PLANNER_TOOL
                          and e["event"]=="tool_end"],["error","ok"])

    def test_repeated_premature_calls_stop_without_progress(self):
        result,gateway = self.run_scenario("architect_gate_loop",max_tool_calls=4)
        self.assertNotEqual(result["status"],"complete",result)
        self.assertEqual(gateway.requests["planner"],0)
        self.assertEqual(gateway.requests["architect"],1)
        self.assertEqual(result["reason"],"Repeated unsuccessful action without progress")
        self.assertIn("Planner delegation requires an accepted architecture",result["validation"]["errors"])
        self.assertIn("Retry architecture generation",result["next_action"])
        self.assertEqual(len([e for e in result["trace"] if e["event"]=="tool_start"]),3)
        self.assertEqual(len([e for e in result["trace"] if e["event"]=="limit"]),1)
        self.assertIsNone(result["planning_analysis"])

    def test_failed_architect_revision_preserves_prior_accepted_design(self):
        result,gateway = self.run_scenario("failed_arch_revision")
        self.assertEqual(result["status"],"complete",result)
        self.assertEqual(gateway.requests,{"supervisor":4,"architect":2,"planner":2})
        self.assertEqual(result["architecture"],gateway.candidate["architecture"])
        self.assertNotIn("rejected-raw-marker",json.dumps(result))
        self.assertEqual([e["status"] for e in result["trace"] if e["tool_name"]==ARCHITECT_TOOL
                          and e["event"]=="tool_end"],["ok","error"])

    def test_live_failure_sequence_recovers_without_extra_architect_attempt(self):
        result,gateway = self.run_scenario("transactional_architecture")
        self.assertEqual(result["status"],"complete",result)
        self.assertEqual(gateway.requests,{"supervisor":6,"architect":3,"planner":2})
        self.assertEqual(result["architecture"],gateway.candidate["architecture"])
        self.assertEqual([e["status"] for e in result["trace"] if e["tool_name"]==ARCHITECT_TOOL
                          and e["event"]=="tool_end"],["ok","error","error","error"])
        messages = gateway.supervisor_messages[4]
        notices = [json.loads(m["content"]) for m in messages if m["role"]=="tool"]
        self.assertEqual(len(notices),4)
        self.assertTrue(notices[0]["valid"])
        self.assertEqual(notices[0]["architecture"],gateway.candidate["architecture"])
        self.assertEqual(notices[0]["architect_attempts_remaining"],2)
        for notice in notices[1:]:
            self.assertFalse(notice["valid"])
            self.assertEqual(notice["accepted_architecture"],gateway.candidate["architecture"])
        self.assertIn("architecture: missing required fields: alternatives",notices[1]["errors"])
        self.assertIn("architecture: unexpected fields present",notices[1]["errors"])
        self.assertEqual(notices[3]["architect_attempts_remaining"],0)
        self.assertEqual(notices[3]["errors"],["Specialist revision limit exhausted"])
        self.assertNotIn("rejected-private-field-marker",json.dumps(messages))
        self.assertNotIn("rejected-raw-marker",json.dumps(messages))
        self.assertEqual(result["planning_analysis"]["total_effort_hours"],8)
        self.assertEqual(result["planning_analysis"]["ideal_parallel_hours"],8)

    def test_retained_architecture_does_not_bypass_mandatory_coverage(self):
        result,gateway = self.run_scenario("fallback_missing_must")
        self.assertEqual(result["status"],"incomplete",result)
        self.assertEqual(gateway.requests["architect"],3)
        self.assertEqual(gateway.requests["planner"],2)
        self.assertIn("Mandatory requirement missing from architecture",result["validation"]["errors"])
        self.assertIsNone(result["architecture"])
        self.assertIsNone(result["planning_analysis"])
        self.assertIsNone(gateway.reference)

    def test_repeated_capped_architect_requests_stop_without_progress(self):
        result,gateway = self.run_scenario("accepted_arch_cap_loop",max_revisions=0,max_tool_calls=4)
        self.assertEqual(result["status"],"incomplete",result)
        self.assertEqual(gateway.requests["architect"],1)
        self.assertEqual(gateway.requests["planner"],0)
        self.assertEqual(result["reason"],"Repeated unsuccessful action without progress")
        self.assertEqual(len([e for e in result["trace"] if e["event"]=="tool_start"]),3)
        self.assertEqual(len([e for e in result["trace"] if e["event"]=="limit"]),1)

    def test_risk_register_on_native_plan_without_extra_calls(self):
        result,gateway = self.run_scenario("reference")
        self.assertEqual(result["status"],"complete",result)
        self.assertEqual(gateway.requests,{"supervisor":3,"architect":1,"planner":2})
        self.assertTrue(result["risk_register"])
        self.assertEqual(result["tasks"],gateway.candidate["tasks"])
        self.assertIn("## Risk register and mitigation",result["markdown"])
        self.assertEqual(len([e for e in result["trace"] if e["event"]=="tool_start"]),3)
        self.assertTrue(all(set(r["task_ids"]) <= {t["id"] for t in result["tasks"]}
                            for r in result["risk_register"]))

    def test_risk_register_reflects_reduced_accepted_scope(self):
        result,gateway = self.run_scenario("scope_reduce")
        self.assertEqual(result["status"],"complete",result)
        self.assertEqual(result["scope_optimization"]["removed_task_ids"],["T2"])
        self.assertIn("RISK-SCOPE",{r["id"] for r in result["risk_register"]})
        self.assertNotIn("RISK-INTEGRATION",{r["id"] for r in result["risk_register"]})
        self.assertTrue(all(r["task_ids"]==["T1"] and r["requirement_ids"]==["R1"]
                            for r in result["risk_register"]))

    def test_no_risk_register_on_unaccepted_plan(self):
        result,_ = self.run_scenario("no_delegation")
        self.assertEqual(result["status"],"incomplete",result)
        self.assertEqual(result["risk_register"],[])
        self.assertNotIn("## Risk register and mitigation",result["markdown"])

    def test_identical_rejected_planner_actions_stop_after_two(self):
        result,gateway = self.run_scenario("persistent_invalid")
        self.assertEqual(result["status"],"incomplete",result)
        self.assertEqual(result["reason"],"Repeated unsuccessful action without progress")
        self.assertEqual(len([e for e in result["trace"] if e["tool_name"]==VALIDATION_TOOL
                              and e["event"]=="tool_start"]),2)
        self.assertIn("tasks[0].requirement_ids: invalid value",result["validation"]["errors"])

    def test_model_turn_budget_shared_across_native_agents(self):
        result,gateway = self.run_scenario("reference",max_model_turns=4)
        self.assertEqual(result["status"],"incomplete",result)
        self.assertEqual(result["reason"],"Model-turn budget exhausted")
        self.assertEqual(sum(gateway.requests.values()),4)
        self.assertTrue(any(e["event"]=="limit" for e in result["trace"]))

    def test_fixed_signals_default_native_workflow(self):
        result,gateway = self.run_scenario("fixed_selection",max_revisions=0,max_tool_calls=3)
        self.assertEqual(result["status"],"complete",result)
        self.assertEqual(gateway.requests,{"supervisor":3,"architect":1,"planner":2})
        self.assertEqual(result["tasks"],gateway.candidate["tasks"])
        self.assertNotIn(gateway.reference,json.dumps(result))
