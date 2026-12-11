#!/usr/bin/env python3
"""tw_policy_feeds.py - collect Taiwan government policy news and quality
Taiwanese media items (public RSS / open data only) for academic research.

Part of the `taiwan-policy-news` skill, a new skill added to an Antigravity
adaptation of Academic Research Skills (ARS) v3.24.5 (CC BY-NC 4.0).

Python 3.9+ standard library only. No logins, no cookies, no paywalled pages:
this tool reads public RSS feeds and the public data.gov.tw metadata API.

Sub-commands
  list-feeds                     show the built-in feed registry
  fetch FEED_ID [FEED_ID ...]    pull items from one or more feeds
                                 (or a group: gov, media, moe, all)
  datagov-search "QUERY"         search dataset metadata on data.gov.tw
  datagov-get DATASET_ID         read one dataset's metadata (API v2)

Examples
  python3 tw_policy_feeds.py list-feeds
  python3 tw_policy_feeds.py fetch moe-news ey-ministries --since 2026-11-01 \\
      --keyword 數位學習 --keyword AI --format md --out tw_policy_items.md
  python3 tw_policy_feeds.py fetch gov --since 2026-12-01 --format json
  python3 tw_policy_feeds.py fetch moe-news --from-file saved_feed.xml
  python3 tw_policy_feeds.py datagov-search "教育部 新聞" --limit 10
  python3 tw_policy_feeds.py datagov-get 6564

Exit codes: 0 ok (possibly with per-feed warnings), 1 every source failed,
2 usage error.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import email.utils
import html
import io
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

VERSION = "1.0.0"
REGISTRY_DATE = "2026-12-11"
# Generic client name only; never put personal details in requests.
USER_AGENT = f"tw-policy-feeds/{VERSION} (academic research; stdlib urllib)"
TPE = dt.timezone(dt.timedelta(hours=8), "Asia/Taipei")

# ---------------------------------------------------------------------------
# Feed registry. "status" records what was checked on REGISTRY_DATE:
#   verified  - fetched on/near REGISTRY_DATE and returned current items
#   listed    - published on the agency's official RSS page, not fetched
#   stale     - fetched, but newest item is years old (kept for reference)
# source_type drives ARS evidence labelling:
#   official_grey_literature  government release / policy document
#   news_media                journalism; not peer reviewed
# ---------------------------------------------------------------------------
FEEDS = {
    # --- Ministry of Education (教育部) ---------------------------------
    "moe-news": dict(agency="教育部", agency_en="Ministry of Education",
        name="即時新聞 (press news)", url="https://www.edu.tw/Rss_News.aspx?n=9E7AC85F1954DDA8",
        fmt="rss", group="gov", lang="zh-TW", status="verified"),
    "moe-bulletin": dict(agency="教育部", agency_en="Ministry of Education",
        name="電子布告欄 (announcements)", url="https://www.edu.tw/Rss_News.aspx?n=4F8ED5441E33EA7B",
        fmt="rss", group="gov", lang="zh-TW", status="verified"),
    "moe-clarify": dict(agency="教育部", agency_en="Ministry of Education",
        name="即時新聞澄清 (clarifications)", url="https://www.edu.tw/Rss_News.aspx?n=FD56C961F1677400",
        fmt="rss", group="gov", lang="zh-TW", status="verified"),
    "moe-publications": dict(agency="教育部", agency_en="Ministry of Education",
        name="出版品 (publications incl. statistics yearbooks)",
        url="https://www.edu.tw/Rss_News.aspx?n=829446EED325AD02",
        fmt="rss", group="gov", lang="zh-TW", status="verified"),
    "moe-en-news": dict(agency="教育部", agency_en="Ministry of Education",
        name="News Updates (English)", url="https://english.moe.gov.tw/rss-117-1.html",
        fmt="rss", group="gov", lang="en", status="verified"),
    # --- Executive Yuan (行政院) ----------------------------------------
    "ey-news": dict(agency="行政院", agency_en="Executive Yuan",
        name="本院新聞 (Executive Yuan news)", url="https://www.ey.gov.tw/RSS_Content.aspx?ModuleType=3",
        fmt="rss", group="gov", lang="zh-TW", status="verified"),
    "ey-ministries": dict(agency="行政院(各部會)", agency_en="Executive Yuan - ministries",
        name="部會新聞 (news from all ministries; agency inferred from link domain)",
        url="https://www.ey.gov.tw/RSS_Content.aspx?ModuleType=4",
        fmt="rss", group="gov", lang="zh-TW", status="verified"),
    "ey-resolutions": dict(agency="行政院", agency_en="Executive Yuan",
        name="院會決議 (cabinet meeting resolutions)", url="https://www.ey.gov.tw/RSS_Content.aspx?ModuleType=6",
        fmt="rss", group="gov", lang="zh-TW", status="verified"),
    "ey-clarify": dict(agency="行政院(各部會)", agency_en="Executive Yuan - ministries",
        name="即時新聞澄清 (clarifications from ministries)", url="https://www.ey.gov.tw/RSS_Content.aspx?ModuleType=7",
        fmt="rss", group="gov", lang="zh-TW", status="listed"),
    # --- National Science and Technology Council (國科會) -----------------
    "nstc-newsdata": dict(agency="國家科學及技術委員會", agency_en="NSTC",
        name="新聞資料 (press releases)", url="https://www.nstc.gov.tw/nstc/rss/newsdata",
        fmt="rss", group="gov", lang="zh-TW", status="verified"),
    "nstc-news": dict(agency="國家科學及技術委員會", agency_en="NSTC",
        name="最新消息 (announcements, calls for proposals)", url="https://www.nstc.gov.tw/nstc/rss/news",
        fmt="rss", group="gov", lang="zh-TW", status="verified"),
    "nstc-events": dict(agency="國家科學及技術委員會", agency_en="NSTC",
        name="研討會及活動訊息 (seminars and events)", url="https://www.nstc.gov.tw/nstc/rss/events",
        fmt="rss", group="gov", lang="zh-TW", status="listed"),
    # --- National Development Council (國發會) ----------------------------
    "ndc-press": dict(agency="國家發展委員會", agency_en="NDC",
        name="新聞稿 (press releases)", url="https://www.ndc.gov.tw/Rss_News.aspx?n=114AAE178CD95D4C",
        fmt="rss", group="gov", lang="zh-TW", status="verified"),
    "ndc-major-policy": dict(agency="國家發展委員會", agency_en="NDC",
        name="重大政策 (major policy pages; no pubDate)",
        url="https://www.ndc.gov.tw/Rss_WebArchive.aspx?n=9382655DEF2D21C9",
        fmt="rss", group="gov", lang="zh-TW", status="verified"),
    "ndc-research": dict(agency="國家發展委員會", agency_en="NDC",
        name="研究報告 (research reports)", url="https://www.ndc.gov.tw/Rss_News3.aspx",
        fmt="rss", group="gov", lang="zh-TW", status="listed"),
    "ndc-plans": dict(agency="國家發展委員會", agency_en="NDC",
        name="行政院所屬各機關施政計畫 (annual administrative plans)",
        url="https://www.ndc.gov.tw/Rss_WebArchive.aspx?n=2421206077EBB11F",
        fmt="rss", group="gov", lang="zh-TW", status="listed"),
    # --- Ministry of Digital Affairs (數位發展部) -------------------------
    "moda-press-en": dict(agency="數位發展部", agency_en="Ministry of Digital Affairs",
        name="Press releases (English; open-data XML, not RSS)",
        url="https://www-api.moda.gov.tw/OpenData/xml/22",
        fmt="moda-xml", group="gov", lang="en", status="verified"),
    # --- Media (optional; not peer reviewed) -----------------------------
    "cna-lifehealth": dict(agency="中央通訊社", agency_en="Central News Agency (CNA)",
        name="生活 (life & health; most education news is filed here)",
        url="https://feeds.feedburner.com/rsscna/lifehealth",
        fmt="rss", group="media", lang="zh-TW", status="verified"),
    "cna-technology": dict(agency="中央通訊社", agency_en="Central News Agency (CNA)",
        name="科技 (technology)", url="https://feeds.feedburner.com/rsscna/technology",
        fmt="rss", group="media", lang="zh-TW", status="listed"),
    "cna-culture": dict(agency="中央通訊社", agency_en="Central News Agency (CNA)",
        name="文化 (culture)", url="https://feeds.feedburner.com/rsscna/culture",
        fmt="rss", group="media", lang="zh-TW", status="listed"),
    "cna-social": dict(agency="中央通訊社", agency_en="Central News Agency (CNA)",
        name="社會 (society)", url="https://feeds.feedburner.com/rsscna/social",
        fmt="rss", group="media", lang="zh-TW", status="listed"),
    "twreporter": dict(agency="報導者", agency_en="The Reporter (twreporter)",
        name="報導者 (latest 10 stories; text CC BY-NC-ND 3.0 TW)",
        url="https://public.twreporter.org/rss/twreporter-rss.xml",
        fmt="rss", group="media", lang="zh-TW", status="verified"),
}

GROUPS = {
    "gov": [k for k, v in FEEDS.items() if v["group"] == "gov" and v["status"] != "stale"],
    "media": [k for k, v in FEEDS.items() if v["group"] == "media"],
    "moe": [k for k in FEEDS if k.startswith("moe-")],
    "all": [k for k, v in FEEDS.items() if v["status"] != "stale"],
}

# Link domain -> agency, used for the Executive Yuan aggregate feeds.
DOMAIN_AGENCY = {
    "edu.tw": "教育部", "moe.gov.tw": "教育部", "moe.edu.tw": "教育部",
    "nstc.gov.tw": "國家科學及技術委員會", "ndc.gov.tw": "國家發展委員會",
    "moda.gov.tw": "數位發展部", "ey.gov.tw": "行政院", "mol.gov.tw": "勞動部",
    "mohw.gov.tw": "衛生福利部", "moi.gov.tw": "內政部", "moc.gov.tw": "文化部",
    "mofa.gov.tw": "外交部", "moea.gov.tw": "經濟部", "mof.gov.tw": "財政部",
    "moj.gov.tw": "法務部", "mot.gov.tw": "交通部", "moenv.gov.tw": "環境部",
    "ocac.gov.tw": "僑務委員會", "cip.gov.tw": "原住民族委員會",
    "hakka.gov.tw": "客家委員會", "sa.gov.tw": "運動部", "sports.gov.tw": "運動部",
    "dgbas.gov.tw": "行政院主計總處", "naer.edu.tw": "國家教育研究院",
    "nyc.gov.tw": "教育部青年發展署", "yda.gov.tw": "教育部青年發展署",
    "k12ea.gov.tw": "教育部國民及學前教育署",
}

DATAGOV_BASE = "https://data.gov.tw"


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def http_get(url: str, timeout: float, data: bytes | None = None,
             headers: dict | None = None) -> bytes:
    if url.startswith("file://"):
        with open(urllib.request.url2pathname(urllib.parse.urlparse(url).path), "rb") as fh:
            return fh.read()
    hdrs = {"User-Agent": USER_AGENT, "Accept": "*/*"}
    hdrs.update(headers or {})
    req = urllib.request.Request(url, data=data, headers=hdrs,
                                 method="POST" if data is not None else "GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # nosec - public URLs
        return resp.read()


def describe_error(exc: Exception) -> str:
    if isinstance(exc, urllib.error.HTTPError):
        hint = ""
        if exc.code in (403, 407):
            hint = (" (possibly a network proxy or the site refusing automated access; "
                    "do not retry in a loop - read the page in the browser instead)")
        return f"HTTP {exc.code} {exc.reason}{hint}"
    if isinstance(exc, urllib.error.URLError):
        return f"network error: {exc.reason}"
    return f"{type(exc).__name__}: {exc}"


def strip_html(text: str | None, limit: int = 300) -> str:
    if not text:
        return ""
    text = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", text)
    text = re.sub(r"(?s)<[^>]+>", " ", text)
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= limit else text[: limit - 1] + "…"


ROC_RE = re.compile(r"^\s*(\d{2,3})[-/.](\d{1,2})[-/.](\d{1,2})")


def parse_date(raw: str | None) -> dt.datetime | None:
    """RFC 822, ISO 8601, YYYY-MM-DD, or ROC (民國) YYY-MM-DD -> aware datetime."""
    if not raw:
        return None
    raw = raw.strip()
    try:
        d = email.utils.parsedate_to_datetime(raw)
        if d is not None:
            return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)
    except (TypeError, ValueError, IndexError):
        pass
    iso = raw.replace("Z", "+00:00")
    for candidate in (iso, iso.replace("/", "-")):
        try:
            d = dt.datetime.fromisoformat(candidate)
            return d if d.tzinfo else d.replace(tzinfo=TPE)
        except ValueError:
            pass
    m = ROC_RE.match(raw)
    if m and int(m.group(1)) < 200:  # ROC year
        try:
            return dt.datetime(int(m.group(1)) + 1911, int(m.group(2)), int(m.group(3)), tzinfo=TPE)
        except ValueError:
            return None
    return None


def parse_day(s: str) -> dt.date:
    try:
        return dt.date.fromisoformat(s)
    except ValueError:
        raise argparse.ArgumentTypeError(f"expected YYYY-MM-DD, got {s!r}")


TRACKING_PARAMS = re.compile(r"^(utm_|fbclid|gclid)")


def normalise_url(url: str) -> str:
    url = html.unescape((url or "").strip())
    try:
        p = urllib.parse.urlsplit(url)
    except ValueError:
        return url
    q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query, keep_blank_values=True)
         if not TRACKING_PARAMS.match(k)]
    scheme = "https" if p.scheme in ("http", "https") else p.scheme
    return urllib.parse.urlunsplit((scheme, p.netloc.lower(), p.path.rstrip("/") or "/",
                                    urllib.parse.urlencode(q), ""))


def clean_link(url: str) -> str:
    """Unescape and drop tracking parameters (utm_*), keeping everything else."""
    url = html.unescape((url or "").strip())
    try:
        p = urllib.parse.urlsplit(url)
    except ValueError:
        return url
    if not p.query:
        return url
    q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query, keep_blank_values=True)
         if not TRACKING_PARAMS.match(k)]
    return urllib.parse.urlunsplit((p.scheme, p.netloc, p.path, urllib.parse.urlencode(q), p.fragment))


def agency_from_link(link: str, default: str) -> str:
    host = urllib.parse.urlsplit(link).netloc.lower()
    for dom, ag in sorted(DOMAIN_AGENCY.items(), key=lambda kv: -len(kv[0])):
        if host == dom or host.endswith("." + dom):
            return ag
    return default


def localname(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def child_text(el: ET.Element, *names: str) -> str:
    for c in el:
        if localname(c.tag) in names and (c.text or "").strip():
            return c.text.strip()
    return ""


def safe_xml(raw: bytes) -> ET.Element:
    # Refuse DTDs/entities (billion-laughs style payloads) before parsing.
    head = raw[:4096].lower()
    if b"<!doctype" in head or b"<!entity" in raw.lower():
        raise ValueError("feed contains a DTD/ENTITY declaration; refused for safety")
    return ET.fromstring(raw)


# ---------------------------------------------------------------------------
# feed parsing
# ---------------------------------------------------------------------------
def parse_rss(raw: bytes) -> list[dict]:
    root = safe_xml(raw)
    items = []
    for el in root.iter():
        name = localname(el.tag)
        if name == "item":  # RSS 0.9x/1.0/2.0
            link = child_text(el, "link", "guid")
            items.append(dict(title=child_text(el, "title"), link=link,
                              date_raw=child_text(el, "pubDate", "date", "updated", "published"),
                              summary=child_text(el, "description", "encoded")))
        elif name == "entry":  # Atom
            link = ""
            for c in el:
                if localname(c.tag) == "link" and c.get("href"):
                    if c.get("rel", "alternate") == "alternate":
                        link = c.get("href")
                        break
                    link = link or c.get("href")
            items.append(dict(title=child_text(el, "title"), link=link,
                              date_raw=child_text(el, "published", "updated"),
                              summary=child_text(el, "summary", "content")))
    return items


def parse_moda_xml(raw: bytes) -> list[dict]:
    root = safe_xml(raw)
    items = []
    for el in root.iter():
        if localname(el.tag) != "Item":
            continue
        items.append(dict(title=child_text(el, "標題"), link=child_text(el, "來源網址"),
                          date_raw=child_text(el, "發布日期", "更新日期"),
                          summary=child_text(el, "網頁內容")))
    return items


PARSERS = {"rss": parse_rss, "moda-xml": parse_moda_xml}


def resolve_feed_ids(ids: list[str]) -> list[str]:
    out: list[str] = []
    for i in ids:
        if i in GROUPS:
            out.extend(GROUPS[i])
        elif i in FEEDS:
            out.append(i)
        else:
            print(f"error: unknown feed id or group {i!r}. Run `list-feeds`. "
                  f"Groups: {', '.join(GROUPS)}", file=sys.stderr)
            raise SystemExit(2)
    seen = set()
    return [x for x in out if not (x in seen or seen.add(x))]


def keyword_match(text: str, keywords: list[str], require_all: bool) -> list[str]:
    low = text.lower()
    hits = [k for k in keywords if k.lower() in low]
    if not keywords:
        return []
    if require_all and len(hits) != len(keywords):
        return []
    return hits


def cmd_fetch(args: argparse.Namespace) -> int:
    if args.from_file and len(args.feeds) != 1:
        print("error: --from-file needs exactly one feed id (used for labelling)", file=sys.stderr)
        return 2
    feed_ids = resolve_feed_ids(args.feeds)
    access_date = dt.datetime.now(TPE).date().isoformat()
    since = dt.datetime.combine(args.since, dt.time.min, TPE) if args.since else None
    until = dt.datetime.combine(args.until, dt.time.max, TPE) if args.until else None
    records, errors, seen = [], [], set()
    dup_count = 0
    for fid in feed_ids:
        meta = FEEDS[fid]
        try:
            if args.from_file:
                with open(args.from_file, "rb") as fh:
                    raw = fh.read()
            else:
                raw = http_get(meta["url"], args.timeout)
            items = PARSERS[meta["fmt"]](raw)
        except Exception as exc:  # report and continue with the other feeds
            errors.append(dict(feed_id=fid, url=meta["url"], error=describe_error(exc)))
            continue
        for it in items:
            published = parse_date(it["date_raw"])
            if since and (published is None or published < since):
                if not (published is None and args.keep_undated):
                    continue
            if until and published and published > until:
                continue
            summary = strip_html(it["summary"], args.summary_chars)
            hits = keyword_match(f"{it['title']} {summary}", args.keyword, args.all_keywords)
            if args.keyword and not hits:
                continue
            link = clean_link(it["link"])
            key = normalise_url(link) or it["title"]
            tkey = re.sub(r"\s+", "", it["title"])
            if key in seen or (tkey and tkey in seen):
                dup_count += 1
                continue
            seen.update({key, tkey})
            agency = meta["agency"]
            if fid in ("ey-ministries", "ey-clarify"):
                agency = agency_from_link(link, meta["agency"])
            records.append(dict(
                feed_id=fid, agency=agency, source_name=meta["name"],
                title=it["title"], link=link,
                published=published.astimezone(TPE).isoformat() if published else None,
                summary=summary, matched_keywords=hits,
                source_type="official_grey_literature" if meta["group"] == "gov" else "news_media",
                access="open (public feed)", access_date=access_date, lang=meta["lang"],
            ))
    records.sort(key=lambda r: r["published"] or "", reverse=True)
    if args.limit:
        records = records[: args.limit]
    result = dict(generated=dt.datetime.now(TPE).isoformat(timespec="seconds"),
                  tool=f"tw_policy_feeds.py {VERSION}", feeds=feed_ids,
                  filters=dict(since=str(args.since) if args.since else None,
                               until=str(args.until) if args.until else None,
                               keywords=args.keyword, all_keywords=args.all_keywords),
                  count=len(records), duplicates_removed=dup_count,
                  errors=errors, items=records)
    out = render_md(result) if args.format == "md" else json.dumps(result, ensure_ascii=False, indent=2)
    write_out(out, args.out)
    for e in errors:
        print(f"warning: {e['feed_id']}: {e['error']}", file=sys.stderr)
    return 1 if errors and len(errors) == len(feed_ids) else 0


def md_cell(s: str | None) -> str:
    return (s or "").replace("|", "\\|").replace("\n", " ")


def render_md(res: dict) -> str:
    f = res["filters"]
    lines = [
        "# Taiwan policy / news items",
        "",
        f"- Generated: {res['generated']} ({res['tool']})",
        f"- Feeds: {', '.join(res['feeds'])}",
        f"- Window: {f['since'] or '-'} to {f['until'] or '-'}; keywords: "
        f"{', '.join(f['keywords']) or '-'}{' (all required)' if f['all_keywords'] else ''}",
        f"- Items: {res['count']} (duplicates removed: {res['duplicates_removed']})",
        "",
        "Evidence labels: `official_grey_literature` = government release (policy document, "
        "not peer reviewed; an announcement is not evidence of an implemented outcome); "
        "`news_media` = journalism, not peer reviewed.",
        "",
        "| # | Date (Asia/Taipei) | Agency / outlet | Title | Type | Accessed |",
        "|---|---|---|---|---|---|",
    ]
    for i, r in enumerate(res["items"], 1):
        date = (r["published"] or "undated")[:10]
        lines.append(f"| {i} | {date} | {md_cell(r['agency'])} | [{md_cell(r['title'])}]({r['link']}) "
                     f"| {r['source_type']} | {r['access_date']} |")
    if res["errors"]:
        lines += ["", "## Feeds that could not be read", ""]
        lines += [f"- `{e['feed_id']}` {e['url']} - {e['error']}" for e in res["errors"]]
    lines += ["", "## Summaries", ""]
    for i, r in enumerate(res["items"], 1):
        kw = f" [keywords: {', '.join(r['matched_keywords'])}]" if r["matched_keywords"] else ""
        lines.append(f"{i}. **{r['title']}** - {r['summary'] or '(no summary in feed)'}{kw}")
    return "\n".join(lines) + "\n"


def write_out(text: str, path: str | None) -> None:
    if path:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        print(f"wrote {path} ({len(text.encode('utf-8'))} bytes)", file=sys.stderr)
    else:
        sys.stdout.write(text if text.endswith("\n") else text + "\n")


def cmd_list(args: argparse.Namespace) -> int:
    rows = [dict(id=k, **v) for k, v in FEEDS.items()
            if args.group == "all" or k in GROUPS.get(args.group, [])]
    if args.format == "json":
        print(json.dumps(dict(registry_date=REGISTRY_DATE, feeds=rows, groups=GROUPS),
                         ensure_ascii=False, indent=2))
        return 0
    print(f"Feed registry (checked {REGISTRY_DATE}; status: verified / listed / stale)\n")
    print(f"{'id':<18} {'group':<6} {'status':<9} {'agency':<14} name")
    for r in rows:
        print(f"{r['id']:<18} {r['group']:<6} {r['status']:<9} {r['agency']:<14} {r['name']}")
        if args.urls:
            print(f"{'':<18} {r['url']}")
    print(f"\nGroups: " + "; ".join(f"{g} ({len(v)})" for g, v in GROUPS.items()))
    return 0


# ---------------------------------------------------------------------------
# data.gov.tw
# ---------------------------------------------------------------------------
FIELD_ALIASES = {
    "id": ("datasetId", "nid", "資料集識別碼", "identifier", "id"),
    "title": ("title", "資料集名稱", "name"),
    "description": ("description", "資料集描述", "content", "body"),
    "agency": ("dataProvider", "提供機關", "agency_name", "agency", "publisher"),
    "modified": ("modifiedDate", "詮釋資料更新時間", "changed", "updated"),
    "frequency": ("updateFrequency", "更新頻率"),
    "formats": ("檔案格式", "format", "formats"),
    "download": ("資料下載網址", "distribution", "downloadURL"),
}


def pick(rec: dict, field: str):
    for k in FIELD_ALIASES[field]:
        if k in rec and rec[k] not in (None, ""):
            return rec[k]
    return ""


def normalise_dataset(rec: dict, base: str) -> dict:
    ds_id = str(pick(rec, "id"))
    dl = pick(rec, "download")
    fmts = pick(rec, "formats")
    if isinstance(dl, list) and not fmts:
        fmts = ";".join(sorted({str(d.get("resourceFormat", "")) for d in dl
                                if isinstance(d, dict) and d.get("resourceFormat")}))
    if isinstance(dl, list):
        dl = [d.get("resourceDownloadUrl") or d.get("downloadURL") or d.get("accessURL") or ""
              if isinstance(d, dict) else str(d) for d in dl]
        dl = ";".join(x for x in dl if x)
    return dict(dataset_id=ds_id, title=str(pick(rec, "title")),
                agency=str(pick(rec, "agency")),
                description=strip_html(str(pick(rec, "description")), 240),
                modified=str(pick(rec, "modified")), update_frequency=str(pick(rec, "frequency")),
                formats=str(fmts), download=str(dl)[:500],
                page=f"{base}/dataset/{ds_id}" if ds_id.isdigit() else "")


def load_catalog(raw: bytes) -> list[dict]:
    text = raw.decode("utf-8-sig", errors="replace").lstrip()
    if text[:1] in "[{":
        data = json.loads(text)
        if isinstance(data, dict):
            for key in ("result", "payload", "data", "records", "datasets"):
                if key in data:
                    data = data[key]
                    if isinstance(data, dict):
                        data = data.get("search_result") or data.get("records") or list(data.values())
                    break
        return [d for d in data if isinstance(d, dict)] if isinstance(data, list) else []
    return list(csv.DictReader(io.StringIO(text)))


def cache_dir() -> str:
    d = os.environ.get("TW_POLICY_CACHE") or os.path.join(
        os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache"),
        "tw_policy_feeds")
    os.makedirs(d, exist_ok=True)
    return d


def search_front(base: str, query: str, limit: int, timeout: float) -> list[dict]:
    body = json.dumps({"bool": [{"fulltext": {"value": query}}], "filter": [],
                       "page_num": 1, "page_limit": limit, "tids": [],
                       "sort": "_score_desc"}).encode("utf-8")
    raw = http_get(f"{base}/api/front/dataset/list", timeout, data=body,
                   headers={"Content-Type": "application/json", "Accept": "application/json"})
    data = json.loads(raw.decode("utf-8-sig"))
    payload = data.get("payload", data) if isinstance(data, dict) else {}
    rows = payload.get("search_result") or payload.get("result") or []
    if not isinstance(rows, list):
        raise ValueError("unexpected response shape from front search API")
    return rows


def search_catalog(base: str, query: str, args: argparse.Namespace) -> list[dict]:
    if args.catalog_file:
        with open(args.catalog_file, "rb") as fh:
            raw = fh.read()
    else:
        url = args.catalog_url or f"{base}/api/v2/rest/dataset/export"
        cpath = os.path.join(cache_dir(), "datagov_catalog_" +
                             re.sub(r"[^A-Za-z0-9]+", "_", url)[-60:])
        fresh = (os.path.exists(cpath) and not args.refresh and
                 (dt.datetime.now().timestamp() - os.path.getmtime(cpath)) < 86400 * 7)
        if fresh:
            with open(cpath, "rb") as fh:
                raw = fh.read()
        else:
            raw = http_get(url, max(args.timeout, 120))
            with open(cpath, "wb") as fh:
                fh.write(raw)
    rows = load_catalog(raw)
    terms = [t.lower() for t in query.split() if t]
    scored = []
    for r in rows:
        title = str(pick(r, "title")).lower()
        hay = " ".join([title, str(pick(r, "description")).lower(), str(pick(r, "agency")).lower()])
        if all(t in hay for t in terms):
            score = sum(3 if t in title else 1 for t in terms)
            scored.append((score, r))
    scored.sort(key=lambda x: -x[0])
    return [r for _, r in scored]


def cmd_datagov_search(args: argparse.Namespace) -> int:
    base = args.datagov_base.rstrip("/")
    notes, rows = [], None
    backends = ["front", "export"] if args.backend == "auto" else [args.backend]
    if args.catalog_file:
        backends = ["export"]
    for b in backends:
        try:
            rows = (search_front(base, args.query, max(args.limit * 3, 30), args.timeout)
                    if b == "front" else search_catalog(base, args.query, args))
            notes.append(f"backend {b}: ok ({len(rows)} rows)")
            break
        except Exception as exc:
            notes.append(f"backend {b}: failed - {describe_error(exc)}")
    if rows is None:
        print(json.dumps(dict(query=args.query, notes=notes, results=[]), ensure_ascii=False, indent=2))
        print("error: data.gov.tw could not be queried; search the site in the browser "
              f"({base}/datasets/search) instead.", file=sys.stderr)
        return 1
    results = [normalise_dataset(r, base) for r in rows]
    if args.agency:
        results = [r for r in results if args.agency in r["agency"]]
    results = results[: args.limit]
    access_date = dt.datetime.now(TPE).date().isoformat()
    if args.format == "md":
        lines = [f"# data.gov.tw search: {args.query}", "", f"- Accessed: {access_date}",
                 f"- Notes: {'; '.join(notes)}", "",
                 "| Dataset ID | Title | Agency | Updated | Formats |", "|---|---|---|---|---|"]
        lines += [f"| [{r['dataset_id']}]({r['page']}) | {md_cell(r['title'])} | {md_cell(r['agency'])} "
                  f"| {md_cell(r['modified'][:10])} | {md_cell(r['formats'])} |" for r in results]
        write_out("\n".join(lines) + "\n", args.out)
    else:
        write_out(json.dumps(dict(query=args.query, accessed=access_date, notes=notes,
                                  count=len(results), results=results),
                             ensure_ascii=False, indent=2), args.out)
    return 0


def cmd_datagov_get(args: argparse.Namespace) -> int:
    base = args.datagov_base.rstrip("/")
    if not re.fullmatch(r"[A-Za-z0-9-]+", args.dataset_id):
        print("error: dataset id must be alphanumeric (e.g. 6564)", file=sys.stderr)
        return 2
    url = f"{base}/api/v2/rest/dataset/{args.dataset_id}"
    try:
        data = json.loads(http_get(url, args.timeout).decode("utf-8-sig"))
    except Exception as exc:
        print(f"error: {url}: {describe_error(exc)}", file=sys.stderr)
        return 1
    if not data.get("success", True):
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 1
    rec = data.get("result", data)
    out = dict(api=url, accessed=dt.datetime.now(TPE).date().isoformat(),
               summary=normalise_dataset(rec, base), raw=rec)
    write_out(json.dumps(out, ensure_ascii=False, indent=2), args.out)
    return 0


# ---------------------------------------------------------------------------
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="tw_policy_feeds.py",
        description=__doc__.split("\n\n", 1)[1] if __doc__ else "",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    sub = p.add_subparsers(dest="cmd", metavar="COMMAND")

    lf = sub.add_parser("list-feeds", help="show the feed registry")
    lf.add_argument("--group", default="all", choices=sorted(GROUPS), help="filter by group")
    lf.add_argument("--format", default="table", choices=["table", "json"])
    lf.add_argument("--urls", action="store_true", help="also print feed URLs (table format)")
    lf.set_defaults(func=cmd_list)

    fe = sub.add_parser("fetch", help="pull items from feeds to JSON or markdown",
                        description="Pull items from one or more registry feeds or groups "
                                    f"({', '.join(GROUPS)}), filter, dedupe and label them.")
    fe.add_argument("feeds", nargs="+", help="feed ids and/or group names")
    fe.add_argument("--since", type=parse_day, help="keep items published on/after YYYY-MM-DD (Asia/Taipei)")
    fe.add_argument("--until", type=parse_day, help="keep items published on/before YYYY-MM-DD")
    fe.add_argument("--keyword", "-k", action="append", default=[],
                    help="keyword to match in title/summary (repeatable; any match by default)")
    fe.add_argument("--all-keywords", action="store_true", help="require every keyword to match")
    fe.add_argument("--keep-undated", action="store_true", help="keep items with no date when --since is set")
    fe.add_argument("--limit", type=int, default=0, help="max items after sorting newest first")
    fe.add_argument("--summary-chars", type=int, default=300)
    fe.add_argument("--format", default="json", choices=["json", "md"])
    fe.add_argument("--out", help="write to this file instead of stdout")
    fe.add_argument("--from-file", help="parse a saved feed file instead of downloading (one feed id)")
    fe.add_argument("--timeout", type=float, default=30.0)
    fe.set_defaults(func=cmd_fetch)

    ds = sub.add_parser("datagov-search", help="search data.gov.tw dataset metadata",
                        description="Search data.gov.tw. Backend 'front' uses the site's search API "
                                    "(undocumented); 'export' downloads the metadata catalogue "
                                    "(cached 7 days) and filters it locally; 'auto' tries front, then export.")
    ds.add_argument("query", help="space-separated terms, all must match (e.g. '教育部 新聞')")
    ds.add_argument("--limit", type=int, default=20)
    ds.add_argument("--agency", help="keep only datasets whose provider contains this text")
    ds.add_argument("--backend", default="auto", choices=["auto", "front", "export"])
    ds.add_argument("--catalog-file", help="use a locally saved catalogue (CSV or JSON)")
    ds.add_argument("--catalog-url", help="override the catalogue export URL")
    ds.add_argument("--refresh", action="store_true", help="ignore the cached catalogue")
    ds.add_argument("--datagov-base", default=DATAGOV_BASE, help=argparse.SUPPRESS)
    ds.add_argument("--format", default="json", choices=["json", "md"])
    ds.add_argument("--out")
    ds.add_argument("--timeout", type=float, default=30.0)
    ds.set_defaults(func=cmd_datagov_search)

    dg = sub.add_parser("datagov-get", help="read one dataset's metadata (GET /api/v2/rest/dataset/{id})")
    dg.add_argument("dataset_id")
    dg.add_argument("--datagov-base", default=DATAGOV_BASE, help=argparse.SUPPRESS)
    dg.add_argument("--out")
    dg.add_argument("--timeout", type=float, default=30.0)
    dg.set_defaults(func=cmd_datagov_get)
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        parser.print_help()
        return 2
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
