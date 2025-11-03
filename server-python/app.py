import os
import time
from collections import Counter
from datetime import datetime, timedelta, timezone
from urllib.parse import quote_plus

import feedparser
from flask import Flask, jsonify, request
from flask_cors import CORS
from pytrends.request import TrendReq

PORT = int(os.getenv("PORT", "4000"))
CACHE_TTL = 60  # seconds

app = Flask(__name__)
CORS(app)

# -------------------- simple in‑memory cache --------------------
_cache = {}

def cache_get(key):
    v = _cache.get(key)
    if not v:
        return None
    data, exp = v
    if time.time() > exp:
        _cache.pop(key, None)
        return None
    return data

def cache_set(key, data, ttl=CACHE_TTL):
    _cache[key] = (data, time.time() + ttl)

# -------------------- helpers --------------------
def trends_client():
    # retries/timeouts help when Google is moody
    return TrendReq(
        hl="en-US",
        tz=0,
        timeout=(10, 25),
        retries=2,
        backoff_factor=0.1
    )

def build_news_series_from_rss(query: str, geo: str, hours: int = 168):
    """Fallback: build a timeseries by counting Google News RSS items per hour."""
    url = f"https://news.google.com/rss/search?q={quote_plus(query)}&hl=en-US&gl={geo}&ceid={geo}:en"
    feed = feedparser.parse(url)
    buckets = Counter()

    for e in feed.entries:
        dt = None
        if getattr(e, "published_parsed", None):
            dt = datetime(*e.published_parsed[:6]).replace(tzinfo=timezone.utc)
        elif getattr(e, "updated_parsed", None):
            dt = datetime(*e.updated_parsed[:6]).replace(tzinfo=timezone.utc)
        if not dt:
            continue
        key = dt.replace(minute=0, second=0, microsecond=0)  # round to hour
        buckets[key] += 1

    now = datetime.utcnow().replace(minute=0, second=0, microsecond=0, tzinfo=timezone.utc)
    times = [now - timedelta(hours=i) for i in range(hours)]
    times.reverse()
    series = [{"date": t.strftime("%Y-%m-%d %H:%M"), "value": int(buckets.get(t, 0))} for t in times]
    return series

# -------------------- endpoints --------------------
@app.get("/api/health")
def health():
    return jsonify({"ok": True, "time": datetime.utcnow().isoformat() + "Z"})

# Top trends via Google Trends RSS (reliable, no key)
@app.get("/api/trends/top")
def top_trends():
    geo = request.args.get("geo", "US").upper()
    ck = f"top::{geo}"
    cached = cache_get(ck)
    if cached:
        return jsonify(cached)

    rss_url = f"https://trends.google.com/trending/rss?geo={quote_plus(geo)}"
    feed = feedparser.parse(rss_url)

    trends = []
    for e in feed.entries[:20]:
        title = getattr(e, "title", "").strip()
        traffic = getattr(e, "ht_approx_traffic", "")  # namespaced field, may be absent
        if title:
            trends.append({"query": title, "title": title, "formattedTraffic": traffic})

    data = {"trends": trends, "geo": geo}
    cache_set(ck, data, ttl=60)
    return jsonify(data)

# Interest over time: try pytrends; if empty, build series from RSS counts
@app.get("/api/trends/interest-over-time")
def interest_over_time():
    geo = request.args.get("geo", "US").upper()
    q = request.args.get("q", "").strip()
    if not q:
        return jsonify({"series": [], "geo": geo})

    ck = f"series::{geo}::{q}"
    cached = cache_get(ck)
    if cached:
        return jsonify(cached)

    series = []
    error = None

    # 1) try pytrends (last 7 days, high resolution)
    try:
        py = trends_client()
        py.build_payload([q], geo=geo, timeframe="now 7-d")
        df = py.interest_over_time()
        if df is not None and not df.empty:
            for idx, row in df.iterrows():
                v = row[q]
                series.append({
                    "date": idx.strftime("%Y-%m-%d %H:%M"),
                    "value": 0 if (v != v) else int(v)  # NaN guard
                })
    except Exception as e:
        error = f"pytrends: {e}"

    # 2) fallback: build series from Google News RSS if pytrends empty
    if not series:
        try:
            series = build_news_series_from_rss(q, geo, hours=24*7)
            if not series:
                error = (error or "") + " ; rss-series empty"
        except Exception as e:
            error = (error or "") + f" ; rss-fallback: {e}"

    data = {"series": series, "geo": geo, "q": q}
    if error and not series:
        data["error"] = error

    cache_set(ck, data, ttl=45)
    return jsonify(data)

# Related news via Google News RSS (no key)
@app.get("/api/news")
def news():
    q = request.args.get("q", "").strip()
    geo = request.args.get("geo", "US").upper()
    if not q:
        return jsonify({"articles": [], "geo": geo})

    ck = f"news::{geo}::{q}"
    cached = cache_get(ck)
    if cached:
        return jsonify(cached)

    url = f"https://news.google.com/rss/search?q={quote_plus(q)}&hl=en-US&gl={geo}&ceid={geo}:en"
    feed = feedparser.parse(url)
    articles = []
    for e in feed.entries[:24]:
        # published
        try:
            if getattr(e, "published_parsed", None):
                pub = datetime(*e.published_parsed[:6]).strftime("%Y-%m-%d %H:%M")
            else:
                pub = getattr(e, "published", "") or ""
        except Exception:
            pub = getattr(e, "published", "") or ""
        # source
        try:
            source = getattr(getattr(e, "source", None), "title", "") or "Google News"
        except Exception:
            source = "Google News"

        articles.append({
            "title": getattr(e, "title", ""),
            "link": getattr(e, "link", ""),
            "published": pub,
            "source": source
        })

    data = {"articles": articles, "geo": geo, "query": q}
    cache_set(ck, data, ttl=60)
    return jsonify(data)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT, debug=True)
