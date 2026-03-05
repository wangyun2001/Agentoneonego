#!/usr/bin/env python3
"""Fetch, deduplicate, score, and analyze finance news from fixed sources.

Sources:
- Reuters
- CNBC
- Bloomberg
- 新浪财经
- 雪球

Outputs:
- Raw ranked list (JSON / Markdown)
- Framework-based report for 钱先生
"""

from __future__ import annotations

import argparse
import json
import re
import time
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from html import unescape
from typing import Dict, Iterable, List, Optional, Tuple
from urllib.parse import urlparse, urlunparse
from urllib.request import Request, urlopen
import difflib
import xml.etree.ElementTree as ET


USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/122.0.0.0 Safari/537.36"
)


@dataclass
class Source:
    name: str
    rss: Optional[str] = None
    homepage: Optional[str] = None


@dataclass
class NewsItem:
    source: str
    title: str
    url: str
    published_at: Optional[str]
    summary: str
    score: float = 0.0
    viewpoint_tags: List[str] = None


SOURCES: List[Source] = [
    Source("Reuters", rss="https://feeds.reuters.com/reuters/businessNews", homepage="https://www.reuters.com/markets/"),
    Source("CNBC", rss="https://www.cnbc.com/id/10001147/device/rss/rss.html", homepage="https://www.cnbc.com/finance/"),
    Source("Bloomberg", rss="https://feeds.bloomberg.com/markets/news.rss", homepage="https://www.bloomberg.com/markets"),
    Source("新浪财经", rss="https://rss.sina.com.cn/finance/globalnews.xml", homepage="https://finance.sina.com.cn/"),
    Source("雪球", rss=None, homepage="https://xueqiu.com/"),
]

RELEVANCE_KEYWORDS = {
    "inflation": 2.5,
    "cpi": 2.5,
    "ppi": 2.0,
    "fed": 2.5,
    "fomc": 2.5,
    "ecb": 2.0,
    "interest rate": 2.5,
    "rate cut": 2.5,
    "rate hike": 2.5,
    "recession": 2.0,
    "unemployment": 1.8,
    "gdp": 2.0,
    "通胀": 2.5,
    "降息": 2.5,
    "加息": 2.5,
    "美联储": 2.8,
    "经济衰退": 2.2,
    "bond": 1.8,
    "treasury": 2.2,
    "yield": 2.0,
    "volatility": 1.8,
    "liquidity": 1.6,
    "default": 2.2,
    "bank": 1.2,
    "earnings": 1.3,
    "债券": 1.8,
    "收益率": 2.0,
    "违约": 2.2,
    "流动性": 1.8,
    "财报": 1.2,
    "mortgage": 2.2,
    "housing": 1.6,
    "tax": 1.6,
    "insurance": 1.5,
    "retirement": 1.8,
    "房贷": 2.2,
    "住房": 1.6,
    "税": 1.2,
    "养老金": 1.8,
    "保险": 1.5,
}

VIEWPOINT_RULES: Dict[str, List[str]] = {
    "growth_up": ["gdp growth", "expansion", "复苏", "增长", "就业改善", "soft landing"],
    "growth_down": ["recession", "衰退", "下滑", "裁员", "demand weak", "hard landing"],
    "inflation_up": ["inflation rose", "sticky inflation", "通胀上行", "物价上涨"],
    "inflation_down": ["disinflation", "inflation cool", "通胀回落", "物价放缓"],
    "policy_tightening": ["rate hike", "hawkish", "qt", "加息", "收紧", "紧缩"],
    "policy_easing": ["rate cut", "dovish", "qe", "降息", "宽松", "刺激"],
    "risk_on": ["risk-on", "equity rally", "risk appetite", "反弹", "风险偏好"],
    "risk_off": ["selloff", "flight to safety", "避险", "抛售", "波动上升"],
    "geopolitics": ["sanction", "war", "tariff", "election", "制裁", "冲突", "地缘"],
    "liquidity_stress": ["liquidity squeeze", "funding stress", "credit spread", "流动性紧张", "信用利差"],
}

