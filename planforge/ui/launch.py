"""Launch the local-only dashboard using trusted Settings (including .env)."""
import subprocess
import sys

from planforge.config import ROOT, load_settings


def main():
    try:
        settings = load_settings()
    except ValueError:
        print("Invalid PlanForge configuration; check .env.",file=sys.stderr)
        return 2
    return subprocess.call([sys.executable,"-m","streamlit","run",str(ROOT/"app.py"),
        "--server.address","127.0.0.1","--server.port",str(settings.ui_port),
        "--browser.gatherUsageStats","false"],cwd=ROOT)


if __name__=="__main__":
    raise SystemExit(main())
