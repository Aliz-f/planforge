"""Shared Microsoft Agent Framework client factory; no automatic API fallback."""
from planforge.config import Settings

def create_client(settings: Settings):
    from agent_framework.openai import OpenAIChatClient, OpenAIChatCompletionClient
    cls = {"responses": OpenAIChatClient,
           "chat_completions": OpenAIChatCompletionClient}[settings.api_mode]
    return cls(base_url=settings.base_url, api_key=settings.require_key(), model=settings.model)
