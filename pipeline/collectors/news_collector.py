"""Free public RSS news collector across 5 global financial categories.

Uses only `requests` + Python stdlib `xml.etree.ElementTree` (no extra dependencies).
CLI: python -m pipeline.collectors.news_collector [--out data/daily_news.json]
"""

from __future__ import annotations

import argparse
import json
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Set
import requests


HKT = timezone(timedelta(hours=8))

RSS_FEEDS: List[Dict[str, str]] = [
    # 1. Global Macro & Politics
    {
        "category": "global_macro_politics",
        "category_zh": "全球宏觀與政經",
        "source_default": "Google News Business",
        "url": "https://news.google.com/rss/headlines/section/topic/BUSINESS?hl=zh-HK&gl=HK&ceid=HK:zh-Hant",
    },
    {
        "category": "global_macro_politics",
        "category_zh": "全球宏觀與政經",
        "source_default": "Google News Macro EN",
        "url": "https://news.google.com/rss/search?q=Federal+Reserve+OR+central+bank+OR+tariffs+OR+inflation+when:1d&hl=en-US&gl=US&ceid=US:en",
    },
    # 2. Equities & Markets
    {
        "category": "equities_markets",
        "category_zh": "環球股市與資金流",
        "source_default": "CNBC Finance",
        "url": "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=10000664",
    },
    {
        "category": "equities_markets",
        "category_zh": "環球股市與資金流",
        "source_default": "CNBC Markets",
        "url": "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=15839069",
    },
    # 3. Real Estate / Property
    {
        "category": "real_estate",
        "category_zh": "地產與樓市動態",
        "source_default": "Google News Real Estate",
        "url": "https://news.google.com/rss/search?q=real+estate+OR+housing+market+OR+mortgage+rates+when:1d&hl=en-US&gl=US&ceid=US:en",
    },
    {
        "category": "real_estate",
        "category_zh": "地產與樓市動態",
        "source_default": "Google News HK Property",
        "url": "https://news.google.com/rss/search?q=%E6%A8%93%E5%B8%82+OR+%E6%8C%89%E6%8F%AD+OR+%E6%88%BF%E5%9C%B0%E7%94%A2+when:1d&hl=zh-HK&gl=HK&ceid=HK:zh-Hant",
    },
    # 4. Commodities & Energy
    {
        "category": "commodities_energy",
        "category_zh": "大宗商品與能源",
        "source_default": "Google News Commodities",
        "url": "https://news.google.com/rss/search?q=crude+oil+OR+gold+price+OR+OPEC+OR+copper+when:1d&hl=en-US&gl=US&ceid=US:en",
    },
    # 5. Crypto / Web3
    {
        "category": "crypto_web3",
        "category_zh": "加密貨幣與 Web3",
        "source_default": "CoinDesk",
        "url": "https://www.coindesk.com/arc/outboundfeeds/rss/",
    },
    {
        "category": "crypto_web3",
        "category_zh": "加密貨幣與 Web3",
        "source_default": "Google News Crypto",
        "url": "https://news.google.com/rss/search?q=Bitcoin+OR+Ethereum+OR+crypto+regulation+when:1d&hl=en-US&gl=US&ceid=US:en",
    },
]


def _normalize_title_key(title: str) -> str:
    cleaned = re.sub(r"\s*[-–—|]\s*[^-–—|]{2,40}$", "", title.strip())
    return re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "", cleaned.lower())[:64]


def _parse_pub_date(raw: Optional[str]) -> Optional[datetime]:
    if not raw:
        return None
    raw = raw.strip()
    try:
        dt = parsedate_to_datetime(raw)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(HKT)
    except Exception:
        pass
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(HKT)
    except Exception:
        return None


def _parse_rss_xml(
    xml_text: str,
    category: str,
    category_zh: str,
    source_default: str,
    cutoff_hkt: datetime,
    per_feed_limit: int = 10,
) -> List[Dict[str, str]]:
    items_out: List[Dict[str, str]] = []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return []

    for item in root.findall(".//item"):
        title_el = item.find("title")
        link_el = item.find("link")
        pub_el = item.find("pubDate")
        source_el = item.find("source")

        title = (title_el.text or "").strip() if title_el is not None else ""
        link = (link_el.text or "").strip() if link_el is not None else ""
        if not title:
            continue

        pub_dt = _parse_pub_date(pub_el.text if pub_el is not None else None)
        if pub_dt is not None and pub_dt < cutoff_hkt:
            continue

        source = (source_el.text or "").strip() if (source_el is not None and source_el.text) else source_default
        published_str = pub_dt.isoformat(timespec="seconds") if pub_dt is not None else ""

        items_out.append(
            {
                "title": title,
                "source": source,
                "category": category,
                "category_zh": category_zh,
                "published": published_str,
                "link": link,
            }
        )
        if len(items_out) >= per_feed_limit:
            break
    return items_out


def collect_daily_news(max_items: int = 40, lookback_hours: int = 36, timeout: int = 12) -> Dict[str, Any]:
    """Fetch, filter, and deduplicate up to `max_items` global financial headlines."""
    now_utc = datetime.now(timezone.utc)
    now_hkt = now_utc.astimezone(HKT)
    cutoff_hkt = now_hkt - timedelta(hours=lookback_hours)

    by_category: Dict[str, List[Dict[str, str]]] = {}
    seen_keys: Set[str] = set()

    headers = {"User-Agent": "Mozilla/5.0 (compatible; jacky-macro-ip/1.0)"}

    for feed in RSS_FEEDS:
        try:
            resp = requests.get(feed["url"], headers=headers, timeout=timeout)
            resp.raise_for_status()
            parsed = _parse_rss_xml(
                resp.text,
                category=feed["category"],
                category_zh=feed["category_zh"],
                source_default=feed["source_default"],
                cutoff_hkt=cutoff_hkt,
                per_feed_limit=10,
            )
            cat_bucket = by_category.setdefault(feed["category"], [])
            for h in parsed:
                key = _normalize_title_key(h["title"])
                if not key or key in seen_keys:
                    continue
                seen_keys.add(key)
                cat_bucket.append(h)
        except Exception:
            continue

    # Round-robin across categories so all 5 categories are balanced up to max_items
    merged: List[Dict[str, str]] = []
    cat_order = [
        "global_macro_politics",
        "equities_markets",
        "real_estate",
        "commodities_energy",
        "crypto_web3",
    ]
    idx = 0
    while len(merged) < max_items:
        added_any = False
        for cat in cat_order:
            bucket = by_category.get(cat, [])
            if idx < len(bucket):
                merged.append(bucket[idx])
                added_any = True
                if len(merged) >= max_items:
                    break
        if not added_any:
            break
        idx += 1

    return {
        "schema_version": "1.0",
        "generated_at_utc": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "generated_at_hkt": now_hkt.isoformat(timespec="seconds"),
        "as_of_date": now_hkt.strftime("%Y-%m-%d"),
        "headline_count": len(merged),
        "headlines": merged,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Collect past-24h global financial headlines via public RSS.")
    parser.add_argument(
        "--out",
        type=Path,
        default=Path(__file__).resolve().parents[2] / "data" / "daily_news.json",
    )
    parser.add_argument("--max-items", type=int, default=40)
    args = parser.parse_args()

    payload = collect_daily_news(max_items=args.max_items)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[OK] Collected {payload['headline_count']} daily news headlines -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
