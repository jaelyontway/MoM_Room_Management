"""Parse a Square iOS calendar screenshot with handwritten room numbers.

Wife writes rooms under each Square orig masseuse column. Empty orig columns with a
number are availability hints or couple-add spots — never new bookings.
"""
from __future__ import annotations

import io
import os
import re
import tempfile
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Any, Dict, List, Optional, Sequence, Tuple

from dateutil import parser as dateutil_parser
from dateutil import tz as dateutil_tz
from PIL import Image, ImageOps

from app.win_ocr import ocr_words

VALID_ROOMS = ("0", "1", "2", "3", "4", "5", "6", "02D")
_TEMPLATES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "handwriting_digit_templates")
_VEC_N = 16
_HOUR_RE = re.compile(
    r"^(?:(?P<h12>1[0-2]|[1-9]|IO|I0|l0|lo)\s*(?P<ap>A\.?M\.?|P\.?M\.?)|(?P<h24>[01]?\d|2[0-3])(?P<ap2>AM|PM|A\.M\.|P\.M\.))$",
    re.I,
)
_TWO_LETTER = re.compile(r"^[A-Z]{2}$")
_MONTHS = {
    "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6,
    "july": 7, "august": 8, "september": 9, "october": 10, "november": 11, "december": 12,
}


def square_orig_initials(name: str) -> str:
    """Square staff column code: first letter of first name + first letter of last token."""
    parts = [p for p in re.split(r"\s+", (name or "").strip()) if p]
    if not parts:
        return ""
    if len(parts) == 1:
        token = re.sub(r"[^A-Za-z]", "", parts[0])
        return token[:2].upper()
    a = re.sub(r"[^A-Za-z]", "", parts[0])
    b = re.sub(r"[^A-Za-z]", "", parts[-1])
    if not a:
        return ""
    return (a[0] + (b[0] if b else "")).upper()


def normalize_room_token(text: str) -> Optional[str]:
    """Map handwriting / UI tokens to stored room keys. 0+2 and 02C → 02D."""
    raw = (text or "").strip().upper().replace(" ", "")
    raw = raw.replace("×", "+").replace("X", "+")
    if not raw:
        return None
    if raw in ("02D", "02C", "0+2", "2+0", "02", "0AND2"):
        return "02D"
    if raw in VALID_ROOMS:
        return raw
    m = re.fullmatch(r"0\+?2|2\+?0", raw)
    if m:
        return "02D"
    if re.fullmatch(r"[0-6]", raw):
        return raw
    return None


def local_hhmm_minutes(iso_str: str) -> Optional[int]:
    if not iso_str:
        return None
    try:
        dt = dateutil_parser.parse(str(iso_str))
    except (ValueError, TypeError, OverflowError):
        return None
    if dt.tzinfo is not None:
        dt = dt.astimezone(dateutil_tz.tzlocal())
    return dt.hour * 60 + dt.minute


def _skip_event(ev: Dict[str, Any]) -> bool:
    room = str(ev.get("room") or "").strip().upper()
    if room == "ADDON":
        return True
    svc = str(ev.get("display_service") or ev.get("service") or "").strip().lower()
    if svc in ("cupping", "aromatherapy", "pain relief oil", "pain relief cream", "eye spa") and (
        local_hhmm_minutes(ev.get("end_at") or "") or 0
    ) - (local_hhmm_minutes(ev.get("start_at") or "") or 0) < 25:
        return True
    return False


def _physical_rooms(room: str) -> List[str]:
    r = (room or "").strip().upper()
    if r == "02D":
        return ["0", "2"]
    return [r] if r else []


@dataclass
class ReviewItem:
    kind: str
    message: str
    booking_id: Optional[str] = None
    customer: Optional[str] = None
    orig: Optional[str] = None
    time: Optional[str] = None
    room: Optional[str] = None
    extra: Optional[str] = None
    x0: Optional[int] = None
    y0: Optional[int] = None
    x1: Optional[int] = None
    y1: Optional[int] = None

    def as_dict(self) -> Dict[str, Any]:
        return {k: v for k, v in asdict(self).items() if v is not None}


@dataclass
class ApplyItem:
    booking_id: str
    room: str
    customer: str
    orig: str
    time: str
    previous_room: str
    confidence: float
    x0: int = 0
    y0: int = 0
    x1: int = 0
    y1: int = 0


@dataclass
class PhotoParseResult:
    photo_date: Optional[str]
    columns: List[str]
    applied: List[ApplyItem] = field(default_factory=list)
    unchanged: List[ApplyItem] = field(default_factory=list)
    review: List[ReviewItem] = field(default_factory=list)
    overlays: List[Dict[str, Any]] = field(default_factory=list)
    targets: List[Dict[str, Any]] = field(default_factory=list)
    image_width: int = 0
    image_height: int = 0
    mark_count: int = 0
    note: str = ""

    def as_dict(self) -> Dict[str, Any]:
        return {
            "photo_date": self.photo_date,
            "columns": self.columns,
            "applied": [asdict(x) for x in self.applied],
            "unchanged": [asdict(x) for x in self.unchanged],
            "review": [r.as_dict() for r in self.review],
            "overlays": self.overlays,
            "targets": self.targets,
            "image_width": self.image_width,
            "image_height": self.image_height,
            "mark_count": self.mark_count,
            "note": self.note,
        }


