#!/usr/bin/env python3
"""tw_lit_tools.py - Taiwan (本土) literature helpers for the taiwan-literature skill.

Part of a new skill added to an Antigravity adaptation of Academic Research
Skills (ARS) v3.24.5 by Cheng-I Wu (CC BY-NC 4.0). Python 3.9+ standard library
only. No sign-in, no scraping: the network subcommands call only the public,
key-free DOI and Handle resolver endpoints (doi.org/doiRA, hdl.handle.net/api).

Subcommands (run `tw_lit_tools.py <cmd> --help` for details):
  search-urls   print public search URLs / entry pages for each verified source
  terms         Taiwan <-> Mainland education-term pairs for query building
  doi-ra        DOI registration agency lookup + ARS verification route
  handle        Handle existence probe (NDLTD 11296/<id>, or any DOI)
  check-list    match journal titles against a TSSCI/THCI list (csv/tsv/txt/xlsx)
  ris-to-corpus convert an RIS export into ARS literature_corpus[] entries
  dedup         find duplicates across corpus JSON files (DOI / normalized title)

Exit codes: 0 ok, 1 findings need attention / partial failure, 2 usage error,
3 network unavailable (the result is "unreachable", never a verdict).
"""
from __future__ import annotations

import argparse
import csv
import datetime as _dt
import hashlib
import io
import json
import os
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

VERSION = "1.0.0"
ADAPTER_NAME = "taiwan-literature-ris"
REGISTRY_DATE = "2026-12-11"
UA = "academic-research-skills-taiwan-literature/" + VERSION

# --------------------------------------------------------------------------
# Verified DOI prefixes (doi.org/doiRA, checked 2026-12-11). Used only as an
# offline fallback; a live lookup always wins.
# --------------------------------------------------------------------------
KNOWN_PREFIX_RA = {
    "10.6209": "Airiti",    # e.g. 教育科學研究期刊 (JORIES, NTNU)
    "10.6173": "Airiti",
    "10.6151": "Airiti",
    "10.3966": "ISTIC",     # Taiwanese journals hosted on ERICDATA, e.g. 數位學習科技期刊 pre-2022
    "10.53106": "Crossref", # Angle Publishing (Crossref member 30725), e.g. 數位學習科技期刊 2022-
}

RA_ROUTE = {
    "crossref": ("ARS crossref/openalex resolvers apply (scripts/crossref_client.py). "
                 "Compare the Chinese title exactly; authors are display-only "
                 "(Taiwanese Crossref records can carry shifted author names)."),
    "istic": ("In scope of ARS scripts/chinese_literature_client.py (ISTIC branch). "
              "If content negotiation leaves the allowlisted HTTPS boundary the client "
              "raises Unavailable -> treat as unreachable, then human check (P2)."),
    "cnki": "In scope of ARS chinese_literature_client.py (CNKI branch: existence only, never matched).",
    "airiti": ("Outside ARS chinese_literature_client scope (DOI_RA_OUT_OF_SCOPE, P3). "
               "Run `handle <doi>` for existence; verify title/venue/year against the "
               "Airiti Library record page or the publisher page; mark the checklist row "
               "for a human. The Airiti conneg endpoint in the handle record is plain http."),
    "datacite": "Use DataCite record (datasets/repositories); not a journal-article route.",
    "jalc": "Japanese RA; resolve via doi.org landing page and human check.",
    "kisti": "Korean RA; resolve via doi.org landing page and human check.",
    "medra": "European RA; resolve via doi.org landing page and human check.",
}

# --------------------------------------------------------------------------
# Search URL patterns. Only patterns observed on the live site (or in the
# site's own links) on 2026-12-11 carry status "verified"; see
# references/source_registry.md for evidence and caveats.
# --------------------------------------------------------------------------

def _q(s: str) -> str:
    return urllib.parse.quote(s, safe="")


