"""Live provider compatibility gate; diagnostic comparison is opt-in."""
import argparse
import asyncio
from dataclasses import replace
from importlib.metadata import version
import secrets
import sys

from planforge.config import load_settings
from planforge.provider import create_client
from scripts.provider_diagnostics import error_summary, raw_probe, ProbeFailure

async def framework_probe(settings):
    from agent_framework import Agent, tool
    client = create_client(settings)
    nonce = "VERIFY-" + secrets.token_hex(8)
    calls = []
    stage = "text generation"

    @tool(approval_mode="never_require")
    def get_test_token(label: str) -> str:
        """Return the local verification token for the label probe."""
        if label != "probe":
            raise ValueError("Unexpected probe label")
        calls.append(label)
        return nonce

    def specialist():
        return Agent(client=client, name="ProbeSpecialist",
            instructions="Call get_test_token with label probe, then return the exact result.",
            tools=[get_test_token])

    try:
        basic = Agent(client=client,name="TextProbe",instructions="Reply briefly.")
        result = await basic.run("Return exactly the word READY.")
        if str(result).strip().upper() != "READY":
            raise ProbeFailure("Text probe did not return READY")
        print("PASS: text generation")
        stage = "native function call and result"
        result = await specialist().run("Retrieve the verification token using your tool with label probe.")
        if not calls or nonce not in str(result):
            raise ProbeFailure("No observed local callback or token absent from final result")
        print("PASS: native function call and result")
        stage = "native agent-as-tool delegation"
        calls.clear()
        nonce = "VERIFY-" + secrets.token_hex(8)
        supervisor = Agent(client=client,name="ProbeSupervisor",
            instructions="Delegate token retrieval to the specialist tool. Request label probe and return the exact token it provides.",
            tools=[specialist().as_tool(name="consult_specialist",description="Retrieve the verification token through the specialist")])
        result = await supervisor.run("Consult the specialist and retrieve the verification token.")
        if not calls or nonce not in str(result):
            raise ProbeFailure("No observed nested callback or token absent from final result")
        print("PASS: native agent-as-tool delegation")
        return True
    except Exception as exc:
        detail = str(exc) if isinstance(exc, ProbeFailure) else error_summary(exc,settings.api_key)
        print(f"FAIL: {stage} | local callback count={len(calls)} | {detail}")
        return False

async def run_framework(settings):
    try:
        return await asyncio.wait_for(framework_probe(settings), timeout=settings.run_timeout_seconds)
    except Exception as exc:
        print("FAIL: framework initialization or timeout | " + error_summary(exc,settings.api_key))
        return False

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--diagnose", action="store_true", help="Compare raw and native tool calls on both API modes")
    args = parser.parse_args()
    settings = load_settings()
    settings.require_key()
    print(f"Python {sys.version.split()[0]} | agent-framework {version('agent-framework')} | model={settings.model}")
    if not args.diagnose:
        print(f"API mode: {settings.api_mode}")
        return 0 if asyncio.run(run_framework(settings)) else 1
    outcomes = {}
    for mode in ("responses","chat_completions"):
        selected = replace(settings, api_mode=mode)
        print(f"\n=== {mode} ===", flush=True)
        raw_ok = raw_probe(selected)
        framework_ok = asyncio.run(run_framework(selected))
        outcomes[mode] = framework_ok
        print(f"SUMMARY: {mode} | raw={'PASS' if raw_ok else 'FAIL'} | native={'PASS' if framework_ok else 'FAIL'}",flush=True)
    print("\nValidated native modes: " + (", ".join(m for m,ok in outcomes.items() if ok) or "none"))
    print("No .env settings changed. Select a mode only after native checks pass.")
    return 0 if any(outcomes.values()) else 1

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print("FAIL: setup | " + error_summary(exc))
        raise SystemExit(1) from None
