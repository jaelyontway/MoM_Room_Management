"""Check that the local dec_spa Dashboard responds and report its data mode."""
import json
import sys
from urllib.request import urlopen

from run import PORT


def main():
    url = f"http://127.0.0.1:{PORT}/api/status"
    try:
        with urlopen(url, timeout=5) as response:
            status = json.load(response)
    except (OSError, ValueError) as error:
        print(f"Dashboard status unavailable at {url}: {error}", file=sys.stderr)
        return 1

    if not isinstance(status, dict) or not isinstance(status.get("using_real_api"), bool):
        print(f"Unexpected Dashboard status response from {url}.", file=sys.stderr)
        return 1

    mode = "Square API" if status["using_real_api"] else "Mock data"
    print(f"Dashboard ready at http://127.0.0.1:{PORT}/ ({mode}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