SOURCES = [
    # key, name, status, access, builder(query) -> url or None, note
    ("airiti", "華藝線上圖書館 Airiti Library", "entry-page-only",
     "free metadata+abstract; full text = institution IP/proxy or paid personal account",
     lambda q: "https://www.airitilibrary.com/Article/Advance",
     "No public search-result URL verified. Open the advanced search page, paste the query; "
     "fields [TI] [AU] [DOI] etc. Export: 書目匯出/引用 -> RIS / BibTeX / EndNote / RefWorks."),
    ("ericdata", "ERICDATA 高等教育知識庫 (Angle/ISTIC & Crossref DOIs)", "record-pages-verified",
     "free metadata+abstract; full text paid/institutional",
     lambda q: None,
     "Record URL pattern https://ericdata.com/tw/detail.aspx?no=<id>; DOIs 10.3966/... and "
     "10.53106/... resolve here. No search URL verified."),
    ("tpi", "國家圖書館 臺灣期刊論文索引系統 TPI", "entry-page-only",
     "free search; personal features need free NCL member account; some full text",
     lambda q: "https://tpl.ncl.edu.tw/NclService/",
     "Session-based UI; deep URLs are not stable. Export (per NCL guide): TXT/CSV/EndNote/RefWorks."),
    ("ndltd", "臺灣博碩士論文知識加值系統 NDLTD", "record-pages-verified",
     "free search+metadata; full text varies by school; member features need free account",
     lambda q: "https://ndltd.ncl.edu.tw/",
     "Stable record: https://ndltd.ncl.edu.tw/handle/<id> == https://hdl.handle.net/11296/<id>. "
     "Search URLs carry a session id: do not store them."),
    ("tcihss", "臺灣人文及社會科學引文索引資料庫 TCI-HSS", "entry-page-only",
     "free search; member features need free account",
     lambda q: "https://tci.ncl.edu.tw/",
     "Citation counts / cited-by for Taiwanese HSS journals and theses; fields ti au so kw ab."),
    ("teric", "國家教育研究院 臺灣教育研究資訊網 TERIC", "verified",
     "free; NAER journal / book / report full text",
     lambda q: ("https://teric.naer.edu.tw/wSite/indexlp?ctNode=600&mp=teric_b"
                "&js_function=simple&queryWord=" + _q(q)),
     "Base path + queryWord observed in the site's own links; if the result page is empty, "
     "use the advanced page https://teric.naer.edu.tw/wSite/indexqp?ctNode=454&resCtNode=454"
     "&mp=teric_b&Interface=advanced"),
    ("naer_rh", "國家教育研究院 研究成果典藏庫 Research@NAER", "entry-page-only",
     "free",
     lambda q: "https://rh.naer.edu.tw/advSearch",
     "Results use /advSearch/results?payload=<url-encoded JSON>; build it in the browser."),
    ("naer_terms", "國家教育研究院 樂詞網 (雙語詞彙/學術名詞)", "entry-page-only",
     "free",
     lambda q: "https://terms.naer.edu.tw/",
     "Use for official zh-TW <-> English academic term equivalents."),
    ("pedia", "教育部 教育百科", "verified",
     "free",
     lambda q: "https://pedia.cloud.edu.tw/Entry/Detail/?title=" + _q(q) + "&search=" + _q(q),
     "Encyclopedia entry lookup (exact title). Background only; not citable evidence for claims."),
    ("grb", "政府研究資訊系統 GRB", "pattern-from-search-index",
     "free, no login (per FJU library page)",
     lambda q: "https://www.grb.gov.tw/search;keyword=" + _q(q) + ";type=GRB05;scope=1",
     "Single-page app; pattern seen in search-engine index, not rendered by a fetcher. "
     "Open in the browser subagent. Government-funded projects incl. NSTC projects."),
    ("gpi", "政府出版品資訊網 GPI", "verified",
     "free metadata; buy/print copies",
     lambda q: "https://gpi.culture.tw/Search?q=" + _q(q),
     "Detail https://gpi.culture.tw/books/<GPN>. Government reports, yearbooks, white papers."),
    ("hyread", "HyRead 臺灣全文資料庫 (凌網)", "could-not-confirm",
     "institution IP only",
     lambda q: None,
     "Entry URL depends on your library's subscription link; export TXT/EndNote per a library guide."),
    ("openalex", "OpenAlex API (partial Taiwanese coverage)", "verified",
     "free API",
     lambda q: "https://api.openalex.org/works?search=" + _q(q) + "&filter=language:zh",
     "Titles of Airiti records are often 'Chinese English' concatenated; match on DOI first."),
]


def cmd_search_urls(args: argparse.Namespace) -> int:
    q = args.query.strip()
    if not q:
        print("error: empty query", file=sys.stderr)
        return 2
    rows = []
    for key, name, status, access, build, note in SOURCES:
        if args.only and key not in args.only:
            continue
        url = build(q)
        rows.append({"source": key, "name": name, "status": status, "access": access,
                     "url": url, "note": note})
    if args.json:
        print(json.dumps({"query": q, "registry_date": REGISTRY_DATE, "sources": rows},
                         ensure_ascii=False, indent=2))
        return 0
    print(f"# Query: {q}   (registry verified {REGISTRY_DATE})")
    print("# Paste the query into sources marked entry-page-only; never sign in for the user.\n")
    for r in rows:
        print(f"[{r['source']}] {r['name']}  <{r['status']}>")
        print(f"  access: {r['access']}")
        print(f"  url:    {r['url'] or '(no URL - see note)'}")
        print(f"  note:   {r['note']}\n")
    return 0


