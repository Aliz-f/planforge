"""Trusted compiled UI snapshot; no request-controlled filesystem access."""
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
import re
from types import MappingProxyType
from typing import Mapping

from fastapi import Request
from starlette.responses import Response

from .security import error, UI_DOCUMENT_SCOPE

BUILD_ROOT = Path(__file__).resolve().parents[2] / "frontend" / "dist"
ASSET_NAME = re.compile(r"[A-Za-z0-9_-]+-[A-Za-z0-9_-]{8,}\.(?:js|css)\Z")
IDENTITY = r"[A-Za-z0-9_-]{1,64}"
REVISION = r"(?:0|[1-9][0-9]{0,15})"
EXECUTION = r"(?:overview|live|events|messages|tools|changes|metrics|export)"
ROADMAP = r"(?:overview|tasks|requirements|architecture|review|save)"
UI_PATH = re.compile(
    rf"(?:/|/(?:planning/new|history|settings|execution|roadmap)/?"
    rf"|/(?:projects/{IDENTITY}/)?runs/{IDENTITY}/(?:execution(?:/{EXECUTION})?|roadmap(?:/{ROADMAP})?)/?"
    rf"|/projects/{IDENTITY}/revisions/(?:compare|{REVISION}/roadmap(?:/{ROADMAP})?)/?)\Z"
)
MAX_SAFE_REVISION = 9_007_199_254_740_991
MAX_FILE = 32 * 1024 * 1024
MAX_BUILD = 64 * 1024 * 1024


class FrontendBuildError(RuntimeError):
    """Build unavailable or outside the intentionally small supported format."""


class _Entry(HTMLParser):
    def __init__(self):
        super().__init__()
        self.references = []
        self.scripts = []
        self.styles = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "script":
            src = values.get("src")
            self.scripts.append(src)
            self.references.append(src)
        elif tag == "link" and values.get("rel") in ("stylesheet", "modulepreload", "icon"):
            href = values.get("href")
            self.references.append(href)
            if values["rel"] == "stylesheet":
                self.styles.append(href)


@dataclass(frozen=True)
class FrontendBuild:
    files: Mapping[str, tuple[bytes, str]]

    @classmethod
    def load(cls, root: Path):
        """Read only fixed entry/favicon and flat hashed JS/CSS into a bounded snapshot.

        The operator's build directory is trusted input, not a sandbox for malicious
        build code. Symlinks and unsupported outputs fail closed or are excluded.
        No path from an HTTP request is ever opened.
        """
        try:
            root = Path(root)
            assets = root / "assets"
            if root.is_symlink() or assets.is_symlink() or not assets.is_dir():
                raise ValueError("Invalid build directory")
            files = {}
            total = 0

            def read(name, path, media):
                nonlocal total
                if path.is_symlink() or not path.is_file():
                    raise ValueError("Invalid build file")
                with path.open("rb") as handle:
                    data = handle.read(min(MAX_FILE, MAX_BUILD - total) + 1)
                if not data or len(data) > MAX_FILE or total + len(data) > MAX_BUILD:
                    raise ValueError("Build size exceeded")
                total += len(data)
                files[name] = (data, media)

            read("/index.html", root / "index.html", "text/html")
            read("/favicon.png", root / "favicon.png", "image/png")
            for path in sorted(assets.iterdir()):
                if ASSET_NAME.fullmatch(path.name):
                    read("/assets/" + path.name, path,
                         "text/javascript" if path.suffix == ".js" else "text/css")
            entry = _Entry()
            entry.feed(files["/index.html"][0].decode("utf-8"))
            if (not entry.scripts or not entry.styles
                    or any(ref not in files or ref == "/index.html" for ref in entry.references)
                    or any(files[ref][1] != "text/javascript" for ref in entry.scripts)
                    or any(files[ref][1] != "text/css" for ref in entry.styles)):
                raise ValueError("Missing or unsupported build references")
            return cls(MappingProxyType(files))
        except (OSError, ValueError, UnicodeError, RecursionError):
            raise FrontendBuildError(
                "Compiled frontend unavailable or invalid. Run npm ci, npm run build and "
                "npm run verify:production in frontend/; then restart with --serve-ui."
            ) from None

    def install(self, app):
        async def serve(request: Request):
            path = request.scope["path"]
            raw = request.scope.get("raw_path", b"")
            # UI paths/asset names are ASCII; do not normalize encoded separators,
            # dot segments, aliases or other ambiguous forms into trusted paths.
            if (raw and raw != path.encode("ascii", errors="replace")) or not path.isascii():
                return error(404, "not_found", "Requested page unavailable.")
            if UI_PATH.fullmatch(path):
                revision = request.path_params.get("revision")
                if revision is not None and int(revision) > MAX_SAFE_REVISION:
                    return error(404, "not_found", "Requested page unavailable.")
                data, media = self.files["/index.html"]
                request.scope[UI_DOCUMENT_SCOPE] = True
            elif path != "/index.html" and path in self.files:
                data, media = self.files[path]
            else:
                return error(404, "not_found", "Requested page unavailable.")
            return Response(data if request.method == "GET" else b"", media_type=media,
                            headers={"Content-Length": str(len(data))})

        routes = ["/", "/planning/new", "/history", "/settings", "/execution", "/roadmap",
                  "/runs/{run_id}/execution", "/runs/{run_id}/execution/{view}",
                  "/runs/{run_id}/roadmap", "/runs/{run_id}/roadmap/{view}",
                  "/projects/{project_id}/runs/{run_id}/execution",
                  "/projects/{project_id}/runs/{run_id}/execution/{view}",
                  "/projects/{project_id}/runs/{run_id}/roadmap",
                  "/projects/{project_id}/runs/{run_id}/roadmap/{view}",
                  "/projects/{project_id}/revisions/compare",
                  "/projects/{project_id}/revisions/{revision}/roadmap",
                  "/projects/{project_id}/revisions/{revision}/roadmap/{view}"]
        for path in routes:
            app.add_api_route(path, serve, methods=["GET", "HEAD"], include_in_schema=False)
            if path != "/":
                app.add_api_route(path + "/", serve, methods=["GET", "HEAD"], include_in_schema=False)
        for path in ("/favicon.png", "/assets/{asset_name}"):
            app.add_api_route(path, serve, methods=["GET", "HEAD"], include_in_schema=False)
