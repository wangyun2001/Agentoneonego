---
name: finance-news-collector
description: Collect, deduplicate, score, and analyze finance news for 钱先生 from Reuters, CNBC, Bloomberg, 新浪财经, and 雪球. Use when the user needs an automated briefing with viewpoint distribution statistics and framework-based analysis (Bridgewater long cycle lens, BlackRock geopolitical risk dashboard lens, BCA-style constraints lens).
---

# Finance News Collector

Collect news from fixed sources, remove duplicates, rank by relevance, then auto-generate an analysis report.

## Run

Generate full report (recommended):

```bash
python scripts/fetch_finance_news.py --hours 24 --top 40 --report-out reports/qianxiansheng-report.md --json-out reports/qianxiansheng-news.json
```

Generate markdown list only:

```bash
python scripts/fetch_finance_news.py --hours 24 --top 30 --format markdown --out reports/finance-news.md
```

## Fixed Sources

- Reuters
- CNBC
- Bloomberg
- 新浪财经
- 雪球

## Analysis Framework (auto after reading articles)

After fetching and scoring, apply all three lenses:

1. **观点分派与占比**
   - Classify each item into viewpoints (growth-up, growth-down, inflation-up, inflation-down, risk-on, risk-off, policy-tightening, policy-easing, geopolitics, liquidity-stress).
   - Output count and percentage.

2. **Bridgewater 大周期理论（公开方法论视角）**
   - Use macro signals from the news set (growth, inflation, rates, debt/liquidity signals).
   - Infer a tentative cycle state and key watchpoints.

3. **BlackRock 地缘风险仪表盘（公开方法论视角）**
   - Build a simple geopolitical risk heatmap from news mentions.
   - Highlight high-frequency geopolitical drivers and potential market channels.

4. **BCA Research 约束框架（公开方法论视角）**
   - Summarize constraints across policy, valuation, earnings, credit, and liquidity.
   - Output what is binding vs non-binding.

## Output Style for 钱先生

- 先结论后依据
- 短句
- 少术语
- 不夸收益
- 不制造恐慌
