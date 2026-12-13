# Quick Setup Guide - New Computer

> 历史记录。当前 Dashboard 启动、端口和重启命令见 [Dashboard Quick Start](../../README_FASTAPI.md#quick-start)。

## Prerequisites

- Python 3.8+ installed
- Git installed
- Internet connection

```

**Note:** On some systems, you may need to use:
- `pip3` instead of `pip`
- `python -m pip install -r requirements.txt`

## Step 3: Set Up Environment Variables

1. Copy the example environment file:
   ```bash
   copy env.example .env
   ```
   (On Linux/Mac: `cp env.example .env`)

2. Edit `.env` file and add your Square API credentials:
   ```
   SQUARE_ACCESS_TOKEN=your_access_token_here
   SQUARE_APPLICATION_ID=your_application_id_here
   SQUARE_LOCATION_ID=your_location_id_here
   SQUARE_ENVIRONMENT=production
   COUPLES_MASSAGE_SERVICE_NAME_PATTERN=couple
   ```

**Important:** 
- If you don't have Square API credentials yet, the app will work with mock data (test data)
- **After editing `.env`, you MUST restart the server** for changes to take effect
- See `FIX_SQUARE_API_CONNECTION.md` for detailed troubleshooting if you see "Using Mock Data" instead of real data

**Customer visit count (real Square only):** The calendar reads a **number** custom attribute on the Square customer profile (attribute keys tried: `visits`, `visit_count`, or `Visits`). That value drives the **1stV** badge when it is `1` and **LOYAL** + gold name when it is **20 or more**. Mock bookings do not include this field.

## Step 4: Run the Server

### Option 1: Using the run script (Recommended)
```bash
python run_fresh.py
```

### Option 2: Using uvicorn directly
```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### Option 3: Using kill ports script first (if port is busy)
```powershell
# On Windows PowerShell
.\restart_server.ps1
python .\run_fresh.py
```

## Step 5: Access the Dashboard

Open your web browser and navigate to:
- **Dashboard**: http://127.0.0.1:8000/
- **API Docs**: http://127.0.0.1:8000/docs

## Troubleshooting

### Port Already in Use
If port 8000 is busy, the script will automatically try ports 8001-8010, or 9000-9010.

To manually kill processes on ports:
```powershell
# Windows PowerShell
.\restart_server.ps1

# Or manually:
# Press Ctrl+C in this Dashboard's server terminal.
```

### Module Not Found Errors
Make sure you're in the project root directory and all dependencies are installed:
```bash
pip install -r requirements.txt
```

### Database Issues
The SQLite database (`room_assignments.db`) will be automatically created on first run. If you encounter issues, you can delete it to reset:
```bash
# Delete the database (on next run, it will be recreated)
del room_assignments.db
```

### Square API Not Working (Using Mock Data)
If the dashboard shows "⚠ Using Mock Data" instead of "✓ Connected to Real Square API":

1. **Check `.env` file exists** and contains your Square credentials
2. **Verify format**: No spaces around `=`, no quotes around values
3. **Restart the server** after editing `.env` (required!)
4. **Check server logs** for error messages
5. **See detailed guide**: `FIX_SQUARE_API_CONNECTION.md` for step-by-step troubleshooting

Quick checks:
- Server logs should show "Square API: CONNECTED"
- Dashboard header should show green "✓ Connected to Real Square API" badge
- If still using mock data after restart, check server logs for specific error messages

## Verification

After starting the server, you should see:
1. Server running on http://127.0.0.1:8000/
2. Calendar grid with therapists listed
3. Appointments showing on the calendar (if any exist for the selected date)

## Next Steps

- Select a date and click "Load Day" to view appointments
- Click on room numbers to manually change room assignments
- The system automatically assigns rooms based on priority rules

