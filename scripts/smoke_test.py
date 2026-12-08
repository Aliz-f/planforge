"""Check text generation, function calling, and agent-as-tool delegation."""
import asyncio
import secrets

from planforge.config import load_settings

async def main():
    from agent_framework import Agent, tool
    from agent_framework.openai import OpenAIChatClient

    settings = load_settings()
    client = OpenAIChatClient(
        base_url=settings.base_url,
        api_key=settings.require_key(),
        model=settings.model,
    )
    nonce = secrets.token_hex(4)
    calls = []

    @tool(approval_mode="never_require")
    def get_test_token() -> str:
        """Return the unique verification token for this run."""
        calls.append("get_test_token")
        return nonce

    specialist = Agent(
        client=client,
        name="ProbeSpecialist",
        instructions="When asked for the verification token, call get_test_token and return its exact result.",
        tools=[get_test_token],
    )
    basic = Agent(client=client, name="TextProbe", instructions="Reply briefly.")
    result = await basic.run("Return exactly the word READY.")
    if str(result).strip().upper() != "READY":
        raise RuntimeError("Text probe did not return READY.")
    print("PASS: text generation")
    result = await specialist.run("Retrieve the verification token using your tool.")
    if not calls or nonce not in str(result):
        raise RuntimeError("Function calling or tool result round-trip failed.")
    print("PASS: native function call and result")
    calls.clear()
    nonce = secrets.token_hex(4)
    supervisor = Agent(
        client=client,
        name="ProbeSupervisor",
        instructions="Delegate token retrieval to the specialist tool. Return the exact token it provides.",
        tools=[specialist.as_tool(name="consult_specialist", description="Retrieve the verification token through the specialist")],
    )
    result = await supervisor.run("Consult the specialist and retrieve the verification token.")
    if not calls or nonce not in str(result):
        raise RuntimeError("Nested delegation or tool result round-trip failed.")
    print("PASS: native agent-as-tool delegation")

if __name__ == "__main__":
    try:
        asyncio.run(asyncio.wait_for(main(), timeout=load_settings().run_timeout_seconds))
    except Exception as exc:
        # Never dump raw provider responses or request headers.
        print(f"FAIL: {type(exc).__name__}. Check VPN, .env, model support, and SDK version.")
        raise SystemExit(1) from None
