"""Windows.Media.Ocr helper — printed Square header initials and hour labels."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from typing import Any, Dict, List


_PS1 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "win_ocr.ps1")


def ocr_words(image_path: str, timeout_sec: int = 45) -> List[Dict[str, Any]]:
    """Return [{text, x, y, w, h}, ...] from Windows OCR, or [] if unavailable."""
    if sys.platform != "win32" or not os.path.isfile(_PS1) or not os.path.isfile(image_path):
        return []
    try:
        proc = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy", "Bypass",
                "-File", _PS1,
                "-ImagePath", image_path,
            ],
            capture_output=True,
            text=True,
            timeout=timeout_sec,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return []
    raw = (proc.stdout or "").strip()
    if not raw:
        return []
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return []
    if isinstance(data, dict):
        data = [data]
    out: List[Dict[str, Any]] = []
    for row in data or []:
        if not isinstance(row, dict):
            continue
        text = str(row.get("text") or "").strip()
        if not text:
            continue
        try:
            out.append({
                "text": text,
                "x": float(row.get("x") or 0),
                "y": float(row.get("y") or 0),
                "w": float(row.get("w") or 0),
                "h": float(row.get("h") or 0),
            })
        except (TypeError, ValueError):
            continue
    return out
