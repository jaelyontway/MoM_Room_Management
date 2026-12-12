"""Import Google Takeout / Business Profile reviews and match them to checkout customers."""
from __future__ import annotations

import csv
import io
import json
import os
import re
import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from html import unescape
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

STAR_WORDS = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "1": 1,
    "2": 2,
    "3": 3,
    "4": 4,
    "5": 5,
}

SKIP_REVIEWER_NAMES = {
    "a google user",
    "google user",
    "anonymous",
    "a google reviewer",
}

_NAME_TOKEN_RE = re.compile(r"[^\w]+", re.UNICODE)


def _project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def reviews_dir() -> Path:
    d = _project_root() / "data" / "google_reviews"
    d.mkdir(parents=True, exist_ok=True)
    return d


def store_path() -> Path:
    return reviews_dir() / "reviews.json"


def unmatched_path() -> Path:
    return reviews_dir() / "unmatched.json"


def load_unmatched() -> Dict[str, List[str]]:
    """customer_id -> review ids that are a different person."""
    path = unmatched_path()
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    raw = data.get("by_customer") if isinstance(data, dict) else None
    if not isinstance(raw, dict):
        return {}
    out: Dict[str, List[str]] = {}
    for cid, ids in raw.items():
        key = str(cid or "").strip()
        if not key or not isinstance(ids, list):
            continue
        cleaned: List[str] = []
        for rid in ids:
            s = str(rid or "").strip()
            if s and s not in cleaned:
                cleaned.append(s)
        if cleaned:
            out[key] = cleaned
    return out


def save_unmatch(customer_id: str, review_id: str) -> Dict[str, List[str]]:
    cid = str(customer_id or "").strip()
    rid = str(review_id or "").strip()
    if not cid or not rid:
        raise ValueError("customer and review are required")
    cur = load_unmatched()
    ids = list(cur.get(cid) or [])
    if rid not in ids:
        ids.append(rid)
    cur[cid] = ids
    unmatched_path().write_text(
        json.dumps({"by_customer": cur}, indent=2),
        encoding="utf-8",
    )
    return cur


