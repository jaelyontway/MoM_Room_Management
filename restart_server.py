"""Compatibility entry point for the Windows Dashboard restart script."""
from pathlib import Path
import subprocess
import sys


if __name__ == "__main__":
    script = Path(__file__).with_suffix(".ps1")
    sys.exit(subprocess.call(["powershell.exe", "-NoProfile", "-File", str(script), *sys.argv[1:]]))
