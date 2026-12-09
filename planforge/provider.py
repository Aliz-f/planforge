"""Shared native provider factory; no automatic API fallback."""
from planforge.config import Settings


def create_client(settings: Settings, *, provider_policy=None):
    from agent_framework.openai import OpenAIChatClient, OpenAIChatCompletionClient
    cls = {"responses": OpenAIChatClient,
           "chat_completions": OpenAIChatCompletionClient}[settings.api_mode]
    key = settings.require_key()
    if provider_policy is None:
        # Standalone construction/probe; managed run_plan owns transport policy.
        return cls(base_url=settings.base_url,api_key=key,model=settings.model)
    if settings.api_mode!="chat_completions":
        raise ValueError("Managed transport supports only the accepted Chat Completions mode")
    import httpx
    from openai import AsyncOpenAI
    from planforge.provider_transport import BoundedTransport
    transport = BoundedTransport(provider_policy,settings.base_url+"/chat/completions")
    http = httpx.AsyncClient(transport=transport,follow_redirects=False,trust_env=False,
                             timeout=settings.provider_attempt_timeout_seconds)
    client = AsyncOpenAI(base_url=settings.base_url,api_key=key,max_retries=0,
                         http_client=http,timeout=settings.provider_attempt_timeout_seconds)
    provider_policy.client = client
    native = cls(async_client=client,model=settings.model,api_key=key,base_url=settings.base_url)
    provider_policy.enabled = True
    return native