def _norm_header(h: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", (h or "").strip().lower())


def parse_stars(raw: Any) -> Optional[int]:
    if raw is None:
        return None
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        n = int(round(float(raw)))
        return n if 1 <= n <= 5 else None
    s = str(raw).strip().lower()
    if not s:
        return None
    if s in STAR_WORDS:
        return STAR_WORDS[s]
    m = re.search(r"\b([1-5])(\.0+)?\b", s)
    if m:
        return int(m.group(1))
    for word, n in STAR_WORDS.items():
        if word in s and word.isalpha():
            return n
    return None


def _pick(d: Dict[str, Any], *keys: str) -> Any:
    def _ok(v: Any) -> bool:
        return v not in (None, "") and not isinstance(v, (dict, list))

    for k in keys:
        if k in d and _ok(d[k]):
            return d[k]
    lower = {_norm_header(str(k)): v for k, v in d.items()}
    for k in keys:
        nk = _norm_header(k)
        if nk in lower and _ok(lower[nk]):
            return lower[nk]
    return None


def name_key(full_name: str) -> str:
    """paul|t for 'Paul Thompson' or 'Paul T.' — used to match Square ↔ Google."""
    parts = _name_parts(full_name)
    if not parts:
        return ""
    first = parts[0]
    if len(parts) == 1:
        return first
    last = parts[-1]
    last_init = last[0] if last else ""
    return f"{first}|{last_init}" if last_init else first


def _name_parts(full_name: str) -> List[str]:
    s = unescape(str(full_name or "")).strip().lower()
    s = s.replace(".", " ")
    s = _NAME_TOKEN_RE.sub(" ", s)
    parts = [p for p in s.split() if p and p not in ("jr", "sr", "ii", "iii", "iv")]
    return parts


def _is_skip_name(name: str) -> bool:
    n = " ".join(_name_parts(name))
    return not n or n in SKIP_REVIEWER_NAMES


def _iso_date(raw: Any) -> str:
    if raw is None:
        return ""
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        n = float(raw)
        if n > 1e12:
            n /= 1000.0
        try:
            return datetime.fromtimestamp(n, tz=timezone.utc).date().isoformat()
        except Exception:
            return ""
    s = str(raw).strip()
    if not s:
        return ""
    s = s.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(s).date().isoformat()
    except Exception:
        pass
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y", "%b %d, %Y", "%B %d, %Y"):
        try:
            return datetime.strptime(s[:40], fmt).date().isoformat()
        except Exception:
            continue
    return s[:10] if re.match(r"\d{4}-\d{2}-\d{2}", s) else ""


def _record(
    name: str,
    stars: Optional[int],
    comment: str,
    reply: str,
    date: str,
) -> Optional[Dict[str, Any]]:
    name = unescape(str(name or "")).strip()
    if _is_skip_name(name) or not stars:
        return None
    key = name_key(name)
    if not key:
        return None
    return {
        "name": name,
        "key": key,
        "stars": int(stars),
        "comment": unescape(str(comment or "")).strip(),
        "reply": unescape(str(reply or "")).strip(),
        "date": date or "",
    }


def _from_mapping(d: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    if not isinstance(d, dict):
        return None
    reviewer = d.get("reviewer") if isinstance(d.get("reviewer"), dict) else {}
    name = (
        _pick(d, "reviewer_name", "reviewerName", "displayName", "name", "author", "author_name")
        or _pick(reviewer, "displayName", "name")
        or ""
    )
    stars = parse_stars(
        _pick(
            d,
            "starRating",
            "star_rating",
            "rating",
            "stars",
            "star rating",
            "review_rating",
        )
    )
    comment = (
        _pick(
            d,
            "comment",
            "review",
            "text",
            "review_text",
            "reviewText",
            "content",
            "review comment",
        )
        or ""
    )
    reply_obj = d.get("reviewReply") if isinstance(d.get("reviewReply"), dict) else {}
    reply = (
        _pick(
            d,
            "reply",
            "owner_response",
            "ownerResponse",
            "review_reply",
            "response",
            "replyComment",
            "review reply",
            "review reply comment",
            "owner reply",
        )
        or _pick(reply_obj, "comment", "text")
        or ""
    )
    date = _iso_date(
        _pick(
            d,
            "createTime",
            "create_time",
            "updateTime",
            "review_datetime",
            "review datetime",
            "review date",
            "date",
            "time",
            "last updated",
        )
        or _pick(reply_obj, "updateTime")
    )
    return _record(str(name), stars, str(comment), str(reply), date)


def _walk_json(obj: Any, out: List[Dict[str, Any]], depth: int = 0) -> None:
    if depth > 12:
        return
    if isinstance(obj, dict):
        rec = _from_mapping(obj)
        looks_like_review = any(
            k in obj
            for k in (
                "starRating",
                "star_rating",
                "reviewReply",
                "reviewer",
                "comment",
            )
        ) and ("reviewer" in obj or "starRating" in obj or "star_rating" in obj)
        if rec and looks_like_review:
            out.append(rec)
            return
        for v in obj.values():
            _walk_json(v, out, depth + 1)
    elif isinstance(obj, list):
        for item in obj:
            _walk_json(item, out, depth + 1)


def parse_json_bytes(raw: bytes) -> List[Dict[str, Any]]:
    text = raw.decode("utf-8-sig", errors="replace")
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return []
    out: List[Dict[str, Any]] = []
    _walk_json(data, out)
    return out


def parse_csv_bytes(raw: bytes) -> List[Dict[str, Any]]:
    text = raw.decode("utf-8-sig", errors="replace")
    sample = text[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",\t;")
    except csv.Error:
        dialect = csv.excel
    reader = csv.DictReader(io.StringIO(text), dialect=dialect)
    out: List[Dict[str, Any]] = []
    for row in reader:
        if not row:
            continue
        rec = _from_mapping({str(k): v for k, v in row.items() if k})
        if rec:
            out.append(rec)
    return out


_HTML_BLOCK_RE = re.compile(
    r"(?:<div[^>]*class=\"[^\"]*review[^\"]*\"[^>]*>.*?</div>)",
    re.I | re.S,
)
_HTML_NAME_RE = re.compile(
    r"(?:reviewer|author|displayName)[^<]{0,80}>([^<]{2,80})",
    re.I,
)
_HTML_STAR_RE = re.compile(r"([1-5])\s*(?:star|stars|/5)|aria-label=\"([1-5])\s*star", re.I)
_HTML_REPLY_RE = re.compile(
    r"(?:owner\s*response|review\s*reply|response)[^<]{0,40}>([^<]{3,2000})",
    re.I,
)


def parse_html_bytes(raw: bytes) -> List[Dict[str, Any]]:
    text = unescape(raw.decode("utf-8-sig", errors="replace"))
    out: List[Dict[str, Any]] = []
    chunks = _HTML_BLOCK_RE.findall(text)
    if not chunks:
        # Takeout Maps Reviews.html is often one long page; split on rating headings
        chunks = re.split(r"(?=<h[1-4][^>]*>)", text)
    for chunk in chunks:
        nm = _HTML_NAME_RE.search(chunk)
        st = _HTML_STAR_RE.search(chunk)
        if not nm or not st:
            continue
        stars = parse_stars(st.group(1) or st.group(2))
        reply_m = _HTML_REPLY_RE.search(chunk)
        # First reasonably long paragraph as comment
        paras = re.findall(r"<p[^>]*>(.*?)</p>", chunk, re.I | re.S)
        comment = ""
        for p in paras:
            t = re.sub(r"<[^>]+>", " ", p)
            t = re.sub(r"\s+", " ", t).strip()
            if len(t) >= 8:
                comment = t
                break
        rec = _record(
            nm.group(1).strip(),
            stars,
            comment,
            re.sub(r"<[^>]+>", " ", reply_m.group(1)).strip() if reply_m else "",
            "",
        )
        if rec:
            out.append(rec)
    return out


_SSML = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
_EXCEL_EPOCH = datetime(1899, 12, 30)
_COL_REF_RE = re.compile(r"([A-Z]+)", re.I)


def _xml_local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _col_index(cell_ref: str) -> int:
    m = _COL_REF_RE.match(cell_ref or "")
    if not m:
        return -1
    n = 0
    for ch in m.group(1).upper():
        n = n * 26 + (ord(ch) - 64)
    return n - 1


def _excel_serial_iso(raw: Any) -> str:
    try:
        n = float(raw)
    except (TypeError, ValueError):
        return ""
    if n < 20000 or n > 80000:
        return ""
    try:
        return (_EXCEL_EPOCH + timedelta(days=n)).date().isoformat()
    except Exception:
        return ""


def _xlsx_shared_strings(zf: zipfile.ZipFile) -> List[str]:
    if "xl/sharedStrings.xml" not in zf.namelist():
        return []
    root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
    out: List[str] = []
    for si in root:
        if _xml_local(si.tag) != "si":
            continue
        parts = [t.text or "" for t in si.iter() if _xml_local(t.tag) == "t"]
        out.append("".join(parts))
    return out


def _xlsx_sheet_targets(zf: zipfile.ZipFile) -> List[Tuple[str, str]]:
    """Return [(sheet_name, zip_path), ...] preferring 'All Reviews'."""
    if "xl/workbook.xml" not in zf.namelist():
        return []
    rels: Dict[str, str] = {}
    rels_name = "xl/_rels/workbook.xml.rels"
    if rels_name in zf.namelist():
        rel_root = ET.fromstring(zf.read(rels_name))
        for rel in rel_root:
            rid = rel.attrib.get("Id") or rel.attrib.get("id") or ""
            tgt = (rel.attrib.get("Target") or "").replace("\\", "/")
            if rid and tgt:
                if not tgt.startswith("xl/"):
                    tgt = "xl/" + tgt.lstrip("/")
                rels[rid] = tgt
    wb = ET.fromstring(zf.read("xl/workbook.xml"))
    sheets: List[Tuple[str, str]] = []
    for sh in wb.iter():
        if _xml_local(sh.tag) != "sheet":
            continue
        name = sh.attrib.get("name") or ""
        rid = (
            sh.attrib.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
            or sh.attrib.get("r:id")
            or ""
        )
        path = rels.get(rid, "")
        if path:
            sheets.append((name, path))
    sheets.sort(key=lambda x: (0 if "review" in x[0].lower() else 1, x[0].lower()))
    return sheets


def _xlsx_cell_text(cell: Any, sst: List[str]) -> str:
    ctype = (cell.attrib.get("t") or "").lower()
    if ctype == "s":
        v = None
        for child in cell:
            if _xml_local(child.tag) == "v":
                v = child.text
                break
        if v is None or not str(v).strip():
            return ""
        try:
            return sst[int(v)]
        except (ValueError, IndexError):
            return str(v)
    if ctype == "inlinestr":
        parts = [t.text or "" for t in cell.iter() if _xml_local(t.tag) == "t"]
        return "".join(parts)
    v = None
    for child in cell:
        if _xml_local(child.tag) == "v":
            v = child.text
            break
    return "" if v is None else str(v)


def parse_xlsx_bytes(raw: bytes) -> List[Dict[str, Any]]:
    """Parse Google reviews workbook (Reviewer Name / Stars / Review / Owner Response)."""
    try:
        zf = zipfile.ZipFile(io.BytesIO(raw))
    except zipfile.BadZipFile:
        return []
    if "xl/workbook.xml" not in zf.namelist():
        return []
    sst = _xlsx_shared_strings(zf)
    out: List[Dict[str, Any]] = []
    for _name, path in _xlsx_sheet_targets(zf):
        if path not in zf.namelist():
            continue
        root = ET.fromstring(zf.read(path))
        headers: List[str] = []
        for row in root.iter():
            if _xml_local(row.tag) != "row":
                continue
            cells: Dict[int, str] = {}
            for cell in row:
                if _xml_local(cell.tag) != "c":
                    continue
                idx = _col_index(cell.attrib.get("r") or "")
                if idx < 0:
                    continue
                cells[idx] = _xlsx_cell_text(cell, sst)
            if not cells:
                continue
            width = max(cells) + 1
            vals = [cells.get(i, "").strip() for i in range(width)]
            if not any(vals):
                continue
            if not headers:
                headers = vals
                continue
            rowd: Dict[str, Any] = {}
            for i, h in enumerate(headers):
                if not h:
                    continue
                rowd[h] = vals[i] if i < len(vals) else ""
            # Excel serial dates in date-named columns
            for hk, hv in list(rowd.items()):
                if "date" in hk.lower() or "updated" in hk.lower():
                    iso = _excel_serial_iso(hv)
                    if iso:
                        rowd[hk] = iso
            rec = _from_mapping(rowd)
            if rec:
                out.append(rec)
        if out:
            break
    return out


def parse_any_bytes(name: str, raw: bytes) -> List[Dict[str, Any]]:
    low = (name or "").lower()
    if low.endswith(".xlsx") or low.endswith(".xlsm"):
        return parse_xlsx_bytes(raw)
    if low.endswith(".json"):
        return parse_json_bytes(raw)
    if low.endswith(".csv") or low.endswith(".tsv"):
        return parse_csv_bytes(raw)
    if low.endswith(".html") or low.endswith(".htm"):
        return parse_html_bytes(raw)
    if raw[:2] == b"PK":
        xlsx = parse_xlsx_bytes(raw)
        if xlsx:
            return xlsx
    # sniff
    head = raw.lstrip()[:1]
    if head == b"{" or head == b"[":
        return parse_json_bytes(raw)
    if b"," in raw[:200] and b"\n" in raw[:800]:
        got = parse_csv_bytes(raw)
        if got:
            return got
    return parse_json_bytes(raw) or parse_csv_bytes(raw) or parse_html_bytes(raw)


def parse_zip_bytes(raw: bytes) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        for info in zf.infolist():
            if info.is_dir() or info.file_size > 40 * 1024 * 1024:
                continue
            fn = info.filename.replace("\\", "/")
            base = os.path.basename(fn).lower()
            if base.startswith(".") or "__macosx" in fn.lower():
                continue
            fn_l = fn.lower()
            interesting = (
                "review" in fn_l
                or base.endswith((".xlsx", ".xlsm"))
                or (
                    "maps" in fn_l
                    and base.endswith((".json", ".html", ".htm", ".csv", ".tsv"))
                )
            )
            if not interesting:
                continue
            try:
                data = zf.read(info)
            except Exception:
                continue
            out.extend(parse_any_bytes(base, data))
    return out


def parse_upload(filename: str, raw: bytes) -> List[Dict[str, Any]]:
    low = (filename or "").lower()
    if low.endswith(".xlsx") or low.endswith(".xlsm"):
        return parse_xlsx_bytes(raw)
    if low.endswith(".zip"):
        as_xlsx = parse_xlsx_bytes(raw)
        if as_xlsx:
            return as_xlsx
        return parse_zip_bytes(raw)
    return parse_any_bytes(filename, raw)


def _newer(a: Dict[str, Any], b: Dict[str, Any]) -> bool:
    da, db = a.get("date") or "", b.get("date") or ""
    if da and db:
        return da >= db
    if da and not db:
        return True
    return False


def merge_records(records: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    by_key: Dict[str, Dict[str, Any]] = {}
    for rec in records:
        if not rec:
            continue
        k = rec.get("key") or ""
        if not k:
            continue
        prev = by_key.get(k)
        if prev is None or _newer(rec, prev):
            by_key[k] = rec
    rows = list(by_key.values())
    rows.sort(key=lambda r: (r.get("date") or "", r.get("name") or ""), reverse=True)
    return rows


def save_store(records: List[Dict[str, Any]], source_name: str = "") -> Dict[str, Any]:
    payload = {
        "imported_at": datetime.now(timezone.utc).isoformat(),
        "source": source_name,
        "count": len(records),
        "reviews": records,
    }
    path = store_path()
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return payload


def load_store() -> Dict[str, Any]:
    path = store_path()
    if not path.is_file():
        return {"imported_at": "", "source": "", "count": 0, "reviews": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {"imported_at": "", "source": "", "count": 0, "reviews": []}
    revs = data.get("reviews") if isinstance(data, dict) else []
    if not isinstance(revs, list):
        revs = []
    return {
        "imported_at": str(data.get("imported_at") or "") if isinstance(data, dict) else "",
        "source": str(data.get("source") or "") if isinstance(data, dict) else "",
        "count": len(revs),
        "reviews": revs,
    }


def public_index(store: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    data = store if store is not None else load_store()
    by_key: Dict[str, Dict[str, Any]] = {}
    for rec in data.get("reviews") or []:
        k = rec.get("key") or ""
        if not k:
            continue
        by_key[k] = {
            "name": rec.get("name") or "",
            "stars": int(rec.get("stars") or 0),
            "comment": rec.get("comment") or "",
            "reply": rec.get("reply") or "",
            "date": rec.get("date") or "",
        }
    return {
        "count": int(data.get("count") or len(by_key)),
        "imported_at": data.get("imported_at") or "",
        "source": data.get("source") or "",
        "by_key": by_key,
        "unmatched": load_unmatched(),
    }


_COUPLE_SPLIT_RE = re.compile(r"\s*(?:&|/|\band\b|,)\s*", re.I)


def customer_name_candidates(full_name: str) -> List[str]:
    s = unescape(str(full_name or "")).strip()
    if not s:
        return []
    out = [s]
    for part in _COUPLE_SPLIT_RE.split(s):
        part = part.strip()
        if part and part not in out:
            out.append(part)
    return out


def _last_names_compatible(customer_name: str, review_name: str) -> bool:
    """Same first+last-initial key can collide (Russell Harris vs Russell Houser)."""
    c = _name_parts(customer_name)
    r = _name_parts(review_name)
    if len(c) < 2 or len(r) < 2:
        return True
    cl, rl = c[-1], r[-1]
    if not cl or not rl or cl[0] != rl[0]:
        return False
    if len(cl) == 1 or len(rl) == 1:
        return True
    return cl == rl or cl.startswith(rl) or rl.startswith(cl)


def lookup_for_customer(customer_name: str, index: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
    idx = index if index is not None else public_index()
    by_key = idx.get("by_key") or {}
    for cand in customer_name_candidates(customer_name):
        key = name_key(cand)
        if key and key in by_key:
            hit = by_key[key]
            if _last_names_compatible(cand, hit.get("name") or ""):
                return hit
        parts = _name_parts(cand)
        if len(parts) == 1:
            hit = by_key.get(parts[0])
            if hit:
                return hit
    return None


KNOWN_REVIEW_FILES = (
    Path.home() / "OneDrive" / "Spa" / "Massage_on_Main_Google_Reviews.xlsx",
)


def try_import_from_folder(folder: Path) -> Optional[Dict[str, Any]]:
    if not folder.is_dir():
        return None
    candidates: List[Path] = []
    for p in folder.iterdir():
        if not p.is_file():
            continue
        n = p.name.lower()
        if n.endswith((".zip", ".json", ".csv", ".html", ".htm", ".xlsx", ".xlsm")) and (
            "takeout" in n or "review" in n or "maps" in n
        ):
            candidates.append(p)
    if not candidates:
        return None
    candidates.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    chosen = candidates[0]
    recs = parse_upload(chosen.name, chosen.read_bytes())
    merged = merge_records(recs)
    if not merged:
        return None
    return save_store(merged, str(chosen))


def try_import_path(path: Path) -> Optional[Dict[str, Any]]:
    if not path.is_file():
        return None
    recs = parse_upload(path.name, path.read_bytes())
    merged = merge_records(recs)
    if not merged:
        return None
    return save_store(merged, str(path))


def try_import_from_downloads() -> Optional[Dict[str, Any]]:
    for path in KNOWN_REVIEW_FILES:
        got = try_import_path(path)
        if got:
            return got
    home = Path.home()
    for folder in (
        home / "Downloads",
        home / "Desktop",
        home / "OneDrive" / "Spa",
        reviews_dir(),
    ):
        got = try_import_from_folder(folder)
        if got:
            return got
    return None