GEO_BUCKETS: Dict[str, List[str]] = {
    "US-China": ["us-china", "中美", "tariff", "tech restriction"],
    "Russia-Ukraine": ["ukraine", "russia", "俄乌"],
    "Middle East": ["middle east", "israel", "iran", "中东"],
    "Global Trade": ["trade war", "shipping", "supply chain", "航运", "供应链"],
}


def fetch_text(url: str, timeout: int = 15) -> str:
    req = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(req, timeout=timeout) as resp:  # nosec B310
        return resp.read().decode("utf-8", errors="ignore")


def normalize_url(url: str) -> str:
    p = urlparse(url)
    query = ""
    if p.query and p.path in ("", "/"):
        query = p.query
    return urlunparse((p.scheme, p.netloc.lower(), p.path.rstrip("/"), "", query, ""))


def parse_datetime(dt: Optional[str]) -> Optional[datetime]:
    if not dt:
        return None
    try:
        return parsedate_to_datetime(dt).astimezone(timezone.utc)
    except Exception:
        return None


def strip_html(html: str) -> str:
    txt = re.sub(r"<[^>]+>", " ", html)
    txt = unescape(txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt


def parse_rss(xml_text: str, source_name: str) -> List[NewsItem]:
    items: List[NewsItem] = []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return items

    for node in root.findall(".//item"):
        title = (node.findtext("title") or "").strip()
        link = (node.findtext("link") or "").strip()
        desc = (node.findtext("description") or "").strip()
        pub = (node.findtext("pubDate") or "").strip()
        if not title or not link:
            continue
        dt = parse_datetime(pub)
        items.append(
            NewsItem(
                source=source_name,
                title=strip_html(title),
                url=normalize_url(link),
                published_at=dt.isoformat() if dt else None,
                summary=strip_html(desc)[:400],
                viewpoint_tags=[],
            )
        )
    return items


def parse_homepage_links(html: str, source_name: str, homepage: str) -> List[NewsItem]:
    items: List[NewsItem] = []
    for m in re.finditer(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', html, flags=re.I | re.S):
        href, text = m.group(1), strip_html(m.group(2))
        if len(text) < 12:
            continue
        if href.startswith("/"):
            base = urlparse(homepage)
            href = f"{base.scheme}://{base.netloc}{href}"
        if not href.startswith("http"):
            continue
        items.append(
            NewsItem(
                source=source_name,
                title=text[:180],
                url=normalize_url(href),
                published_at=None,
                summary="",
                viewpoint_tags=[],
            )
        )
    return items[:120]


def classify_viewpoints(item: NewsItem) -> List[str]:
    text = f"{item.title} {item.summary}".lower()
    tags: List[str] = []
    for tag, patterns in VIEWPOINT_RULES.items():
        if any(p.lower() in text for p in patterns):
            tags.append(tag)
    if not tags:
        tags = ["uncertain"]
    return tags


def relevance_score(item: NewsItem) -> float:
    text = f"{item.title} {item.summary}".lower()
    score = 0.0
    for kw, weight in RELEVANCE_KEYWORDS.items():
        if kw.lower() in text:
            score += weight

    if item.published_at:
        try:
            dt = datetime.fromisoformat(item.published_at.replace("Z", "+00:00"))
            age_h = (datetime.now(timezone.utc) - dt).total_seconds() / 3600
            if age_h <= 24:
                score += 1.2
            elif age_h <= 72:
                score += 0.6
        except Exception:
            pass

    return round(score, 2)


def deduplicate(items: Iterable[NewsItem], title_threshold: float = 0.9) -> List[NewsItem]:
    unique: List[NewsItem] = []
    seen_urls = set()
    for item in items:
        if item.url in seen_urls:
            continue

        duplicate = False
        for kept in unique:
            ratio = difflib.SequenceMatcher(None, item.title, kept.title).ratio()
            if ratio >= title_threshold:
                duplicate = True
                break

        if not duplicate:
            unique.append(item)
            seen_urls.add(item.url)
    return unique


def within_hours(item: NewsItem, hours: int) -> bool:
    if not item.published_at:
        return True
    try:
        dt = datetime.fromisoformat(item.published_at.replace("Z", "+00:00"))
        return dt >= datetime.now(timezone.utc) - timedelta(hours=hours)
    except Exception:
        return True


def collect_news(hours: int) -> List[NewsItem]:
    all_items: List[NewsItem] = []

    for source in SOURCES:
        rss_items: List[NewsItem] = []
        if source.rss:
            try:
                xml_text = fetch_text(source.rss)
                rss_items = parse_rss(xml_text, source.name)
            except Exception:
                rss_items = []

        if rss_items:
            all_items.extend(rss_items)
        elif source.homepage:
            try:
                html = fetch_text(source.homepage)
                all_items.extend(parse_homepage_links(html, source.name, source.homepage))
            except Exception:
                continue

        time.sleep(0.2)

    all_items = [x for x in all_items if within_hours(x, hours)]
    deduped = deduplicate(all_items)

    for item in deduped:
        item.viewpoint_tags = classify_viewpoints(item)
        item.score = relevance_score(item)

    deduped.sort(key=lambda x: (x.score, x.published_at or ""), reverse=True)
    return deduped


def viewpoint_distribution(items: List[NewsItem]) -> List[Tuple[str, int, float]]:
    counter: Dict[str, int] = {}
    total = 0
    for item in items:
        for tag in item.viewpoint_tags or ["uncertain"]:
            counter[tag] = counter.get(tag, 0) + 1
            total += 1
    result = []
    for tag, cnt in sorted(counter.items(), key=lambda x: x[1], reverse=True):
        pct = (cnt / total * 100.0) if total else 0.0
        result.append((tag, cnt, round(pct, 1)))
    return result


def bridgewater_lens(items: List[NewsItem]) -> str:
    tags = [t for item in items for t in (item.viewpoint_tags or [])]
    growth_down = tags.count("growth_down")
    growth_up = tags.count("growth_up")
    infl_up = tags.count("inflation_up")
    infl_down = tags.count("inflation_down")
    tightening = tags.count("policy_tightening")
    easing = tags.count("policy_easing")
    stress = tags.count("liquidity_stress")

    if growth_down + stress > growth_up + 2 and tightening >= easing:
        stage = "后周期偏防守"
    elif growth_up >= growth_down and infl_down >= infl_up and easing >= tightening:
        stage = "中周期偏修复"
    else:
        stage = "过渡期，信号混合"

    return (
        f"- 周期判断：{stage}\n"
        "- 依据：综合增长、通胀、政策、流动性四组信号。\n"
        f"- 当前样本特征：增长下行({growth_down})/上行({growth_up})，"
        f"通胀上行({infl_up})/下行({infl_down})，政策收紧({tightening})/宽松({easing})，"
        f"流动性压力({stress})。"
    )


def blackrock_geo_lens(items: List[NewsItem]) -> str:
    text_all = " ".join([f"{x.title} {x.summary}".lower() for x in items])
    counts: List[Tuple[str, int]] = []
    for bucket, kws in GEO_BUCKETS.items():
        c = sum(text_all.count(k.lower()) for k in kws)
        counts.append((bucket, c))
    counts.sort(key=lambda x: x[1], reverse=True)

    lines = ["- 地缘风险热度（按提及频次）："]
    for b, c in counts:
        level = "高" if c >= 6 else "中" if c >= 2 else "低"
        lines.append(f"  - {b}: {level}（{c}）")
    lines.append("- 传导关注：能源、航运、供应链、风险偏好。")
    return "\n".join(lines)


def bca_constraints_lens(items: List[NewsItem]) -> str:
    tags = [t for item in items for t in (item.viewpoint_tags or [])]
    constraints = {
        "政策约束": tags.count("policy_tightening") - tags.count("policy_easing"),
        "增长约束": tags.count("growth_down") - tags.count("growth_up"),
        "通胀约束": tags.count("inflation_up") - tags.count("inflation_down"),
        "流动性约束": tags.count("liquidity_stress"),
        "地缘约束": tags.count("geopolitics"),
    }
    lines = ["- 约束框架结论："]
    for k, v in constraints.items():
        state = "强" if v >= 3 else "中" if v >= 1 else "弱"
        lines.append(f"  - {k}: {state}（指标={v}）")
    lines.append("- 优先看‘强约束’是否缓解，再决定风险暴露调整。")
    return "\n".join(lines)


def executive_conclusion(items: List[NewsItem]) -> str:
    if not items:
        return "样本不足，暂不下结论。"
    top = items[:10]
    avg = sum(x.score for x in top) / len(top)
    risk_off = sum(1 for x in top if "risk_off" in (x.viewpoint_tags or []))
    risk_on = sum(1 for x in top if "risk_on" in (x.viewpoint_tags or []))

    if risk_off > risk_on:
        stance = "短期偏谨慎。先控波动，再看增量机会。"
    elif risk_on > risk_off:
        stance = "短期中性偏积极。仍需纪律仓位。"
    else:
        stance = "短期中性。等待更清晰信号。"

    return f"新闻相关度均值 {avg:.2f}。{stance}"


def to_markdown(items: List[NewsItem], top: int) -> str:
    lines = ["# 金融新闻简报（自动抓取）", "", "数据源：Reuters / CNBC / Bloomberg / 新浪财经 / 雪球", ""]
    for idx, item in enumerate(items[:top], 1):
        pub = item.published_at or "N/A"
        tags = ", ".join(item.viewpoint_tags or ["uncertain"])
        lines.append(f"{idx}. [{item.title}]({item.url})")
        lines.append(f"   - 来源：{item.source} | 相关度：{item.score} | 观点：{tags} | 时间：{pub}")
        if item.summary:
            lines.append(f"   - 摘要：{item.summary}")
    lines.append("")
    return "\n".join(lines)


def to_framework_report(items: List[NewsItem], top: int) -> str:
    top_items = items[:top]
    dist = viewpoint_distribution(top_items)

    lines = [
        "# 钱先生市场观察报告（自动生成）",
        "",
        "## 先结论",
        executive_conclusion(top_items),
        "",
        "## 依据",
        "### 1) 观点分派与占比",
    ]
    for tag, cnt, pct in dist:
        lines.append(f"- {tag}: {cnt} ({pct}%)")

    lines.extend(
        [
            "",
            "### 2) Bridgewater 大周期理论（公开方法论视角）",
            bridgewater_lens(top_items),
            "",
            "### 3) BlackRock 地缘风险仪表盘（公开方法论视角）",
            blackrock_geo_lens(top_items),
            "",
            "### 4) BCA Research 约束框架（公开方法论视角）",
            bca_constraints_lens(top_items),
            "",
            "## 样本清单（Top）",
        ]
    )

    for i, item in enumerate(top_items, 1):
        lines.append(f"{i}. [{item.title}]({item.url}) | {item.source} | score={item.score}")

    lines.append("")
    lines.append("注：以上为公开信息聚合与规则化分析，不构成投资建议。")
    return "\n".join(lines)


def write_file(path: str, content: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch and rank finance news.")
    parser.add_argument("--hours", type=int, default=24)
    parser.add_argument("--top", type=int, default=30)
    parser.add_argument("--format", choices=["json", "markdown"], default="markdown")
    parser.add_argument("--out", help="Output file path for list mode.")
    parser.add_argument("--report-out", help="Output file path for framework report.")
    parser.add_argument("--json-out", help="Output file path for ranked JSON list.")
    args = parser.parse_args()

    items = collect_news(args.hours)

    if args.out:
        if args.format == "json":
            content = json.dumps([asdict(x) for x in items[: args.top]], ensure_ascii=False, indent=2)
        else:
            content = to_markdown(items, args.top)
        write_file(args.out, content)

    if args.report_out:
        write_file(args.report_out, to_framework_report(items, args.top))

    if args.json_out:
        write_file(args.json_out, json.dumps([asdict(x) for x in items[: args.top]], ensure_ascii=False, indent=2))

    if not args.out and not args.report_out and not args.json_out:
        default_md = to_markdown(items, args.top)
        print(default_md)
    else:
        print(f"Done. Total={len(items)}")


if __name__ == "__main__":
    main()
