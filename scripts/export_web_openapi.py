"""Deterministic public OpenAPI export, no environment or workspace startup."""
import argparse
import json
from pathlib import Path

from planforge.api.app import create_app
from planforge.config import Settings, ROOT


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    content = json.dumps(create_app(Settings.from_env({})).openapi(),
                         indent=2, sort_keys=True, ensure_ascii=True) + "\n"
    if args.check:
        snapshot = ROOT / "docs" / "openapi.json"
        if not snapshot.is_file() or snapshot.read_text(encoding="utf-8") != content:
            raise SystemExit("OpenAPI snapshot differs; regenerate with scripts.export_web_openapi")
    else:
        print(content, end="")


if __name__ == "__main__":
    main()
