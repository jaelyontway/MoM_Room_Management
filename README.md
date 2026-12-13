# Spa Room Management Dashboard

A front-desk dashboard that turns Square appointments into a room schedule. Staff can view bookings by therapist, see room assignments and conflicts, and adjust the schedule from one screen.

## Try it with sample bookings

From a fresh checkout on Windows, run:

```powershell
python -m pip install -r requirements.txt
.\quick_start.ps1
```

Open [the Dashboard](http://127.0.0.1:8002/) and select **Today** to load the calendar. With no Square credentials configured, the app generates sample bookings and creates an empty local SQLite database on first startup. Room labels appear on assigned appointments.

## How it works

The FastAPI backend fetches bookings, applies room constraints, and stores assignment overrides in SQLite. The calendar renders the result in the browser. The [room assignment notes](docs/room-assignment.md) explain how the scheduler uses gaps to preserve capacity for later appointments.

- [Dashboard guide](docs/dashboard.md) covers Windows startup, LAN access, restart, and the calendar API.
- [Square setup](docs/square.md) covers connecting a Square account.
- [Voice booking](docs/voice-booking.md) describes the voice booking feature.
- [Developer tools](tools/README.md) lists manual Dashboard checks.

## Run tests

```powershell
python -m pip install pytest
python -m pytest
```
