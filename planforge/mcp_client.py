"""Trusted host-side MCP stdio lifecycle; agent reads use the scoped adapter."""
from __future__ import annotations

from contextlib import AsyncExitStack, asynccontextmanager
from dataclasses import dataclass
import os
from pathlib import Path
import sys
import tempfile

from mcp import Client, StdioServerParameters
from mcp.client.stdio import get_default_environment

from planforge.config import ROOT
from planforge.memory import ProjectError, _safe
from planforge.mcp_contract import (MAX_SCOPE_BYTES, MCPBoundaryError, TOOL_NAMES,
    argument_error, build_scope, canonical, checked_response, failure, tool_schemas)


@dataclass(frozen=True)
class SaveGrant:
    """Trusted application input. Does not itself prove native acceptance."""
    candidate: dict
    expected_revision: int
    capacity_hours: int | float
    run_id: str
    known_source_ids: frozenset[str] = frozenset()
    knowledge_sources: list[dict] | None = None


class ProjectMCPClient:
    def __init__(self,client,selected,secret,scope_path):
        self._client = client
        self._selected = selected
        self._secret = secret
        self.scope_path = scope_path
        self._tools = None

    async def list_tools(self):
        try:
            result = await self._client.list_tools()
            if (result.next_cursor is not None or len(result.tools)!=len(TOOL_NAMES)
                    or {tool.name:tool.input_schema for tool in result.tools}!=tool_schemas()):
                raise MCPBoundaryError("invalid_response")
            self._tools = result.tools
            return list(self._tools)
        except MCPBoundaryError:
            raise
        except Exception:
            raise MCPBoundaryError("protocol_error") from None

    async def call(self,name,arguments=None):
        args = {} if arguments is None else arguments
        error = argument_error(name,args)
        if error:
            return failure(error)
        try:
            _safe(args,self._secret)
            if self._tools is None:
                await self.list_tools()
            # Use underlying SDK session once. No high-level claim/input or
            # header-mismatch re-list/retry loop for mutation requests.
            result = await self._client.session.call_tool(name,args,read_timeout_seconds=8)
            return checked_response(name,result,self._selected,self._secret,arguments=args)
        except ProjectError as exc:
            return failure(exc.code)
        except Exception:
            return failure("protocol_error")


@asynccontextmanager
async def open_project_client(settings,selected_project,*,create_name=None,save_grant=None):
    """Spawn a scoped child; host determines permission and actual acceptance.

    No model may call this factory or alter the private scope. No dotenv read.
    The child receives only standard OS env, no provider API key.
    """
    if save_grant is not None and not isinstance(save_grant,SaveGrant):
        raise MCPBoundaryError("invalid_grant")
    scope = build_scope(settings,selected_project,create_name,save_grant)
    data = canonical(scope).encode("utf-8")
    if len(data)>MAX_SCOPE_BYTES:
        raise MCPBoundaryError("invalid_scope")
    caller_error = None
    async with AsyncExitStack() as stack:
        try:
            # SDK merges its own OS allowlist even when env={}; reject a configured
            # credential embedded in an inherited value instead of leaking it.
            _safe(get_default_environment(),settings.api_key)
            directory = stack.enter_context(tempfile.TemporaryDirectory(prefix="planforge-mcp-"))
            path = Path(directory).resolve()/"scope.json"
            fd = os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
            with os.fdopen(fd,"wb") as stream:
                stream.write(data)
            params = StdioServerParameters(command=sys.executable,
                args=["-E","-s","-m","planforge.mcp_server","--scope",str(path)],
                cwd=ROOT,env={})
            client = await stack.enter_async_context(Client(params,read_timeout_seconds=8))
        except (ProjectError,MCPBoundaryError):
            raise
        except Exception:
            raise MCPBoundaryError("protocol_error") from None
        # Exit the SDK task groups normally before re-raising a caller error;
        # passing the exception into AnyIO wraps it in an ExceptionGroup.
        # Cancellation (BaseException) still follows the SDK cancellation path.
        try:
            yield ProjectMCPClient(client,selected_project,settings.api_key,path)
        except Exception as exc:
            caller_error = exc
    if caller_error is not None:
        raise caller_error
