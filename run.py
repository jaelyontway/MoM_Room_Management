#!/usr/bin/env python
"""Start the dec_spa FastAPI dashboard."""
import argparse

PORT = 8002


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lan", action="store_true", help="Allow access from other devices on the LAN.")
    parser.add_argument("--print-port", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.print_port:
        print(PORT)
        return

    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0" if args.lan else "127.0.0.1", port=PORT)


if __name__ == "__main__":
    main()
