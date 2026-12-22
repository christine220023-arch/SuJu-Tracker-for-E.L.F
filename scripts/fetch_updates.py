#!/usr/bin/env python3
"""
Super Junior 2026 自动动态抓取脚本（仅使用 Python 标准库，零 pip 依赖）

抓取来源：
1. Google News RSS（团体 + 9 位现役成员多语种关键词，重点增强艺声抓取）
2. 已核实的 5 个官方 YouTube 频道 RSS

运行方式：
  python scripts/fetch_updates.py
输出文件：
  data/updates.json（保留原有 members / yesung_spotlight / pinned_highlights 静态基准数据）
"""

from __future__ import annotations

import datetime as dt
import email.utils
import html
import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Optional

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT_DIR / "data" / "updates.json"

USER_AGENT = (
    "Mozilla/5.0 (compatible; SJ2026TrackerBot/1.0; "
    "+https://github.com/)"
)
REQUEST_TIMEOUT = 15
MAX_ITEMS_PER_FEED = 8
MAX_TOTAL_NEWS_ITEMS = 80

# Google News RSS 关键词配置（艺声权重最高，多语种覆盖）
GOOGLE_NEWS_QUERIES: List[Dict[str, str]] = [
    {"member": "艺声", "label": "艺声 (韩)", "q": "예성 슈퍼주니어", "hl": "ko", "gl": "KR", "ceid": "KR:ko"},
    {"member": "艺声", "label": "艺声 (英)", "q": "\"Yesung\" \"Super Junior\"", "hl": "en", "gl": "US", "ceid": "US:en"},
    {"member": "艺声", "label": "艺声 (中)", "q": "艺声 Super Junior", "hl": "zh-CN", "gl": "CN", "ceid": "CN:zh-Hans"},
    {"member": "Super Junior 团体", "label": "SJ 团体 (英)", "q": "\"Super Junior\" 2026 OR 2027", "hl": "en", "gl": "US", "ceid": "US:en"},
    {"member": "Super Junior 团体", "label": "SJ 团体 (韩)", "q": "슈퍼주니어 2026", "hl": "ko", "gl": "KR", "ceid": "KR:ko"},
    {"member": "利特", "label": "利特", "q": "이특 슈퍼주니어 OR \"Leeteuk\" \"Super Junior\"", "hl": "en", "gl": "US", "ceid": "US:en"},
    {"member": "希澈", "label": "希澈", "q": "김희철 슈퍼주니어 OR \"Heechul\" \"Super Junior\"", "hl": "en", "gl": "US", "ceid": "US:en"},
    {"member": "神童", "label": "神童", "q": "신동 슈퍼주니어 OR \"Shindong\" \"Super Junior\"", "hl": "en", "gl": "US", "ceid": "US:en"},
    {"member": "银赫", "label": "银赫", "q": "은혁 슈퍼주니어 OR \"Eunhyuk\" \"Super Junior\"", "hl": "en", "gl": "US", "ceid": "US:en"},
    {"member": "东海", "label": "东海", "q": "동해 슈퍼주니어 OR \"Donghae\" \"Super Junior\"", "hl": "en", "gl": "US", "ceid": "US:en"},
    {"member": "始源", "label": "始源", "q": "최시원 슈퍼주니어 OR \"Choi Siwon\" OR \"Siwon\"", "hl": "en", "gl": "US", "ceid": "US:en"},
    {"member": "厉旭", "label": "厉旭", "q": "려욱 슈퍼주니어 OR \"Ryeowook\" \"Super Junior\"", "hl": "en", "gl": "US", "ceid": "US:en"},
    {"member": "圭贤", "label": "圭贤", "q": "규현 슈퍼주니어 OR \"Kyuhyun\" \"Super Junior\"", "hl": "en", "gl": "US", "ceid": "US:en"},
]

# 仅收录已核实的官方 YouTube channel_id（未核实的账号不填入，避免请求失败）
YOUTUBE_CHANNELS: List[Dict[str, str]] = [
    {"member": "艺声", "source": "YESUNG Official (YouTube)", "channel_id": "UCIyf-61zXjAW0inVbWZzCYw"},
    {"member": "艺声", "source": "예세이 Yessay (YouTube)", "channel_id": "UC-A42LutO5qF-fuKopOGx7g"},
    {"member": "Super Junior 团体", "source": "SUPER JUNIOR Official (YouTube)", "channel_id": "UCFipx49muiJ8-d2YsnLlNVw"},
    {"member": "利特", "source": "트기트기 이특 LEETEUK (YouTube)", "channel_id": "UCTphzdoK4JCjmkWBFEoIeeA"},
    {"member": "银赫 & 东海 (D&E)", "source": "SUPER JUNIOR-D&E (YouTube)", "channel_id": "UCGZqzaAnwEVYAMyQod7I2sA"},
]

