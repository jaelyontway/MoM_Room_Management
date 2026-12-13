# Connect the Dashboard to Square

To use live bookings, copy `env.example` to `.env` in the repository root. Set `SQUARE_ACCESS_TOKEN`, `SQUARE_LOCATION_ID`, and `SQUARE_ENVIRONMENT` for the same Square account and environment. Use `sandbox` for a Square sandbox or `production` for a live account. Keep `.env` local.

Start the Dashboard with `.\quick_start.ps1`. Check [API status](http://127.0.0.1:8002/api/status) and confirm `using_real_api` is true. If Mock data still appears, check that the token and location belong to the configured environment, then restart the Dashboard.

See the [Dashboard guide](dashboard.md#quick-start) for startup and restart.