def _load_digit_templates() -> Dict[str, List[List[int]]]:
    out: Dict[str, List[List[int]]] = {}
    if not os.path.isdir(_TEMPLATES_DIR):
        return out
    for name in os.listdir(_TEMPLATES_DIR):
        if not name.lower().endswith(".png"):
            continue
        stem = os.path.splitext(name)[0]
        label = stem.split("_")[0]
        if label.lower() == "plus":
            label = "+"
        path = os.path.join(_TEMPLATES_DIR, name)
        try:
            im = Image.open(path).convert("L")
        except OSError:
            continue
        out.setdefault(label, []).append(_vec_from_mask(im))
    return out


_DIGIT_TEMPLATES: Optional[Dict[str, List[List[int]]]] = None


def _templates() -> Dict[str, List[List[int]]]:
    global _DIGIT_TEMPLATES
    if _DIGIT_TEMPLATES is None:
        _DIGIT_TEMPLATES = _load_digit_templates()
    return _DIGIT_TEMPLATES


def _vec_from_mask(im: Image.Image) -> List[int]:
    bb = im.getbbox()
    if bb:
        im = im.crop(bb)
    im = ImageOps.pad(im, (_VEC_N, _VEC_N), color=0, centering=(0.5, 0.5))
    pix = im.load()
    return [1 if pix[x, y] > 80 else 0 for y in range(_VEC_N) for x in range(_VEC_N)]


def _score_vec(a: Sequence[int], b: Sequence[int]) -> int:
    s = 0
    for i in range(min(len(a), len(b))):
        s += 1 if a[i] == b[i] else -1
    return s


def _count_holes(mask: Image.Image) -> int:
    w, h = mask.size
    pix = mask.load()
    seen = [[False] * w for _ in range(h)]

    def flood(sx: int, sy: int, ink: bool) -> int:
        if seen[sy][sx]:
            return 0
        want = 255 if ink else 0
        if (pix[sx, sy] >= 128) != ink:
            return 0
        stack = [(sx, sy)]
        seen[sy][sx] = True
        n = 0
        while stack:
            x, y = stack.pop()
            n += 1
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if 0 <= nx < w and 0 <= ny < h and not seen[ny][nx]:
                    if (pix[nx, ny] >= 128) == ink:
                        seen[ny][nx] = True
                        stack.append((nx, ny))
                    elif pix[nx, ny] < 128:
                        pass
        return n

    # flood background from edges
    for x in range(w):
        if pix[x, 0] < 128 and not seen[0][x]:
            flood(x, 0, False)
        if pix[x, h - 1] < 128 and not seen[h - 1][x]:
            flood(x, h - 1, False)
    for y in range(h):
        if pix[0, y] < 128 and not seen[y][0]:
            flood(0, y, False)
        if pix[w - 1, y] < 128 and not seen[y][w - 1]:
            flood(w - 1, y, False)
    holes = 0
    for y in range(h):
        for x in range(w):
            if pix[x, y] < 128 and not seen[y][x]:
                flood(x, y, False)
                holes += 1
    return holes


def classify_digit_crop(mask_crop: Image.Image) -> Tuple[str, float]:
    """Return (token, confidence 0-1). Token is 0-6, '+', or '?'."""
    bb = mask_crop.getbbox()
    if not bb:
        return "?", 0.0
    crop = mask_crop.crop(bb)
    w, h = crop.size
    if w < 4 or h < 8:
        return "?", 0.0
    ar = w / float(h)
    holes = _count_holes(crop)
    vec = _vec_from_mask(crop)
    best_ch, best_s, second_s = "?", -10 ** 9, -10 ** 9
    for ch, tlist in _templates().items():
        if not tlist:
            continue
        sc = max(_score_vec(vec, t) for t in tlist)
        if sc > best_s:
            second_s = best_s
            best_s = sc
            best_ch = ch
        elif sc > second_s:
            second_s = sc
    span = float(_VEC_N * _VEC_N)
    conf = max(0.0, (best_s - second_s) / span)
    # Thin stroke → 1
    if ar < 0.28 and h >= 18:
        return "1", max(conf, 0.55)
    # Plus: squat, no hole, ink in center
    if 0.7 <= ar <= 1.45 and h < 42 and holes == 0:
        pix = crop.load()
        cx, cy = w // 2, h // 2
        mid = 0
        for yy in range(max(0, cy - 2), min(h, cy + 3)):
            for xx in range(max(0, cx - 2), min(w, cx + 3)):
                if pix[xx, yy] > 80:
                    mid += 1
        if mid >= 8 and best_ch in ("+", "?", "1"):
            return "+", max(conf, 0.45)
    if best_ch == "?" or best_s < 40:
        if holes >= 1 and ar >= 0.55:
            return ("6" if h >= 55 else "0"), 0.4
        if holes >= 1 and h >= 55:
            return "6", 0.4
        return "?", 0.15
    # Hole-aware correction vs template
    if holes >= 1 and best_ch in ("2", "3", "5", "1"):
        best_ch = "6" if h >= 52 else "0"
        conf = max(conf, 0.4)
    if holes == 0 and best_ch in ("0", "6") and conf < 0.2:
        return "?", conf
    return best_ch, min(1.0, conf + 0.15)


