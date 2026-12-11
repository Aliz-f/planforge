"""CI-only actual API and native SDK using the existing synthetic loopback gateway.

Mounted from the checkout only during CI; not shipped in the production image.
No external network or real credentials. Only the provider endpoint is replaced.
"""
import argparse
from dataclasses import replace
from pathlib import Path
from threading import Event

import uvicorn

from planforge.api.app import create_app
from planforge.api.frontend import BUILD_ROOT
from planforge.config import Settings
from test_orchestration import local_gateway


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("complete", "blocked"))
    args = parser.parse_args()
    with local_gateway("critic_fixed") as (gateway, _):
        gateway.memory_calls = [("get_project", {})]
        gateway.rag_queries = [{"query": "SQLite concurrent writes", "top_k": 1}]
        gateway.rag_cite = True
        gateway.rag_inline_citation = True
        if args.mode == "blocked":
            # Signal that an actual native provider HTTP request arrived;
            # never let the fixture complete before the deliberate signal.
            def blocked(body):
                Path("/tmp/provider-entered").touch()
                Event().wait(120)
                raise RuntimeError("Test-only blocked provider")
            gateway.reply = blocked
            gateway.expected_disconnect = True
        settings = replace(Settings.from_env({
            "LEHMUS_API_KEY": "synthetic-container-lifecycle",
            "PLANFORGE_PROVIDER_ATTEMPT_TIMEOUT_SECONDS": "120",
            "PLANFORGE_RUN_TIMEOUT_SECONDS": "180",
        }), base_url=gateway.base_url)
        # Match production container listener, actual Workspace and RunManager.
        # Test-only dataclass replacement does not relax HTTPS config in production.
        uvicorn.run(create_app(settings, frontend_root=BUILD_ROOT), host="0.0.0.0",
                    port=settings.ui_port, workers=1, reload=False,
                    proxy_headers=False, access_log=False, timeout_graceful_shutdown=15)
        if args.mode == "complete" and gateway.failure is not None:
            raise RuntimeError("Synthetic loopback gateway failed")


if __name__ == "__main__":
    main()