# --------------------------------------------------------------------------
# Terms (Taiwan usage vs Mainland usage). A starter list for query expansion;
# confirm field-specific equivalents in NAER 樂詞網.
# --------------------------------------------------------------------------
TERM_PAIRS = [
    # (Taiwan 繁體, Mainland 简体 usage(s), English)
    ("數位學習", "数字化学习;网络学习;在线学习", "digital learning / e-learning"),
    ("線上學習", "在线学习;网络学习", "online learning"),
    ("網路", "网络", "network / internet"),
    ("資訊科技", "信息技术", "information technology"),
    ("資訊教育", "信息技术教育;信息化教育", "IT / computing education"),
    ("程式設計", "编程;程序设计", "programming"),
    ("運算思維", "计算思维", "computational thinking"),
    ("人工智慧", "人工智能", "artificial intelligence"),
    ("生成式人工智慧", "生成式人工智能", "generative AI"),
    ("擴增實境", "增强现实", "augmented reality"),
    ("虛擬實境", "虚拟现实", "virtual reality"),
    ("軟體", "软件", "software"),
    ("資料", "数据", "data"),
    ("學習成效", "学习效果;学习成效", "learning outcomes / effectiveness"),
    ("回饋", "反馈", "feedback"),
    ("回饋素養", "反馈素养", "feedback literacy"),
    ("鷹架", "支架;脚手架", "scaffolding"),
    ("後設認知", "元认知", "metacognition"),
    ("自我調整學習", "自我调节学习", "self-regulated learning"),
    ("知識翻新;知識建構", "知识建构", "knowledge building"),
    ("合作學習", "合作学习;协作学习", "cooperative / collaborative learning"),
    ("問題導向學習", "问题式学习;基于问题的学习", "problem-based learning"),
    ("專題導向學習", "项目式学习;基于项目的学习", "project-based learning"),
    ("探究式學習", "探究式学习", "inquiry-based learning"),
    ("核心素養", "核心素养", "core competencies"),
    ("課綱", "课程标准;课程纲要", "curriculum guidelines"),
    ("評量", "评价;测评;评估", "assessment"),
    ("師資培育", "教师教育;师资培养", "teacher education"),
    ("品質", "质量", "quality"),
    ("大專校院", "高校;高等院校", "higher-education institutions"),
    ("國民小學", "小学", "elementary school"),
    ("國民中學", "初中", "junior high school"),
    ("高級中等學校", "高中", "senior high school"),
]


def cmd_terms(args: argparse.Namespace) -> int:
    needle = (args.term or "").strip()
    hits = []
    for tw, cn, en in TERM_PAIRS:
        blob = " ".join([tw, cn, en]).lower()
        if not needle or needle.lower() in blob:
            hits.append({"taiwan": tw.split(";"), "mainland": cn.split(";"), "english": en})
    if args.json:
        print(json.dumps(hits, ensure_ascii=False, indent=2))
    else:
        if not hits:
            print("no match; check NAER 樂詞網 https://terms.naer.edu.tw/")
        for h in hits:
            print(f"{' / '.join(h['taiwan'])}\t{' / '.join(h['mainland'])}\t{h['english']}")
    return 0 if hits else 1


# --------------------------------------------------------------------------
# Network helpers (DOI Foundation / Handle System public JSON APIs only)
# --------------------------------------------------------------------------
class Unreachable(Exception):
    pass


