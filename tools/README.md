# Developer tools

From the repository root, run `python -m tools.diagnostics.dashboard_status` to check the Dashboard and its data mode.

The status check uses the same port as `run.py` and returns a nonzero exit code if the status endpoint is unavailable or responds with unexpected data.

Use `python -m pytest` for automated tests. See the [Dashboard guide](../docs/dashboard.md#quick-start) for startup and the mock-data demo.
