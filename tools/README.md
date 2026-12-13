# Developer tools

Run diagnostics from the repository root with `python -m`. Install the app dependencies first. Diagnostics that import `requests` also need `python -m pip install requests`.

| Task | Command |
| --- | --- |
| Check the running Dashboard and its data mode | `python -m tools.diagnostics.dashboard_status` |
| Inspect today's calendar response | `python -m tools.diagnostics.check_calendar_display` |
| Check the configured Square connection | `python -m tools.diagnostics.square.probe_square_connection` |
| Investigate missing Square appointments | `python -m tools.diagnostics.square.diagnose_missing_appointments` |

The status check uses the same port as `run.py` and returns a nonzero exit code if the status endpoint is unavailable or responds with unexpected data. Some other diagnostics connect to the configured Square account and can print appointment or customer details. Keep that output local. Scripts tied to a specific date or booking are investigation aids.

Use `python -m pytest` for automated tests. See the [Dashboard guide](../README_FASTAPI.md#quick-start) for startup and the mock-data demo.
