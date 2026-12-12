"""Desk translation box: English to Simplified Chinese, and Chinese to English."""
from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request

_MAX_CHARS = 500
_CJK = re.compile(r"[\u3400-\u9fff]")
_LATIN = re.compile(r"[A-Za-z]")


def translate_target(text: str) -> str:
    """'en' when the text is mainly Chinese, otherwise Simplified Chinese."""
    cjk = len(_CJK.findall(text or ""))
    latin = len(_LATIN.findall(text or ""))
    if cjk > 0 and cjk >= latin:
        return "en"
    return "zh"


def translate_to_zh(text: str) -> str:
    return translate_desk(text)["text"]


def translate_desk(text: str) -> dict:
    raw = " ".join((text or "").split())
    if not raw:
        return {"text": "", "to": "zh"}
    if len(raw) > _MAX_CHARS:
        raw = raw[:_MAX_CHARS]
    to = translate_target(raw)
    tl = "en" if to == "en" else "zh-CN"
    query = urllib.parse.urlencode(
        {
            "client": "gtx",
            "sl": "auto",
            "tl": tl,
            "dt": "t",
            "q": raw,
        }
    )
    req = urllib.request.Request(
        "https://translate.googleapis.com/translate_a/single?" + query,
        headers={"User-Agent": "Mozilla/5.0"},
    )
    with urllib.request.urlopen(req, timeout=8) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    parts = []
    for chunk in (data[0] if isinstance(data, list) and data else []) or []:
        if chunk and chunk[0]:
            parts.append(str(chunk[0]))
    return {"text": "".join(parts).strip(), "to": to}
