"""Real local MCP stdio server. Start only with a private host-issued scope."""
from __future__ import annotations

import asyncio
import logging
import os
from pathlib import Path
import stat
import sys

from mcp import types
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server

from planforge.memory import ProjectRepository, ProjectError, _payload
from planforge.mcp_contract import (MAX_SCOPE_BYTES, SUMMARY_FIELDS, MCPBoundaryError,
    TOOL_NAMES, argument_error, canonical, check_scope, digest, failure, parse_json,
    success, tool_schemas)

_DESCRIPTIONS = {
    "list_projects":"List only the selected project's summary, or an empty list.",
    "get_project":"Retrieve the selected project's current accepted revision.",
    "create_project":"Create only the exact selected project and host-authorized name.",
    "save_project_plan":"Save only the exact host-authorized accepted candidate and revision.",
}
# SDK 2.3.0 stdio defaults plus the POSIX Python locale bootstrap variable.
_ALLOWED_ENV = frozenset(("HOME","LOGNAME","PATH","SHELL","TERM","USER","LC_CTYPE",
    "APPDATA","HOMEDRIVE","HOMEPATH","LOCALAPPDATA","PATHEXT","PROCESSOR_ARCHITECTURE",
    "SYSTEMDRIVE","SYSTEMROOT","TEMP","USERNAME","USERPROFILE"))


def read_scope(path):
    try:
        p = Path(path)
        if not p.is_absolute() or p.resolve()!=p:
            raise ValueError
        parent = p.parent.lstat()
        info = p.lstat()
        if (not stat.S_ISDIR(parent.st_mode) or not stat.S_ISREG(info.st_mode)
                or info.st_nlink!=1 or info.st_size>MAX_SCOPE_BYTES):
            raise ValueError
        if os.name=="posix" and (parent.st_uid!=os.getuid() or info.st_uid!=os.getuid()
                                  or parent.st_mode & 0o077 or info.st_mode & 0o077):
            raise ValueError
        with p.open("rb") as stream:
            raw = stream.read(MAX_SCOPE_BYTES+1)
        if len(raw)>MAX_SCOPE_BYTES:
            raise ValueError
        return check_scope(parse_json(raw))
    except (OSError,ValueError,TypeError,RuntimeError,RecursionError):
        raise MCPBoundaryError("invalid_scope") from None


class ScopedProjectTools:
    """One selected project; permissions are startup state, never tool inputs."""
    def __init__(self,scope):
        scope = check_scope(scope)
        self.selected = scope["selected_project"]
        self.create_name = scope["create_name"]
        self.save_grant = scope["save"]
        self.repository = ProjectRepository(Path(scope["db_path"]))

    def call(self,name,args):
        code = argument_error(name,args)
        if code:
            return failure(code)
        if name!="list_projects" and args["project_id"]!=self.selected:
            return failure("project_scope_denied")
        try:
            if name=="list_projects":
                try:
                    record = self.repository.get(self.selected)
                except ProjectError as exc:
                    if exc.code=="not_found":
                        return success([])
                    raise
                return success([{k:record[k] for k in SUMMARY_FIELDS}])
            if name=="get_project":
                return success(self.repository.get(self.selected))
            if name=="create_project":
                if self.create_name is None or args["name"]!=self.create_name:
                    return failure("write_not_authorized")
                self.create_name = None
                return success(self.repository.create(self.selected,args["name"]))
            grant = self.save_grant
            if grant is None or args["expected_revision"]!=grant["expected_revision"]:
                return failure("write_not_authorized")
            observed = frozenset(grant["known_source_ids"])
            try:
                payload = _payload(args["plan"],grant["capacity_hours"],observed,
                                   grant["knowledge_sources"],"")
            except ProjectError:
                return failure("write_not_authorized")
            if digest(payload)!=grant["digest"]:
                return failure("write_not_authorized")
            # Consume before attempting the mutation; never retry automatically.
            self.save_grant = None
            return success(self.repository.save(self.selected,grant["expected_revision"],
                args["plan"],capacity_hours=grant["capacity_hours"],run_id=grant["run_id"],
                known_source_ids=observed,knowledge_sources=grant["knowledge_sources"]))
        except ProjectError as exc:
            return failure(exc.code)


def create_server(scope):
    service = ScopedProjectTools(scope)
    schemas = tool_schemas()

    async def list_tools(_ctx,params):
        return types.ListToolsResult(tools=[
            types.Tool(name=name,description=_DESCRIPTIONS[name],input_schema=schemas[name])
            for name in TOOL_NAMES])

    async def call_tool(_ctx,params):
        # No awaits around permission check, grant consumption and local write.
        # Bounded SQLite waits serialize concurrent calls within this process.
        try:
            value = service.call(params.name,{} if params.arguments is None else params.arguments)
        except Exception:
            value = failure("protocol_error")
        return types.CallToolResult(content=[types.TextContent(type="text",text=canonical(value))],
                                    structured_content=value,is_error=not value["ok"])

    return Server("planforge-project-memory",version="0.1.0",on_list_tools=list_tools,
                  on_call_tool=call_tool,get_tool_input_schema=schemas.get)


async def serve(scope):
    server = create_server(scope)
    async with stdio_server() as (read,write):
        await server.run(read,write,server.create_initialization_options())


def main():
    # Keep SDK/third-party exception logs out of stdout and stderr. Startup
    # diagnostics are fixed; the application sees structured protocol errors.
    logging.disable(logging.CRITICAL)
    try:
        if len(sys.argv)!=3 or sys.argv[1]!="--scope" or set(os.environ)-_ALLOWED_ENV:
            raise MCPBoundaryError("invalid_scope")
        scope = read_scope(sys.argv[2])
        asyncio.run(serve(scope))
    except Exception:
        sys.stderr.write("project_mcp_start_or_transport_failed\n")
        return 1
    return 0


if __name__=="__main__":
    raise SystemExit(main())