def _get_json(url: str, timeout: float = 20.0):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read(2 * 1024 * 1024 + 1)
            if len(body) > 2 * 1024 * 1024:
                raise Unreachable("response too large")
            return resp.status, json.loads(body.decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            try:
                return 404, json.loads(e.read(65536).decode("utf-8"))
            except Exception:
                return 404, None
        raise Unreachable(f"HTTP {e.code}") from None
    except (urllib.error.URLError, OSError, ValueError) as e:
        raise Unreachable(type(e).__name__) from None


DOI_RE = re.compile(r"^10\.[0-9]{4,9}/\S+$")


def clean_doi(raw: str) -> str | None:
    s = (raw or "").strip()
    s = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", s, flags=re.I)
    s = urllib.parse.unquote(s).strip().rstrip(".,;")
    return s if DOI_RE.match(s) else None


def doi_prefix(doi: str) -> str:
    return doi.split("/", 1)[0]


def cmd_doi_ra(args: argparse.Namespace) -> int:
    dois, bad = [], []
    for raw in args.doi:
        d = clean_doi(raw)
        (dois if d else bad).append(d or raw)
    for b in bad:
        print(f"invalid DOI syntax: {b}", file=sys.stderr)
    if not dois:
        return 2
    prefixes = sorted({doi_prefix(d) for d in dois})
    ra_map, source, status = {}, "doi.org/doiRA (live)", 0
    if args.offline:
        source = f"offline table (verified {REGISTRY_DATE})"
    else:
        try:
            _, data = _get_json("https://doi.org/doiRA/" + ",".join(prefixes))
            for row in data or []:
                if isinstance(row, dict) and isinstance(row.get("DOI"), str):
                    ra_map[row["DOI"]] = row.get("RA") or ("NOT_FOUND:" + str(row.get("status")))
        except Unreachable as e:
            source = f"offline table (live lookup unreachable: {e})"
            status = 3
    out = []
    for d in dois:
        p = doi_prefix(d)
        ra = ra_map.get(p) or KNOWN_PREFIX_RA.get(p) or "unknown"
        route = RA_ROUTE.get(ra.lower(), "Unknown/other RA: keep DOI, human check (P2/P3); never fabricate.")
        out.append({"doi": d, "prefix": p, "ra": ra, "ra_source": source,
                    "ars_route": route, "landing": "https://doi.org/" + d})
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        for o in out:
            print(f"{o['doi']}\n  RA: {o['ra']}  ({o['ra_source']})\n  route: {o['ars_route']}\n")
    if status == 3 and any(o["ra"] == "unknown" for o in out):
        return 3
    return 0


def _handle_probe(handle: str) -> dict:
    url = "https://hdl.handle.net/api/handles/" + urllib.parse.quote(handle, safe="/()._-;:")
    code, data = _get_json(url)
    rc = data.get("responseCode") if isinstance(data, dict) else None
    res = {"handle": handle, "http": code, "responseCode": rc}
    exact_int = isinstance(rc, int) and not isinstance(rc, bool)
    if exact_int and rc == 1:
        res["exists"] = True
        urls, conneg = [], []
        for v in data.get("values", []):
            t = v.get("type")
            val = (v.get("data") or {}).get("value")
            if t == "URL" and isinstance(val, str):
                urls.append(val)
            elif t == "10320/loc" and isinstance(val, str):
                try:
                    root = ET.fromstring(val)
                    for loc in root.iter("location"):
                        href = loc.get("href") or loc.get("href_template")
                        if loc.get("http_role") == "conneg":
                            conneg.append({"template": href, "media_type": loc.get("media-type")})
                        elif href:
                            urls.append(href)
                except ET.ParseError:
                    pass
        res["urls"], res["conneg"] = urls, conneg
    elif exact_int and rc == 100:
        res["exists"] = False
    else:
        res["exists"] = None
    return res


def cmd_handle(args: argparse.Namespace) -> int:
    results, rc_out = [], 0
    for raw in args.ids:
        s = raw.strip()
        m = re.search(r"ndltd\.ncl\.edu\.tw/(?:handle|r)/([A-Za-z0-9]+)", s)
        if m:
            h = "11296/" + m.group(1)
        elif clean_doi(s):
            h = clean_doi(s)
        elif re.fullmatch(r"[A-Za-z0-9]+", s):
            h = "11296/" + s  # bare NDLTD id
        elif re.fullmatch(r"\d+(\.\d+)*/\S+", s):
            h = s
        else:
            print(f"cannot interpret: {s}", file=sys.stderr)
            rc_out = 2
            continue
        try:
            r = _handle_probe(h)
        except Unreachable as e:
            r = {"handle": h, "exists": None, "error": f"unreachable: {e}"}
            rc_out = max(rc_out, 3)
        if h.startswith("11296/"):
            r["ndltd_record"] = "https://ndltd.ncl.edu.tw/handle/" + h.split("/", 1)[1]
            r["cite_url"] = "https://hdl.handle.net/" + h
        if r.get("exists") is False:
            rc_out = max(rc_out, 1)
        results.append(r)
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return rc_out


# --------------------------------------------------------------------------
# Title normalization (conservative; mirrors ARS normalize_cn_title spirit)
# --------------------------------------------------------------------------
CJK_RE = re.compile(r"[㐀-䶿一-鿿豈-﫿]")


def has_cjk(s: str) -> bool:
    return bool(CJK_RE.search(s or ""))


def _fold_fullwidth(s: str) -> str:
    out = []
    for ch in s:
        o = ord(ch)
        if 0xFF01 <= o <= 0xFF5E:
            out.append(chr(o - 0xFEE0))
        elif ch == "　":
            out.append(" ")
        else:
            out.append(ch)
    return "".join(out)


def norm_journal(s: str) -> str:
    """Journal-title key for list matching. Folds 台->臺 (list uses 臺), fullwidth,
    whitespace, inert wrappers and punctuation. For lookup only, never for citing."""
    s = _fold_fullwidth(unicodedata.normalize("NFC", s or "")).strip()
    s = s.replace("台", "臺")
    s = re.sub(r"[《》〈〉「」『』【】\"'“”‘’]", "", s)
    s = re.sub(r"[\s:：·・\-–—_()（）]", "", s)
    return s.lower()


def norm_title(s: str) -> str:
    """Article-title key for dedup: fullwidth fold, whitespace touching CJK removed,
    outer wrappers and terminal 。/. removed. No 繁簡 folding (lossy)."""
    s = _fold_fullwidth(unicodedata.normalize("NFC", s or "")).strip()
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"\s*([㐀-鿿豈-﫿])\s*", r"\1", s)
    s = s.strip("《》「」『』【】“”\"' ")
    s = re.sub(r"[。.]$", "", s)
    return s.lower() if not has_cjk(s) else s


# --------------------------------------------------------------------------
# check-list: TSSCI / THCI list matching
# --------------------------------------------------------------------------
TITLE_COLS = ("期刊名稱", "刊名", "journal", "journal_title", "title", "期刊")