@dataclass
class GreenMark:
    x0: int
    y0: int
    x1: int
    y1: int
    cx: float
    cy: float
    token: str
    confidence: float


def _is_handwriting_pixel(r: int, g: int, b: int) -> bool:
    """Any pen color (green, blue, red, purple…) over Square’s pale calendar."""
    mx, mn = max(r, g, b), min(r, g, b)
    chroma = mx - mn
    v = mx
    if v > 210 and chroma < 55:
        return False
    if chroma < 22:
        return False
    if chroma < 30 and v < 95:
        return False
    if v > 188 and chroma < 95:
        return False
    if g > r + 14 and g >= 48 and r < 100 and b < 100:
        return True
    return chroma >= 40 and 35 <= v <= 175


def _green_mask(im: Image.Image) -> Image.Image:
    rgb = im.convert("RGB")
    w, h = rgb.size
    px = rgb.load()
    mask = Image.new("L", (w, h), 0)
    mp = mask.load()
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            if _is_handwriting_pixel(r, g, b):
                mp[x, y] = 255
    return mask


def _blobs(mask: Image.Image) -> List[Tuple[int, int, int, int, int]]:
    w, h = mask.size
    mp = mask.load()
    seen = [[False] * w for _ in range(h)]
    blobs: List[Tuple[int, int, int, int, int]] = []
    for y in range(h):
        for x in range(w):
            if mp[x, y] < 128 or seen[y][x]:
                continue
            stack = [(x, y)]
            seen[y][x] = True
            xs: List[int] = []
            ys: List[int] = []
            while stack:
                cx, cy = stack.pop()
                xs.append(cx)
                ys.append(cy)
                for nx, ny in (
                    (cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1),
                    (cx - 1, cy - 1), (cx + 1, cy - 1), (cx - 1, cy + 1), (cx + 1, cy + 1),
                ):
                    if 0 <= nx < w and 0 <= ny < h and not seen[ny][nx] and mp[nx, ny] >= 128:
                        seen[ny][nx] = True
                        stack.append((nx, ny))
            n = len(xs)
            if n < 22:
                continue
            x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
            bw, bh = x1 - x0 + 1, y1 - y0 + 1
            if bw < 6 or bh < 10 or bw > 120 or bh > 175:
                continue
            fill = n / float(bw * bh)
            if fill > 0.72:
                continue
            blobs.append((x0, y0, x1, y1, n))
    return blobs


def extract_green_marks(im: Image.Image, y_min: float, y_max: float) -> List[GreenMark]:
    mask = _green_mask(im)
    marks: List[GreenMark] = []
    for x0, y0, x1, y1, _n in _blobs(mask):
        cy = (y0 + y1) / 2.0
        if cy < y_min - 8 or cy > y_max + 8:
            continue
        crop = mask.crop((x0, y0, x1 + 1, y1 + 1))
        token, conf = classify_digit_crop(crop)
        marks.append(GreenMark(
            x0=x0, y0=y0, x1=x1, y1=y1,
            cx=(x0 + x1) / 2.0, cy=cy,
            token=token, confidence=conf,
        ))
    marks.sort(key=lambda m: (m.cy, m.cx))
    return marks


def _word_cx(w: Dict[str, Any]) -> float:
    return float(w.get("x") or 0) + float(w.get("w") or 0) / 2.0


def _word_cy(w: Dict[str, Any]) -> float:
    return float(w.get("y") or 0) + float(w.get("h") or 0) / 2.0


def _fix_hour_token(text: str) -> str:
    t = (text or "").strip().upper().replace(" ", "")
    t = t.replace("IO", "10").replace("I0", "10").replace("LO", "10").replace("L0", "10")
    t = t.replace("IPM", "1PM").replace("IAM", "1AM")
    return t


def parse_time_axis(words: List[Dict[str, Any]], image_h: int) -> List[Tuple[int, float]]:
    """[(minutes_from_midnight, y), ...] sorted by y."""
    gutter: Dict[int, Tuple[float, float]] = {}
    for w in words:
        raw = _fix_hour_token(str(w.get("text") or ""))
        cx = _word_cx(w)
        cy = _word_cy(w)
        hour = None
        ap = ""
        m = re.fullmatch(r"(\d{1,2})(AM|PM)", raw)
        if m:
            hour, ap = int(m.group(1)), m.group(2)
        elif re.fullmatch(r"\d{1,2}", raw):
            hour = int(raw)
            for o in words:
                ot = str(o.get("text") or "").strip().upper()
                if ot in ("AM", "PM", "A.M.", "P.M.") and abs(_word_cy(o) - cy) < 18 and _word_cx(o) > cx - 4:
                    ap = "PM" if "P" in ot else "AM"
                    break
        if hour is None or not ap or hour < 1 or hour > 12:
            continue
        if _word_cy(w) < 40 or _word_cy(w) > image_h * 0.92:
            continue
        h24 = hour
        if ap.startswith("P") and hour != 12:
            h24 = hour + 12
        if ap.startswith("A") and hour == 12:
            h24 = 0
        mins = h24 * 60
        prev = gutter.get(mins)
        if prev is None or cx < prev[0]:
            gutter[mins] = (cx, cy)
    axis = [(mins, xy[1]) for mins, xy in gutter.items()]
    axis.sort(key=lambda t: t[1])
    return axis


