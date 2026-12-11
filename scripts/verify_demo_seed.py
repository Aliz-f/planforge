"""Local owner-only CLI for the shared offline demo seed verifier."""
import argparse
import json
from pathlib import Path

from planforge.config import ROOT, load_settings
from planforge.demo_evidence import AcceptanceError, require
from planforge.demo_seed import discover, verify_seed


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--seed", type=Path, help="Explicit trusted complete seed directory")
    parser.add_argument("--check-configured-key", action="store_true",
                        help="Also scan for the locally configured key; never prints it")
    args = parser.parse_args(argv)
    try:
        if args.seed is None:
            candidates = discover(ROOT / "data")
            if len(candidates) != 1:
                print("Expected exactly one completed manifest; select explicitly with --seed.")
                for path in candidates:
                    print(path)
                return 1
            source = candidates[0]
        else:
            source = args.seed.absolute()
        secret = load_settings().api_key if args.check_configured_key else ""
        if args.check_configured_key:
            require(bool(secret), "No configured key available for requested check")
        summary = verify_seed(source, secret=secret)
        print("Verified local seed:", source)
        print(json.dumps(summary, indent=2, sort_keys=True))
        print("Human privacy/licensing/redistribution review still required. Do not share raw databases.")
        return 0
    except (Exception, KeyboardInterrupt) as exc:
        # Fixed verifier errors only; never dump raw source, payloads or exceptions.
        print("Seed verification failed:", str(exc) if isinstance(exc, AcceptanceError) else type(exc).__name__)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