def _xlsx_rows(path: Path):
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(path) as z:
        shared = []
        if "xl/sharedStrings.xml" in z.namelist():
            root = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in root.findall("m:si", ns):
                shared.append("".join(t.text or "" for t in si.iter(
                    "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")))
        sheets = sorted(n for n in z.namelist() if re.match(r"xl/worksheets/sheet\d+\.xml$", n))
        for sheet in sheets:
            root = ET.fromstring(z.read(sheet))
            for row in root.iter("{%s}row" % ns["m"]):
                cells = {}
                for c in row.findall("m:c", ns):
                    ref = c.get("r", "")
                    col = re.sub(r"\d", "", ref)
                    t = c.get("t")
                    v = c.find("m:v", ns)
                    if t == "s" and v is not None:
                        val = shared[int(v.text)]
                    elif t == "inlineStr":
                        val = "".join(x.text or "" for x in c.iter(
                            "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t"))
                    else:
                        val = v.text if v is not None else ""
                    cells[col] = (val or "").strip()
                if cells:
                    width = max(_col_index(k) for k in cells) + 1
                    yield [cells.get(_col_name(i), "") for i in range(width)]


def _col_index(name: str) -> int:
    n = 0
    for ch in name:
        n = n * 26 + (ord(ch) - 64)
    return n - 1


def _col_name(i: int) -> str:
    s, i = "", i + 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def load_list(path: Path) -> list[dict]:
    suffix = path.suffix.lower()
    if suffix == ".xlsx":
        rows = list(_xlsx_rows(path))
    elif suffix in (".csv", ".tsv", ".txt"):
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        if suffix == ".txt" and "," not in text and "\t" not in text:
            rows = [["期刊名稱"]] + [[ln.strip()] for ln in text.splitlines() if ln.strip()]
        else:
            dialect = "excel-tab" if (suffix == ".tsv" or text.count("\t") > text.count(",")) else "excel"
            rows = list(csv.reader(io.StringIO(text), dialect=dialect))
    elif suffix == ".xls":
        raise SystemExit("old .xls is not readable with the standard library: save it as .xlsx or .csv")
    elif suffix == ".pdf":
        raise SystemExit("PDF lists cannot be parsed here: copy the table into a .csv "
                         "(columns 期刊名稱, 分級, 核心) or use resources/tssci_2025_education.csv")
    else:
        raise SystemExit(f"unsupported list format: {suffix}")
    header_i, title_i = None, None
    for i, r in enumerate(rows[:30]):
        for j, cell in enumerate(r):
            if cell.strip().lower() in TITLE_COLS:
                header_i, title_i = i, j
                break
        if header_i is not None:
            break
    if header_i is None:
        header_i, title_i = -1, 0
        header = [f"col{j}" for j in range(max(len(r) for r in rows) if rows else 1)]
    else:
        header = [h.strip() or f"col{j}" for j, h in enumerate(rows[header_i])]
    out = []
    for r in rows[header_i + 1:]:
        if title_i < len(r) and r[title_i].strip():
            rec = {header[j] if j < len(header) else f"col{j}": v for j, v in enumerate(r)}
            rec["_title"] = r[title_i].strip()
            out.append(rec)
    return out


def cmd_check_list(args: argparse.Namespace) -> int:
    lists = []
    for p in args.list:
        path = Path(p)
        if not path.is_file():
            print(f"list not found: {p}", file=sys.stderr)
            return 2
        for rec in load_list(path):
            rec["_list_file"] = path.name
            lists.append(rec)
    index: dict[str, list[dict]] = {}
    for rec in lists:
        index.setdefault(norm_journal(rec["_title"]), []).append(rec)
    results, any_miss = [], False
    for title in args.journal:
        key = norm_journal(title)
        exact = index.get(key, [])
        near = []
        if not exact and len(key) >= 3:
            for k, recs in index.items():
                if key in k or k in key:
                    near.extend(recs)
        status = "listed" if exact else ("candidate-only" if near else "not-in-supplied-list")
        if not exact:
            any_miss = True
        clean = lambda rs: [{k: v for k, v in r.items() if not k.startswith("_") or k == "_list_file"} | {"title": r["_title"]} for r in rs]
        results.append({"query": title, "status": status, "matches": clean(exact),
                        "candidates": clean(near[:10])})
    note = ("A list match is a venue quality signal only. 'not-in-supplied-list' means only that "
            "the supplied file lacks it (check field, year and the list's validity period).")
    print(json.dumps({"results": results, "note": note}, ensure_ascii=False, indent=2))
    return 1 if any_miss else 0


# --------------------------------------------------------------------------
# RIS -> ARS literature_corpus[] (schema: shared/contracts/passport/
# literature_corpus_entry.schema.json, additionalProperties: false)
# --------------------------------------------------------------------------
RIS_LINE = re.compile(r"^([A-Z][A-Z0-9])  -(?: (.*))?$")
TY_MAP = {
    "JOUR": "journal-article", "JFULL": "journal-article", "EJOUR": "journal-article",
    "MGZN": "other", "NEWS": "other",
    "CONF": "conference-paper", "CPAPER": "conference-paper",
    "THES": "dissertation",
    "BOOK": "book", "EBOOK": "book", "EDBOOK": "book",
    "CHAP": "chapter", "ECHAP": "chapter",
    "RPRT": "report", "GOVDOC": "report",
    "DATA": "dataset",
}
COMPOUND_SURNAMES = ("歐陽", "司馬", "諸葛", "張簡", "范姜", "上官", "皇甫", "東方", "司徒",
                     "西門", "公孫", "夏侯", "尉遲", "長孫", "慕容", "令狐", "端木", "澹臺",
                     "澹台", "鍾離", "宇文", "呼延", "簡楊", "張廖")


