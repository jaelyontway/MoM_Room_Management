# Connect the Dashboard to Square

To use live bookings, copy `env.example` to `.env` in the repository root. Set `SQUARE_ACCESS_TOKEN`, `SQUARE_LOCATION_ID`, and `SQUARE_ENVIRONMENT` for the same Square account and environment. Use `sandbox` for a Square sandbox or `production` for a live account. Keep `.env` local.

Start the Dashboard with `.\quick_start.ps1`. Check [API status](http://127.0.0.1:8002/api/status) and confirm `using_real_api` is true. If the Dashboard still shows Mock data, run `python -m tools.diagnostics.square.probe_square_connection` to check the configured account and location. For the selected date, `python -m tools.diagnostics.check_calendar_display` checks the calendar response.

See the [Dashboard guide](dashboard.md#quick-start) for startup and restart.