CATEGORY_KEYWORDS = {
    "music": [
        "album", "single", "ep", "mv", "teaser", "comeback", "track", "song",
        "release", "live clip", "cover", "spotify", "itunes", "where we are",
        "pedazos", "alive", "continue", "runaway", "promise", "专辑", "单曲", "回归", "新歌",
        "앨범", "발매", "신곡", "뮤비", "티저", "음원", "컴백",
    ],
    "tour": [
        "tour", "concert", "fancon", "encore", "show", "ticket", "arena", "dome",
        "festival", "meeting", "schedule", "super show", "ordinary", "seoul",
        "tokyo", "taipei", "hong kong", "bangkok", "macau", "singapore", "kaohsiung",
        "巡演", "演唱会", "见面会", "安可", "音乐节", "购票", "콘서트", "투어", "팬미팅", "공연",
    ],
    "acting": [
        "drama", "movie", "film", "netflix", "musical", "death note", "frankenstein",
        "bloodhounds", "actor", "cast", "theater", "theatre", "剧", "电影", "音乐剧",
        "드라마", "영화", "뮤지컬", "출연", "개봉",
    ],
    "variety": [
        "variety", "radio", "yessay", "ep.", "behind", "vlog", "interview", "show",
        "knowing bros", "my little old boy", "prince and the pauper", "ces",
        "youtube", "live", "broadcast", "综艺", "电台", "花絮", "采访", "直播",
        "예능", "라디오", "비하인드", "인터뷰", "방송", "유튜브",
    ],
}


def strip_html(text: str) -> str:
    if not text:
        return ""
    unescaped = html.unescape(text)
    cleaned = re.sub(r"<[^>]+>", " ", unescaped)
    return re.sub(r"\s+", " ", cleaned).strip()


def normalize_title_key(title: str) -> str:
    return re.sub(r"[\W_]+", "", title.lower())[:80]


def classify_categories(text: str, member: str) -> List[str]:
    low = text.lower()
    cats: List[str] = []
    if "艺声" in member or "yesung" in low or "예성" in low:
        cats.append("yesung")
    for cat, keywords in CATEGORY_KEYWORDS.items():
        if any(kw in low for kw in keywords):
            cats.append(cat)
    if not cats:
        cats.append("variety")
    return sorted(set(cats))


def parse_rfc_or_iso_date(raw: str) -> str:
    if not raw:
        return ""
    raw = raw.strip()
    try:
        parsed = email.utils.parsedate_to_datetime(raw)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt.timezone.utc)
        return parsed.astimezone(dt.timezone.utc).isoformat()
    except Exception:
        pass
    try:
        iso = raw.replace("Z", "+00:00")
        parsed = dt.datetime.fromisoformat(iso)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt.timezone.utc)
        return parsed.astimezone(dt.timezone.utc).isoformat()
    except Exception:
        return ""