def minutes_to_y(mins: float, axis: List[Tuple[int, float]]) -> Optional[float]:
    if len(axis) < 2:
        return None
    if mins <= axis[0][0]:
        m0, y0 = axis[0]
        m1, y1 = axis[1]
        if m1 == m0:
            return y0
        return y0 + (mins - m0) * (y1 - y0) / (m1 - m0)
    for i in range(len(axis) - 1):
        m0, y0 = axis[i]
        m1, y1 = axis[i + 1]
        if m0 <= mins <= m1:
            if m1 == m0:
                return y0
            return y0 + (mins - m0) * (y1 - y0) / (m1 - m0)
    m0, y0 = axis[-2]
    m1, y1 = axis[-1]
    if m1 == m0:
        return y1
    return y1 + (mins - m1) * (y1 - y0) / (m1 - m0)


def y_to_minutes(y: float, axis: List[Tuple[int, float]]) -> Optional[int]:
    if len(axis) < 2:
        return None
    if y <= axis[0][1]:
        m0, y0 = axis[0]
        m1, y1 = axis[1]
        if y1 == y0:
            return m0
        return int(round(m0 + (y - y0) * (m1 - m0) / (y1 - y0)))
    for i in range(len(axis) - 1):
        m0, y0 = axis[i]
        m1, y1 = axis[i + 1]
        if y0 <= y <= y1:
            if y1 == y0:
                return m0
            return int(round(m0 + (y - y0) * (m1 - m0) / (y1 - y0)))
    m0, y0 = axis[-2]
    m1, y1 = axis[-1]
    if y1 == y0:
        return m1
    return int(round(m1 + (y - y1) * (m1 - m0) / (y1 - y0)))