def parse_ris(text: str) -> list[tuple[int, dict]]:
    recs, cur, start, last = [], None, 0, None
    for ln_no, raw in enumerate(text.splitlines(), 1):
        line = raw.rstrip("\r").lstrip("﻿")
        m = RIS_LINE.match(line)
        if m:
            tag, val = m.group(1), (m.group(2) or "").strip()
            if tag == "TY":
                cur, start = {"TY": [val]}, ln_no
                last = "TY"
            elif tag == "ER":
                if cur is not None:
                    recs.append((start, cur))
                cur, last = None, None
            elif cur is not None:
                cur.setdefault(tag, []).append(val)
                last = tag
        elif cur is not None and last and line.strip():
            cur[last][-1] = (cur[last][-1] + " " + line.strip()).strip()
    if cur is not None:
        recs.append((start, cur))
    return recs


def split_bilingual(title: str) -> tuple[str, str | None]:
    """Airiti shows '中文題名 = English Title'. Keep the original-language part."""
    if " = " in title:
        a, b = title.split(" = ", 1)
        if has_cjk(a) and not has_cjk(b):
            return a.strip(), b.strip()
    return title.strip(), None


def parse_name(raw: str) -> dict | None:
    s = (raw or "").strip().strip(";,")
    if not s:
        return None
    # "王大明(Wang, Da-Ming)" or "王大明 (Da-Ming Wang)" -> keep CJK part
    m = re.match(r"^([㐀-鿿豈-﫿·．.]{2,})\s*[(（].*[)）]$", s)
    if m:
        s = m.group(1)
    if has_cjk(s):
        s = re.sub(r"\s+", "", s)
        if len(s) > 6 or re.search(r"(大學|學院|研究院|部|會|中心|局|署|公司|協會|學會)$", s):
            return {"literal": s}
        fam = next((c for c in COMPOUND_SURNAMES if s.startswith(c) and len(s) > len(c)), s[0])
        given = s[len(fam):]
        return {"family": fam, "given": given} if given else {"literal": s}
    if "," in s:
        fam, given = [x.strip() for x in s.split(",", 1)]
        return {"family": fam, "given": given} if fam else None
    parts = s.split()
    if len(parts) == 1:
        return {"literal": s}
    return {"family": parts[-1], "given": " ".join(parts[:-1])}


def _year(vals: list[str], roc: bool) -> int | None:
    for v in vals:
        m = re.search(r"(?<!\d)(1[89]\d\d|20\d\d|2100)(?!\d)", v)
        if m:
            return int(m.group(1))
        if roc:
            m = re.search(r"(?:民國)?\s*(?<!\d)(\d{2,3})(?!\d)", v)
            if m and 1 <= int(m.group(1)) <= 189:
                return int(m.group(1)) + 1911
    return None


def _ascii_key_part(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9]", "", s).lower()


STOP = {"a", "an", "the", "of", "on", "in", "and", "for", "to", "with", "from", "by", "at"}


