"""Container readiness probe. No provider calls, proxy use or credential output."""
from contextlib import closing
from http.client import HTTPConnection, HTTPException
import json

from planforge.config import Settings


def main():
    try:
        port = Settings.from_env().ui_port
        with closing(HTTPConnection("127.0.0.1", port, timeout=3)) as connection:
            connection.request("GET", "/health")
            response = connection.getresponse()
            if response.status == 200 and json.loads(response.read(1024)) == {"ready": True}:
                return 0
    except (OSError, ValueError, HTTPException):
        pass
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