def fetch_url(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
        return resp.read()


def fetch_google_news(cfg: Dict[str, str]) -> List[Dict]:
    params = urllib.parse.urlencode(
        {"q": cfg["q"], "hl": cfg["hl"], "gl": cfg["gl"], "ceid": cfg["ceid"]}
    )
    url = f"https://news.google.com/rss/search?{params}"
    xml_bytes = fetch_url(url)
    root = ET.fromstring(xml_bytes)
    items: List[Dict] = []

    for node in root.findall("./channel/item")[:MAX_ITEMS_PER_FEED]:
        raw_title = strip_html(node.findtext("title") or "")
        link = (node.findtext("link") or "").strip()
        pub_raw = node.findtext("pubDate") or ""
        source_el = node.find("source")
        source_name = strip_html(source_el.text if source_el is not None and source_el.text else "Google News")

        if not raw_title or not link:
            continue

        # 去掉 Google News 标题末尾的 " - 媒体名" 重复部分
        if source_name and raw_title.endswith(f" - {source_name}"):
            title = raw_title[: -(len(source_name) + 3)].strip()
        else:
            title = raw_title

        iso_date = parse_rfc_or_iso_date(pub_raw)
        items.append(
            {
                "id": f"gn_{normalize_title_key(title)[:24]}_{abs(hash(link)) % 100000}",
                "member": cfg["member"],
                "title": title,
                "url": link,
                "source": source_name,
                "platform": "news",
                "published_at": iso_date,
                "categories": classify_categories(f"{title} {source_name}", cfg["member"]),
            }
        )
    return items


def fetch_youtube_rss(cfg: Dict[str, str]) -> List[Dict]:
    url = f"https://www.youtube.com/feeds/videos.xml?channel_id={cfg['channel_id']}"
    xml_bytes = fetch_url(url)
    root = ET.fromstring(xml_bytes)
    ns = {
        "atom": "http://www.w3.org/2005/Atom",
        "yt": "http://www.youtube.com/xml/schemas/2015",
    }
    items: List[Dict] = []

    for entry in root.findall("atom:entry", ns)[:MAX_ITEMS_PER_FEED]:
        title = strip_html(entry.findtext("atom:title", default="", namespaces=ns))
        link_el = entry.find("atom:link[@rel='alternate']", ns)
        link = link_el.attrib.get("href", "").strip() if link_el is not None else ""
        published_raw = entry.findtext("atom:published", default="", namespaces=ns)
        video_id = entry.findtext("yt:videoId", default="", namespaces=ns).strip()

        if not title or not link:
            continue

        iso_date = parse_rfc_or_iso_date(published_raw)
        items.append(
            {
                "id": f"yt_{video_id or abs(hash(link)) % 100000}",
                "member": cfg["member"],
                "title": title,
                "url": link,
                "source": cfg["source"],
                "platform": "youtube",
                "published_at": iso_date,
                "categories": classify_categories(f"{title} {cfg['source']}", cfg["member"]),
            }
        )
    return items


def load_existing_data() -> Dict:
    if DATA_PATH.exists():
        try:
            return json.loads(DATA_PATH.read_text(encoding="utf-8"))
        except Exception as exc:
            print(f"[WARN] 无法解析现有 data/updates.json，将保留空结构: {exc}")
    return {}


def main() -> None:
    existing = load_existing_data()
    collected: List[Dict] = []
    errors: List[str] = []

    # 1. 抓取 Google News RSS
    for cfg in GOOGLE_NEWS_QUERIES:
        try:
            fetched = fetch_google_news(cfg)
            print(f"[OK] Google News ({cfg['label']}): {len(fetched)} 条")
            collected.extend(fetched)
        except Exception as exc:
            msg = f"Google News ({cfg['label']}) 抓取失败: {exc}"
            print(f"[WARN] {msg}")
            errors.append(msg)

    # 2. 抓取已核实的 YouTube 官方频道 RSS
    for cfg in YOUTUBE_CHANNELS:
        try:
            fetched = fetch_youtube_rss(cfg)
            print(f"[OK] YouTube ({cfg['source']}): {len(fetched)} 条")
            collected.extend(fetched)
        except Exception as exc:
            msg = f"YouTube ({cfg['source']}) 抓取失败: {exc}"
            print(f"[WARN] {msg}")
            errors.append(msg)

    # 3. 去重（URL + 归一化标题）
    seen_urls = set()
    seen_titles = set()
    deduped: List[Dict] = []
    for item in collected:
        u = item.get("url", "").strip()
        tk = normalize_title_key(item.get("title", ""))
        if not u or u in seen_urls or (tk and tk in seen_titles):
            continue
        seen_urls.add(u)
        if tk:
            seen_titles.add(tk)
        deduped.append(item)

    # 4. 排序：最新在前（无日期置后）
    deduped.sort(key=lambda x: x.get("published_at") or "", reverse=True)

    # 如果所有网络请求均失败，保留原有 live_updates 避免覆盖为空
    if not deduped and existing.get("live_updates"):
        print("[WARN] 本次抓取无有效新结果，保留原有 live_updates 快照。")
        final_updates = existing["live_updates"]
    else:
        final_updates = deduped[:MAX_TOTAL_NEWS_ITEMS]

    now_utc = dt.datetime.now(dt.timezone.utc)
    now_cst = now_utc.astimezone(dt.timezone(dt.timedelta(hours=8)))

    output = {
        "schema_version": 1,
        "snapshot_date": now_cst.strftime("%Y-%m-%d"),
        "last_updated_utc": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "last_updated_cst": now_cst.strftime("%Y-%m-%d %H:%M CST"),
        "fetch_status": {
            "total_feeds": len(GOOGLE_NEWS_QUERIES) + len(YOUTUBE_CHANNELS),
            "error_count": len(errors),
            "youtube_channels_monitored": [c["source"] for c in YOUTUBE_CHANNELS],
            "note": "仅通过公开 RSS 聚合新闻与已核实 YouTube 频道；Instagram/X 受平台限制无法免费自动抓取，页面内保留官方直达入口。",
        },
        # 保留手动核实的基线数据（艺声重点、团体与 9 位成员档案）
        "yesung_spotlight": existing.get("yesung_spotlight", {}),
        "group_highlights": existing.get("group_highlights", []),
        "members": existing.get("members", []),
        "live_updates": final_updates,
    }

    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    DATA_PATH.write_text(
        json.dumps(output, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"[DONE] 已写入 {DATA_PATH}，共 {len(final_updates)} 条动态（错误 {len(errors)} 个）。")


if __name__ == "__main__":
    main()