def parse_header_columns(
    words: List[Dict[str, Any]],
    event_initials: Sequence[str],
    extra_initials: Sequence[str],
) -> List[Tuple[str, float, float]]:
    """[(initials, x_center, x_half_width), ...] left to right."""
    candidates = {c.upper() for c in event_initials if c}
    candidates.update(c.upper() for c in extra_initials if c)
    two = []
    for w in words:
        t = re.sub(r"[^A-Za-z]", "", str(w.get("text") or "")).upper()
        if not _TWO_LETTER.match(t):
            continue
        two.append((t, _word_cx(w), _word_cy(w), float(w.get("w") or 20)))
    if not two:
        return []
    # header row = densest y-band of 2-letter codes
    two.sort(key=lambda r: r[2])
    best_row: List[Tuple[str, float, float, float]] = []
    for i, row in enumerate(two):
        band = [r for r in two if abs(r[2] - row[2]) <= 16]
        if len(band) > len(best_row):
            best_row = band
    best_row.sort(key=lambda r: r[1])
    # de-dupe overlapping
    cols: List[Tuple[str, float, float]] = []
    for t, cx, _cy, ww in best_row:
        if cols and abs(cx - cols[-1][1]) < 18:
            continue
        cols.append((t, cx, max(18.0, ww * 0.9 + 10)))
    # fill large gaps with missing event initials (Square OCR often drops one header)
    if len(cols) >= 2:
        gap_w = [cols[i + 1][1] - cols[i][1] for i in range(len(cols) - 1)]
        typical = sorted(gap_w)[max(0, (len(gap_w) - 1) // 2)] or 40.0
        found = {c[0] for c in cols}
        missing = [c.upper() for c in event_initials if c and c.upper() not in found]
        inserts: List[Tuple[str, float, float]] = []
        for i, width in enumerate(gap_w):
            n_miss = int(round(width / typical)) - 1
            if n_miss < 1 or not missing:
                continue
            for k in range(n_miss):
                if not missing:
                    break
                lab = missing.pop(0)
                frac = (k + 1) / (n_miss + 1)
                inserts.append((lab, cols[i][1] + width * frac, typical * 0.45))
        cols.extend(inserts)
        cols.sort(key=lambda c: c[1])
    return cols


def parse_photo_date(words: List[Dict[str, Any]], fallback_year: int) -> Optional[str]:
    month = None
    year = None
    texts = [str(w.get("text") or "") for w in words]
    blob = " ".join(texts)
    for name, num in _MONTHS.items():
        if re.search(name, blob, re.I) or re.search(r"\b" + name[:3], blob, re.I):
            month = num
            break
    if month is None and re.search(r"ober", blob, re.I):
        month = 10
    ym = re.search(r"(20\d{2})", blob)
    if ym:
        year = int(ym.group(1))
    # circled day in the week strip: a 1-2 digit near the header, typically the largest / rightmost in that row
    day = None
    day_candidates = []
    for w in words:
        t = str(w.get("text") or "").strip()
        if re.fullmatch(r"\d{1,2}", t):
            n = int(t)
            if 1 <= n <= 31:
                cy = _word_cy(w)
                # week strip sits above initials (~ y 90-140 on a ~990px phone shot)
                day_candidates.append((n, _word_cx(w), cy))
    if month and day_candidates:
        # prefer numbers in the week-strip band (above staff initials)
        initials_y = None
        two_ys = [_word_cy(w) for w in words if _TWO_LETTER.match(re.sub(r"[^A-Za-z]", "", str(w.get("text") or "")).upper())]
        if two_ys:
            initials_y = sorted(two_ys)[len(two_ys) // 2]
        band = [d for d in day_candidates if initials_y is None or d[2] < initials_y - 8]
        if band:
            # rightmost in the week strip is usually "today" on a Sat screenshot; also the one nearest 24 etc.
            band.sort(key=lambda d: d[1])
            day = band[-1][0]
    if month and day:
        return f"{year or fallback_year:04d}-{month:02d}-{day:02d}"
    return None


def _assign_column(cx: float, cols: List[Tuple[str, float, float]]) -> Optional[str]:
    """Map an x position to a Square orig column. Use the left of a digit — her numbers overflow right."""
    if not cols:
        return None
    ordered = sorted(cols, key=lambda c: c[1])
    if cx <= ordered[0][1]:
        return ordered[0][0]
    for i in range(len(ordered) - 1):
        mid = (ordered[i][1] + ordered[i + 1][1]) / 2.0
        if cx < mid:
            return ordered[i][0]
    return ordered[-1][0]


def _fmt_hhmm(minutes: int) -> str:
    minutes = max(0, minutes) % (24 * 60)
    h, m = divmod(minutes, 60)
    return f"{h:02d}:{m:02d}"


def _combine_tokens(tokens: List[Tuple[str, float, float]]) -> Tuple[Optional[str], float, str]:
    """tokens: (token, conf, cx). Return (room, conf, raw)."""
    raw = "".join(t[0] for t in tokens)
    digits = [t for t in tokens if t[0] in "0123456"]
    if any(t[0] == "+" for t in tokens) and {d[0] for d in digits} >= {"0", "2"}:
        return "02D", min(1.0, sum(t[1] for t in tokens) / max(1, len(tokens))), raw
    if {d[0] for d in digits} == {"0", "2"} and len(digits) >= 2:
        return "02D", min(0.85, sum(d[1] for d in digits) / len(digits)), raw
    if len(digits) == 1:
        room = normalize_room_token(digits[0][0])
        return room, digits[0][1], raw
    if len(digits) >= 2:
        # later digit may be a correction (e.g. 2-1)
        return None, 0.2, raw
    return None, 0.0, raw


def _cluster_box(cl: List[Dict[str, Any]]) -> Tuple[int, int, int, int]:
    return (
        min(int(x["mark"].x0) for x in cl),
        min(int(x["mark"].y0) for x in cl),
        max(int(x["mark"].x1) for x in cl),
        max(int(x["mark"].y1) for x in cl),
    )


def _overlay_dict(
    kind: str,
    room: Optional[str],
    booking_id: Optional[str],
    customer: Optional[str],
    orig: Optional[str],
    time: Optional[str],
    box: Tuple[int, int, int, int],
    raw: str = "",
) -> Dict[str, Any]:
    x0, y0, x1, y1 = box
    return {
        "id": f"{kind}-{booking_id or orig or 'x'}-{time or ''}-{x0}-{y0}",
        "kind": kind,
        "room": room,
        "raw": raw,
        "booking_id": booking_id,
        "customer": customer,
        "orig": orig,
        "time": time,
        "x0": x0,
        "y0": y0,
        "x1": x1,
        "y1": y1,
        "cx": (x0 + x1) / 2.0,
        "cy": (y0 + y1) / 2.0,
    }


def build_event_targets(
    events: Sequence[Dict[str, Any]],
    columns: List[Tuple[str, float, float]],
    axis: List[Tuple[int, float]],
) -> List[Dict[str, Any]]:
    if not columns or len(axis) < 2:
        return []
    ordered = sorted(columns, key=lambda c: c[1])
    bounds: Dict[str, Tuple[float, float]] = {}
    for i, (lab, cx, half) in enumerate(ordered):
        pad = max(float(half), 22.0)
        left = (ordered[i - 1][1] + cx) / 2.0 if i else cx - pad
        right = (cx + ordered[i + 1][1]) / 2.0 if i + 1 < len(ordered) else cx + pad
        bounds[lab] = (left, right)
    out: List[Dict[str, Any]] = []
    for ev in events:
        if _skip_event(ev):
            continue
        ori = square_orig_initials(str(ev.get("original_therapist") or ""))
        start = local_hhmm_minutes(ev.get("start_at") or "")
        end = local_hhmm_minutes(ev.get("end_at") or "")
        if not ori or start is None or ori not in bounds:
            continue
        if start < axis[0][0] - 10 or start > axis[-1][0] + 70:
            continue
        end_m = end if end is not None else start + 60
        y0 = minutes_to_y(start, axis)
        y1 = minutes_to_y(end_m, axis)
        if y0 is None or y1 is None:
            continue
        x0, x1 = bounds[ori]
        out.append({
            "booking_id": str(ev.get("booking_id") or ""),
            "customer": str(ev.get("customer") or ""),
            "orig": str(ev.get("original_therapist") or ori),
            "ori": ori,
            "time": _fmt_hhmm(start),
            "current_room": str(ev.get("room") or ""),
            "x0": x0,
            "y0": min(y0, y1),
            "x1": x1,
            "y1": max(y0, y1),
        })
    return out


def match_marks_to_events(
    events: Sequence[Dict[str, Any]],
    columns: List[Tuple[str, float, float]],
    marks: List[GreenMark],
    axis: List[Tuple[int, float]],
) -> PhotoParseResult:
    result = PhotoParseResult(photo_date=None, columns=[c[0] for c in columns])
    usable_events = []
    for ev in events:
        if _skip_event(ev):
            continue
        ori = square_orig_initials(str(ev.get("original_therapist") or ""))
        start_m = local_hhmm_minutes(ev.get("start_at") or "")
        end_m = local_hhmm_minutes(ev.get("end_at") or "")
        if not ori or start_m is None:
            result.review.append(ReviewItem(
                kind="unsure",
                message="Appointment missing Square orig masseuse or start time — skipped",
                booking_id=str(ev.get("booking_id") or ""),
                customer=str(ev.get("customer") or ""),
            ))
            continue
        usable_events.append({
            "ev": ev,
            "ori": ori,
            "start": start_m,
            "end": end_m if end_m is not None else start_m + 60,
        })

    # attach each mark to a column + time
    tagged: List[Dict[str, Any]] = []
    for mk in marks:
        bw = mk.x1 - mk.x0 + 1
        bh = mk.y1 - mk.y0 + 1
        # stray vertical stroke (often the tail of a 4/5/6 or the stem of "12")
        if mk.token == "1" and bh > 70 and bw < 18:
            continue
        mins = y_to_minutes(mk.cy, axis)
        probe_x = mk.x0 + min(10, max(2, bw * 0.22))
        col = _assign_column(probe_x, columns)
        if mins is None or not col:
            result.review.append(ReviewItem(
                kind="unsure",
                message=f"Could not place handwritten '{mk.token}' on the Square grid",
                extra=f"y={int(mk.cy)}",
            ))
            continue
        tagged.append({"mark": mk, "col": col, "mins": mins})
    result.mark_count = len(tagged)

    def cluster_id(cl: List[Dict[str, Any]]) -> Tuple:
        return tuple(id(x["mark"]) for x in cl)

    used_marks: set = set()
    clusters: List[List[Dict[str, Any]]] = []

    # Couple combo 0+2 often spills one column right of the orig block
    for z in tagged:
        if z["mark"].token != "0" or id(z["mark"]) in used_marks:
            continue
        group = [z]
        for t in tagged:
            if id(t["mark"]) in used_marks or t is z:
                continue
            if t["mark"].token not in ("+", "2"):
                continue
            if abs(t["mins"] - z["mins"]) > 28:
                continue
            dx = t["mark"].cx - z["mark"].cx
            if dx < -15 or dx > 120:
                continue
            group.append(t)
        if any(x["mark"].token == "2" for x in group):
            for x in group:
                used_marks.add(id(x["mark"]))
            clusters.append(group)

    tagged_rest = [t for t in tagged if id(t["mark"]) not in used_marks]
    tagged_rest.sort(key=lambda t: (t["col"], t["mins"], t["mark"].cx))
    for item in tagged_rest:
        # One handwritten digit = one room. Do not glue 5+1+1 into "511".
        clusters.append([item])

    claimed_events: set = set()
    claimed_mark_ids: set = set()
    applies: List[ApplyItem] = []
    col_index = {c[0]: i for i, c in enumerate(columns)}

    def assign_cluster_to_event(cl: List[Dict[str, Any]], u: Dict[str, Any], room: str, conf: float, raw: str) -> None:
        ev = u["ev"]
        ori = u["ori"]
        start = u["start"]
        is_couple = str(ev.get("type") or "").lower() == "couple"
        prev = str(ev.get("room") or "")
        if is_couple and room in ("0", "2"):
            bx0, by0, bx1, by1 = _cluster_box(cl)
            result.review.append(ReviewItem(
                kind="unsure",
                message=f"Couple looks like Rm {room} (want 0+2 for 02C?) — not changed",
                booking_id=str(ev.get("booking_id") or ""),
                customer=str(ev.get("customer") or ""),
                orig=ori,
                time=_fmt_hhmm(start),
                extra=raw,
                room=room,
                x0=bx0,
                y0=by0,
                x1=bx1,
                y1=by1,
            ))
            claimed_events.add(str(ev.get("booking_id") or ""))
            claimed_mark_ids.add(cluster_id(cl))
            return
        if conf < 0.22 and room != "02D" and prev != room:
            bx0, by0, bx1, by1 = _cluster_box(cl)
            result.review.append(ReviewItem(
                kind="unsure",
                message=f"Low-confidence read '{raw}' as Rm {room} — not changed",
                booking_id=str(ev.get("booking_id") or ""),
                customer=str(ev.get("customer") or ""),
                orig=ori,
                time=_fmt_hhmm(start),
                room=room,
                x0=bx0,
                y0=by0,
                x1=bx1,
                y1=by1,
            ))
            claimed_events.add(str(ev.get("booking_id") or ""))
            claimed_mark_ids.add(cluster_id(cl))
            return
        bx0, by0, bx1, by1 = _cluster_box(cl)
        item = ApplyItem(
            booking_id=str(ev.get("booking_id") or ""),
            room=room,
            customer=str(ev.get("customer") or ""),
            orig=str(ev.get("original_therapist") or ori),
            time=_fmt_hhmm(start),
            previous_room=prev,
            confidence=round(conf, 3),
            x0=bx0,
            y0=by0,
            x1=bx1,
            y1=by1,
        )
        claimed_events.add(str(ev.get("booking_id") or ""))
        claimed_mark_ids.add(cluster_id(cl))
        if prev == room:
            result.unchanged.append(item)
        else:
            applies.append(item)

    # Each cluster claims the orig-column appointment whose start is closest to the writing
    for cl in clusters:
        toks = [(x["mark"].token, x["mark"].confidence, x["mark"].cx) for x in cl]
        if any(t[0] == "?" for t in toks) and not any(t[0] in "0123456" for t in toks):
            continue
        room, conf, raw = _combine_tokens(toks)
        zero = next((x for x in cl if x["mark"].token == "0"), None)
        col = zero["col"] if (room == "02D" and zero) else cl[0]["col"]
        tmid = sum(x["mins"] for x in cl) / len(cl)
        cands = []
        for u in usable_events:
            bid = str(u["ev"].get("booking_id") or "")
            if bid in claimed_events:
                continue
            if u["ori"] != col:
                continue
            if tmid < u["start"] - 12 or tmid >= u["end"] - 2:
                continue
            cands.append((abs(tmid - u["start"]), u))
        if not cands:
            continue
        cands.sort(key=lambda t: t[0])
        _dist, u = cands[0]
        if room is None:
            bx0, by0, bx1, by1 = _cluster_box(cl)
            result.review.append(ReviewItem(
                kind="unsure",
                message=f"Unsure handwritten rooms '{raw}' — not changed (check if she crossed one out)",
                booking_id=str(u["ev"].get("booking_id") or ""),
                customer=str(u["ev"].get("customer") or ""),
                orig=u["ori"],
                time=_fmt_hhmm(u["start"]),
                extra=raw,
                x0=bx0,
                y0=by0,
                x1=bx1,
                y1=by1,
            ))
            claimed_mark_ids.add(cluster_id(cl))
            claimed_events.add(str(u["ev"].get("booking_id") or ""))
            continue
        assign_cluster_to_event(cl, u, room, conf, raw)

    for u in usable_events:
        bid = str(u["ev"].get("booking_id") or "")
        if bid in claimed_events:
            continue
        start = u["start"]
        ev = u["ev"]
        ori = u["ori"]
        if axis and (start < axis[0][0] - 10 or start > axis[-1][0] + 70):
            result.review.append(ReviewItem(
                kind="not_on_photo",
                message="Not on this screenshot crop — left as-is",
                booking_id=bid,
                customer=str(ev.get("customer") or ""),
                orig=ori,
                time=_fmt_hhmm(start),
                room=str(ev.get("room") or ""),
            ))
        else:
            result.review.append(ReviewItem(
                kind="unmarked",
                message="No handwritten room on this orig column at this time — left as-is",
                booking_id=bid,
                customer=str(ev.get("customer") or ""),
                orig=ori,
                time=_fmt_hhmm(start),
                room=str(ev.get("room") or ""),
            ))

    # leftover clusters = empty orig column numbers (availability or couple add)
    for cl in clusters:
        cid = cluster_id(cl)
        if cid in claimed_mark_ids:
            continue
        toks = [(x["mark"].token, x["mark"].confidence, x["mark"].cx) for x in cl]
        room, conf, raw = _combine_tokens(toks)
        col = cl[0]["col"]
        mins = int(round(sum(x["mins"] for x in cl) / len(cl)))
        if room is None and not any(t[0] in "0123456" for t in toks):
            continue
        nearby_couple = None
        ci = col_index.get(col)
        for u in usable_events:
            if not (u["start"] - 10 <= mins <= u["end"] + 5):
                continue
            if str(u["ev"].get("type") or "").lower() != "couple":
                continue
            uj = col_index.get(u["ori"])
            if ci is None or uj is None or abs(ci - uj) > 1:
                continue
            nearby_couple = u
            break
        kind = "couple_add" if nearby_couple else "open_slot"
        msg = (
            f"{col} at {_fmt_hhmm(mins)}: handwritten {room or raw} "
            + (
                "looks like a couple extra / add spot (no booking created)"
                if kind == "couple_add"
                else "— empty orig column; treated as available slot (no booking created)"
            )
        )
        bx0, by0, bx1, by1 = _cluster_box(cl)
        result.review.append(ReviewItem(
            kind=kind,
            message=msg,
            orig=col,
            time=_fmt_hhmm(mins),
            room=room or raw,
            customer=(str(nearby_couple["ev"].get("customer")) if nearby_couple else None),
            x0=bx0,
            y0=by0,
            x1=bx1,
            y1=by1,
        ))

    # physical-room conflicts among her rooms (including already-correct pins)
    placed = applies + result.unchanged
    for i, a in enumerate(placed):
        ua = next((u for u in usable_events if str(u["ev"].get("booking_id")) == a.booking_id), None)
        if not ua:
            continue
        pa = _physical_rooms(a.room)
        for b in placed[i + 1:]:
            ub = next((u for u in usable_events if str(u["ev"].get("booking_id")) == b.booking_id), None)
            if not ub:
                continue
            if ua["end"] <= ub["start"] or ub["end"] <= ua["start"]:
                continue
            pb = _physical_rooms(b.room)
            shared = set(pa) & set(pb)
            if shared:
                result.review.append(ReviewItem(
                    kind="conflict",
                    message=(
                        f"Her rooms overlap on Rm {', '.join(sorted(shared))}: "
                        f"{a.customer} ({a.time} {a.orig} → {a.room}) and "
                        f"{b.customer} ({b.time} {b.orig} → {b.room})"
                    ),
                    booking_id=a.booking_id,
                    customer=a.customer,
                    room=a.room,
                ))

    result.applied = applies
    fill_photo_overlays(result)
    return result


def _overlay_room_ok(room: Optional[str], raw: str = "") -> bool:
    token = str(room or raw or "").strip()
    if not token:
        return False
    if token in ("0", "1", "2", "3", "4", "5", "6", "02D", "02C", "0+2", "2+0"):
        return True
    return normalize_room_token(token) in ("0", "1", "2", "3", "4", "5", "6", "02D")


def fill_photo_overlays(result: PhotoParseResult) -> None:
    overlays: List[Dict[str, Any]] = []
    by_bid = {str(t.get("booking_id") or ""): t for t in (result.targets or [])}

    def add(
        kind: str,
        room: Optional[str],
        booking_id: Optional[str],
        customer: Optional[str],
        orig: Optional[str],
        time: Optional[str],
        x0: Optional[int],
        y0: Optional[int],
        x1: Optional[int],
        y1: Optional[int],
        raw: str = "",
    ) -> None:
        if not _overlay_room_ok(room, raw):
            return
        t = by_bid.get(str(booking_id or ""))
        if t:
            bx0, by0, bx1, by1 = int(t["x0"]), int(t["y0"]), int(t["x1"]), int(t["y1"])
        else:
            bx0 = int(x0 or 0)
            by0 = int(y0 or 0)
            bx1 = int(x1 or 0)
            by1 = int(y1 or 0)
            if bx1 <= bx0 or by1 <= by0:
                if bx1 < bx0 or by1 < by0:
                    return
                bx1 = max(bx1, bx0 + 16)
                by1 = max(by1, by0 + 16)
        overlays.append(_overlay_dict(
            kind, room, booking_id, customer, orig, time, (bx0, by0, bx1, by1), raw=raw,
        ))

    for a in result.applied:
        add("pin", a.room, a.booking_id, a.customer, a.orig, a.time, a.x0, a.y0, a.x1, a.y1)
    for a in result.unchanged:
        add("unchanged", a.room, a.booking_id, a.customer, a.orig, a.time, a.x0, a.y0, a.x1, a.y1)
    for r in result.review:
        if r.kind in ("conflict", "not_on_photo", "unmarked", "date_mismatch", "error"):
            continue
        add(r.kind, r.room, r.booking_id, r.customer, r.orig, r.time, r.x0, r.y0, r.x1, r.y1, raw=r.extra or "")
    result.overlays = overlays


def parse_room_photo(
    image_bytes: bytes,
    events: Sequence[Dict[str, Any]],
    date_str: str,
    extra_initials: Optional[Sequence[str]] = None,
) -> PhotoParseResult:
    try:
        im = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    except Exception:
        r = PhotoParseResult(photo_date=None, columns=[])
        r.review.append(ReviewItem(kind="error", message="Could not read that image. Use a PNG or JPEG screenshot."))
        return r
    w, h = im.size
    tmp_path = None
    try:
        fd, tmp_path = tempfile.mkstemp(suffix=".png")
        os.close(fd)
        im.save(tmp_path, "PNG")
        words = ocr_words(tmp_path)
    finally:
        if tmp_path and os.path.isfile(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass

    event_initials = []
    seen_i = set()
    for ev in events:
        ini = square_orig_initials(str(ev.get("original_therapist") or ""))
        if ini and ini not in seen_i:
            seen_i.add(ini)
            event_initials.append(ini)
    extra = list(extra_initials or [])
    columns = parse_header_columns(words, event_initials, extra)
    axis = parse_time_axis(words, h)
    photo_date = parse_photo_date(words, int(date_str[:4]) if date_str else datetime.now().year)

    if not columns or len(axis) < 2:
        r = PhotoParseResult(photo_date=photo_date, columns=[c[0] for c in columns])
        r.image_width = w
        r.image_height = h
        r.review.append(ReviewItem(
            kind="error",
            message="Could not read Square orig columns or hour labels from the photo. Use a full Square day screenshot (not zoomed into one appointment).",
        ))
        return r

    y_min = axis[0][1] - 20
    y_max = axis[-1][1] + (axis[-1][1] - axis[-2][1]) * 0.95
    marks = extract_green_marks(im, y_min, y_max)
    result = match_marks_to_events(events, columns, marks, axis)
    result.photo_date = photo_date
    result.image_width = w
    result.image_height = h
    result.targets = build_event_targets(events, columns, axis)
    fill_photo_overlays(result)
    if photo_date and date_str and photo_date != date_str:
        result.review.insert(0, ReviewItem(
            kind="date_mismatch",
            message=f"Photo looks like {photo_date} but the calendar is on {date_str}. Rooms were matched to the loaded day.",
        ))
    result.note = f"{len(columns)} orig columns ({', '.join(c[0] for c in columns)})"
    return result