def make_key(entry: dict, title_en: str | None, existing: set) -> str:
    a0 = entry["authors"][0]
    fam = _ascii_key_part(a0.get("family", "") or a0.get("literal", ""))
    title = entry["title"]
    if fam and not has_cjk(title):
        word = next((w for w in re.findall(r"[A-Za-z0-9]+", title) if w.lower() not in STOP), "")
        base = f"{fam}{entry['year']}{word.lower()}"
    else:
        h = hashlib.sha1(norm_title(title).encode("utf-8")).hexdigest()[:6]
        base = f"tw{entry['year']}_{h}"
    base = re.sub(r"[^A-Za-z0-9_:-]", "", base)
    if not base or not base[0].isalpha():
        base = "ref" + base
    key, n = base, 0
    while key in existing:
        n += 1
        key = base + "_" + "abcdefghijklmnopqrstuvwxyz"[(n - 1) % 26] * (1 + (n - 1) // 26)
    existing.add(key)
    return key


def ris_to_entries(path: Path, source: str, roc: bool, include_abstract: bool, now: str):
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    recs = parse_ris(text)
    entries, extras, rejected, keys = [], {}, [], set()
    abs_uri = path.resolve().as_uri()
    for line_no, r in recs:
        g = lambda *tags: [v for t in tags for v in r.get(t, []) if v]
        raw_title = (g("TI", "T1", "CT") or [""])[0]
        title, title_en = split_bilingual(raw_title)
        title_en = title_en or ((g("TT", "ST") or [None])[0] if has_cjk(title) else None)
        authors = [a for a in (parse_name(x) for x in g("AU", "A1")) if a]
        if not authors and g("A3", "A2") and r.get("TY", [""])[0] == "GOVDOC":
            authors = [{"literal": g("A3", "A2")[0]}]
        year = _year(g("PY", "Y1", "DA"), roc)
        missing = [f for f, ok in (("title", bool(title)), ("authors", bool(authors)),
                                   ("year", year is not None)) if not ok]
        src = f"{path.name}#record-line-{line_no}"
        if missing:
            reason = "missing_required_field"
            if missing == ["year"] and g("PY", "Y1", "DA"):
                reason = "year_unparseable"
            rej = {"source": src, "reason": reason, "missing_fields": missing,
                   "raw": {k: v for k, v in r.items() if k in ("TY", "TI", "T1", "AU", "PY", "Y1", "DA", "DO")}}
            rejected.append(rej)
            continue
        doi = None
        for v in g("DO", "M3", "UR", "L2"):
            doi = clean_doi(v) if ("doi" in v.lower() or v.startswith("10.")) else None
            if doi:
                break
        urls = [u for u in g("UR", "L2", "LK") if re.match(r"^https?://", u)]
        ndltd = next((u for u in urls if "ndltd.ncl.edu.tw" in u or "hdl.handle.net/11296/" in u), None)
        if doi:
            pointer = "https://doi.org/" + doi
        elif ndltd:
            m = re.search(r"(?:handle|r|11296)/([A-Za-z0-9]+)", ndltd)
            pointer = "https://hdl.handle.net/11296/" + m.group(1) if m else ndltd
        elif urls:
            pointer = urls[0]
        else:
            pointer = f"{abs_uri}#record-line-{line_no}"
        ty = (r.get("TY") or ["GEN"])[0].upper()
        vt = TY_MAP.get(ty)
        entry = {
            "citation_key": "",
            "title": title,
            "authors": authors,
            "year": year,
            "source_pointer": pointer,
        }
        venue = (g("T2", "JO", "JF", "JA", "BT", "SE") or [None])[0]
        if ty == "THES" and not venue:
            venue = (g("PB") or [None])[0]
        if venue:
            entry["venue"] = split_bilingual(venue)[0]
        if doi:
            entry["doi"] = doi
        tags = ["src:" + source, "lang:" + ("zh-Hant" if has_cjk(title) else "en")]
        tags += [k for kw in g("KW") for k in re.split(r"[;；、,，]\s*", kw) if k]
        entry["tags"] = list(dict.fromkeys(tags))
        entry["obtained_via"] = "other"
        entry["adapter_name"] = ADAPTER_NAME
        entry["adapter_version"] = VERSION
        entry["obtained_at"] = now
        if include_abstract and g("AB", "N2"):
            entry["abstract"] = " ".join(g("AB", "N2"))
        entry["source_acquired"] = False
        entry["description_last_audit"] = "none"
        if vt:
            entry["venue_type"], entry["venue_type_provenance"] = vt, "adapter_declared"
        else:
            entry["venue_type"], entry["venue_type_provenance"] = "unknown", "unknown"
        entry["citation_key"] = make_key(entry, title_en, keys)
        entries.append(entry)
        extras[entry["citation_key"]] = {
            "title_en": title_en, "ris_type": ty, "record": src,
            "volume": (g("VL") or [None])[0], "issue": (g("IS") or [None])[0],
            "start_page": (g("SP") or [None])[0], "end_page": (g("EP") or [None])[0],
            "publisher": (g("PB") or [None])[0], "urls": urls,
            "verification_state": "unverified",
        }
    return entries, extras, rejected, len(recs)


def _write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def cmd_ris_to_corpus(args: argparse.Namespace) -> int:
    now = _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    all_entries, all_extras, all_rej, total, seen = [], {}, [], 0, set()
    for f in args.ris:
        p = Path(f)
        if not p.is_file():
            print(f"not found: {f}", file=sys.stderr)
            return 2
        e, x, rj, n = ris_to_entries(p, args.source, args.roc_years, args.include_abstract, now)
        for ent in e:  # keep keys unique across several input files
            if ent["citation_key"] in seen:
                old = ent["citation_key"]
                ent["citation_key"] = make_key(ent, None, seen)
                x[ent["citation_key"]] = x.pop(old)
            else:
                seen.add(ent["citation_key"])
        all_entries += e
        all_extras.update(x)
        all_rej += rj
        total += n
    all_entries.sort(key=lambda e: e["citation_key"])
    if args.out:
        _write_json(Path(args.out), all_entries)
        _write_json(Path(args.out).with_suffix(".extras.json"), all_extras)
    else:
        print(json.dumps(all_entries, ensure_ascii=False, indent=2))
    if args.passport:
        # JSON is valid YAML 1.2, readable by ARS's YAML loaders.
        _write_json(Path(args.passport), {"literature_corpus": all_entries})
    if args.rejection_log:
        _write_json(Path(args.rejection_log), {
            "adapter_name": ADAPTER_NAME, "adapter_version": VERSION, "generated_at": now,
            "input_source": ", ".join(Path(f).name for f in args.ris),
            "rejected": all_rej,
            "summary": {"total_input": total, "total_accepted": len(all_entries),
                        "total_rejected": len(all_rej)}})
    print(f"records: {total}  accepted: {len(all_entries)}  rejected: {len(all_rej)}", file=sys.stderr)
    return 1 if all_rej else 0


# --------------------------------------------------------------------------
# dedup across corpora (international + local)
# --------------------------------------------------------------------------
def cmd_dedup(args: argparse.Namespace) -> int:
    items = []
    for f in args.corpus:
        data = json.loads(Path(f).read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data = data.get("literature_corpus", [])
        extras_path = Path(f).with_suffix(".extras.json")
        extras = json.loads(extras_path.read_text(encoding="utf-8")) if extras_path.is_file() else {}
        for e in data:
            items.append((Path(f).name, e, extras.get(e.get("citation_key"), {})))
    groups: dict[str, list] = {}
    for fname, e, x in items:
        keys = []
        if e.get("doi"):
            keys.append("doi:" + e["doi"].lower())
        keys.append(f"title:{norm_title(e.get('title', ''))}|{e.get('year')}")
        if x.get("title_en"):
            keys.append(f"title:{norm_title(x['title_en'])}|{e.get('year')}")
        for k in keys:
            groups.setdefault(k, []).append({"file": fname, "citation_key": e.get("citation_key"),
                                             "title": e.get("title"), "doi": e.get("doi")})
    dups = []
    seen_sets = set()
    for k, members in groups.items():
        ids = frozenset((m["file"], m["citation_key"]) for m in members)
        if len(ids) > 1 and ids not in seen_sets:
            seen_sets.add(ids)
            dups.append({"match_on": k.split(":", 1)[0], "key": k, "members": members})
    print(json.dumps({"duplicate_groups": dups,
                      "note": "Keep the record with the most complete metadata; a bilingual "
                              "title match is a candidate for a human check, not proof."},
                     ensure_ascii=False, indent=2))
    return 1 if dups else 0


# --------------------------------------------------------------------------
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="tw_lit_tools.py",
        description="Taiwan literature helpers for the taiwan-literature skill (stdlib only). "
                    "Never signs in anywhere; network calls go only to doi.org and hdl.handle.net.",
        epilog="Registry of sources and evidence: ../references/source_registry.md")
    p.add_argument("--version", action="version", version=VERSION)
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("search-urls", help="print public search URLs / entry pages per source")
    s.add_argument("query", help="query text, e.g. '數位學習 回饋素養'")
    s.add_argument("--only", nargs="*", help="limit to source keys (airiti tpi ndltd tcihss teric "
                   "naer_rh naer_terms pedia grb gpi hyread openalex ericdata)")
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_search_urls)

    s = sub.add_parser("terms", help="Taiwan/Mainland/English education term pairs for query building")
    s.add_argument("term", nargs="?", help="filter (any language); omit to list all")
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_terms)

    s = sub.add_parser("doi-ra", help="DOI registration agency (doi.org/doiRA) + ARS verification route")
    s.add_argument("doi", nargs="+", help="DOIs or https://doi.org/ URLs")
    s.add_argument("--offline", action="store_true", help="use only the built-in verified prefix table")
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_doi_ra)

    s = sub.add_parser("handle", help="Handle existence probe: NDLTD id/URL, 11296/<id>, or a DOI")
    s.add_argument("ids", nargs="+")
    s.set_defaults(func=cmd_handle)

    s = sub.add_parser("check-list", help="match journal titles against a TSSCI/THCI list file")
    s.add_argument("journal", nargs="+", help="journal title(s), e.g. 數位學習科技期刊")
    s.add_argument("--list", nargs="+", required=True,
                   help="list file(s): .csv .tsv .txt (one title per line) .xlsx")
    s.set_defaults(func=cmd_check_list)

    s = sub.add_parser("ris-to-corpus", help="convert RIS export(s) to ARS literature_corpus[] JSON")
    s.add_argument("ris", nargs="+", help="RIS file(s) exported by the user (UTF-8)")
    s.add_argument("--source", default="other",
                   help="label for tags, e.g. airiti, ndltd, tpi, hyread, tcihss (default: other)")
    s.add_argument("--out", help="write entries JSON here (+ <out>.extras.json sidecar)")
    s.add_argument("--passport", help="also write {literature_corpus: [...]} (JSON-as-YAML) here")
    s.add_argument("--rejection-log", help="write an ARS rejection_log here")
    s.add_argument("--roc-years", action="store_true",
                   help="accept 2-3 digit 民國 years (+1911); off by default")
    s.add_argument("--include-abstract", action="store_true",
                   help="copy AB/N2 into the PRIVATE abstract field")
    s.set_defaults(func=cmd_ris_to_corpus)

    s = sub.add_parser("dedup", help="find duplicate records across corpus JSON files")
    s.add_argument("corpus", nargs="+", help="entries JSON or passport JSON files")
    s.set_defaults(func=cmd_dedup)
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except SystemExit as e:
        if isinstance(e.code, str):
            print("error: " + e.code, file=sys.stderr)
            return 2
        raise


if __name__ == "__main__":
    sys.exit(main())
