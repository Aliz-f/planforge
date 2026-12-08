"""Safe, synthetic raw tool round-trip probes for OpenAI-compatible gateways.

No raw request/response, reasoning, headers, API keys or verification tokens are printed.
Only run manually on the university network; never in CI.
"""
import json
import re
import secrets
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError

class ProbeFailure(RuntimeError):
    """Fixed diagnostic message created locally."""

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def error_summary(exc, secret=""):
    """Return only exception classes, HTTP statuses and allowlisted error hints."""
    chain, seen, statuses, hints, params = [], set(), set(), set(), set()
    allowed_params = {"tools", "tool_choice", "parameters", "strict", "input",
        "previous_response_id", "conversation", "store", "parallel_tool_calls",
        "function_call_output", "messages", "reasoning", "model", "max_output_tokens"}
    categories = {
        "unsupported parameter or operation": ("unsupported", "not supported", "not implemented", "unknown operation", "unknown parameter", "unrecognized"),
        "tool or function": ("tool", "function"),
        "schema or argument": ("schema", "argument", "additionalproperties"),
        "tool-result or conversation": ("function_call_output", "tool result", "call_id", "previous_response_id", "conversation"),
        "authentication or authorization": ("authentication", "unauthorized", "permission", "forbidden"),
        "rate limit": ("rate limit", "too many requests"),
        "context or token limit": ("context length", "token limit", "max_output_tokens"),
    }
    while exc is not None and id(exc) not in seen and len(chain) < 8:
        seen.add(id(exc))
        chain.append(type(exc).__name__)
        status = getattr(exc, "status_code", None)
        if status is None:
            status = getattr(exc, "code", None)
        if not isinstance(status, int):
            status = getattr(getattr(exc, "response", None), "status_code", None)
        if isinstance(status, int) and 100 <= status <= 599:
            statuses.add(status)
        body = getattr(exc, "body", None)
        if isinstance(exc, HTTPError):
            try:
                body = json.loads(exc.read(65536))
            except (ValueError, OSError):
                body = None
        payload = body.get("error", body) if isinstance(body, dict) else {}
        if isinstance(payload, dict):
            param = payload.get("param")
            if isinstance(param, str) and param in allowed_params:
                params.add(param)
        # Inspect text locally for known categories, but never emit it.
        message = (str(exc) + " " + str(payload)).lower()
        if secret:
            message = message.replace(secret.lower(), "")
        for category, words in categories.items():
            if any(word in message for word in words):
                hints.add(category)
        exc = exc.__cause__ or exc.__context__
    parts = ["exceptions=" + " > ".join(chain)]
    if statuses:
        parts.append("HTTP=" + ",".join(map(str, sorted(statuses))))
    if params:
        parts.append("parameters=" + ",".join(sorted(params)))
    if hints:
        parts.append("hints=" + "; ".join(sorted(hints)))
    return " | ".join(parts)

def post_json(settings, path, payload, timeout):
    key = settings.require_key()
    req = Request(settings.base_url + path, data=json.dumps(payload).encode(),
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
        method="POST")
    with build_opener(NoRedirect()).open(req, timeout=timeout) as response:
        return json.load(response)

def raw_probe(settings, post=post_json):
    """Check tool selection then local execution + result delivery; return stage flags.

    Responses uses a stateless replay of returned output items, including required
    provider state items. Chat Completions uses the assistant tool call and tool message.
    No token appears in the initial prompt. Raw success is not a native-agent pass.
    """
    mode = settings.api_mode
    timeout = min(settings.run_timeout_seconds, 60)
    prompt = {"role": "user", "content": "Call get_test_token with label probe, then return its exact result."}
    definition = {"name":"get_test_token","description":"Return the local verification token for a label.",
        "parameters":{"type":"object","properties":{"label":{"type":"string"}},"required":["label"],"additionalProperties":False}}
    common = {"model":settings.model,"tool_choice":"auto"}
    path = "/responses" if mode == "responses" else "/chat/completions"
    phase = "tool selection"
    called = False
    try:
        if mode == "responses":
            first = post(settings,path,{**common,"input":[prompt],"tools":[{"type":"function",**definition}]},timeout)
            items = first.get("output", [])
            calls = [x for x in items if x.get("type") == "function_call" and x.get("name") == "get_test_token"]
            if len(calls) != 1:
                raise ProbeFailure("Expected exactly one requested function call")
            call = calls[0]
            args, call_id = json.loads(call["arguments"]), call["call_id"]
        else:
            tool = {"type":"function","function":definition}
            first = post(settings,path,{**common,"messages":[prompt],"tools":[tool]},timeout)
            msg = first["choices"][0]["message"]
            calls = [x for x in msg.get("tool_calls", []) if x.get("function",{}).get("name") == "get_test_token"]
            if len(calls) != 1:
                raise ProbeFailure("Expected exactly one requested function call")
            call = calls[0]
            args, call_id = json.loads(call["function"]["arguments"]), call["id"]
        if args != {"label":"probe"} or not isinstance(call_id,str) or not call_id:
            raise ProbeFailure("Wrong function arguments or missing call ID")
        called = True
        print("PASS: raw tool selection")
        phase = "tool result round-trip"
        # This is the entire local probe function; generate a fresh secret-free token.
        nonce = "VERIFY-" + secrets.token_hex(8)
        if mode == "responses":
            second = post(settings,path,{**common,"tools":[{"type":"function",**definition}],
                "input":[prompt,*items,{"type":"function_call_output","call_id":call_id,"output":nonce}]},timeout)
            answer = " ".join(c.get("text","") for item in second.get("output",[]) if item.get("type")=="message"
                for c in item.get("content",[]) if c.get("type")=="output_text")
        else:
            assistant = {"role":"assistant","content":msg.get("content"),"tool_calls":[call]}
            # Some reasoning models require their own prior reasoning field on continuation.
            # Pass it through to the same trusted API, never display or log it.
            if isinstance(msg.get("reasoning_content"),str):
                assistant["reasoning_content"] = msg["reasoning_content"]
            second = post(settings,path,{**common,"tools":[tool],"messages":[prompt,assistant,
                {"role":"tool","tool_call_id":call_id,"content":nonce}]},timeout)
            answer = second["choices"][0]["message"].get("content") or ""
        if nonce not in answer:
            raise ProbeFailure("Verification token absent from final text")
        print("PASS: raw tool result round-trip")
        return True
    except Exception as exc:
        detail = str(exc) if isinstance(exc, ProbeFailure) else error_summary(exc,settings.api_key)
        print(f"FAIL: raw {phase} | local tool selected={called} | {detail}")
        return False
