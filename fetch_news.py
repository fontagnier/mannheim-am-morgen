#!/usr/bin/env python3
"""Fetch public RSS/Atom feeds and create news.json for Mannheim am Morgen."""
import email.utils
import hashlib
import html
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

FEEDS = [
    ("Stadt Mannheim", "https://www.mannheim.de/rss/nachrichten", "Mannheim"),
    ("RNZ Mannheim / Metropolregion", "https://www.rnz.de/feed/151-RL_metropolregion-mannheim_free.xml", "Mannheim"),
    ("RNZ Kultur Regional", "https://www.rnz.de/feed/166-RL_Kultur_regional_free.xml", "Kultur"),
    ("RNZ Sport Regional", "https://www.rnz.de/feed/163-RL_Sport_regional_free.xml", "Sport & Bewegung"),
    ("SWR Nachrichten", "https://www.swr.de/~rss/index.xml", "Region"),
]
OUT = Path("news.json")
BERLIN = ZoneInfo("Europe/Berlin")

def clean(value):
    value = re.sub(r"<[^>]+>", " ", value or "")
    value = html.unescape(value)
    return re.sub(r"\s+", " ", value).strip()

def local_date(value):
    if not value:
        return None
    try:
        dt = email.utils.parsedate_to_datetime(value)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(BERLIN)
    except Exception:
        try:
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(BERLIN)
        except Exception:
            return None

def text_of(node, names):
    for name in names:
        found = node.find(name)
        if found is not None and found.text:
            return found.text
    for child in list(node):
        if child.tag.split("}")[-1] in names and child.text:
            return child.text
    return ""

def get_link(node):
    link = text_of(node, ["link"])
    if link:
        return link.strip()
    for child in list(node):
        if child.tag.split("}")[-1] == "link":
            href = child.attrib.get("href")
            if href and child.attrib.get("rel", "alternate") == "alternate":
                return href
    return ""

def category_for(title, summary, default):
    s = (title + " " + summary).lower()
    rules = [
        ("Kommunalpolitik", ["gemeinderat", "stadtrat", "gemeinderät", "stadtverwaltung", "bürgermeister", "haushalt", "kommunal", "wahl", "dezernat", "stadthaus"]),
        ("Verkehr", ["bahn", "straßenbahn", "öpnv", "bus", "radweg", "fahrrad", "verkehr", "baustelle", "brücke", "straße", "sperrung"]),
        ("Wohnen", ["miete", "mieten", "wohnung", "wohnen", "wohnungsbau", "baugebiet", "immobilien"]),
        ("Soziales", ["sozial", "armut", "teilhabe", "integration", "pflege", "senior", "kinderarmut", "beratung"]),
        ("Klima", ["klima", "hitze", "wärme", "energie", "co2", "klimaschutz", "umwelt", "nachhaltig"]),
        ("Kultur", ["kultur", "musik", "konzert", "theater", "museum", "ausstellung", "festival", "kunst", "literatur", "oper"]),
        ("Natur", ["wald", "rhein", "neckar", "naturschutz", "natur", "park", "grünfläche", "baum", "vogel", "artenvielfalt"]),
        ("Gesundheit", ["gesundheit", "medizin", "krankenhaus", "gesund im alter", "prävention", "bewegung im alter"]),
        ("Sport & Bewegung", ["sport", "laufen", "wandern", "radfahren", "fitness", "bewegung", "adler mannheim", "waldhof", "rhein-neckar löwen"]),
    ]
    for cat, words in rules:
        if any(w in s for w in words):
            return cat
    if default in ("Kultur", "Sport & Bewegung"):
        return default
    return "Kommunalpolitik" if default == "Mannheim" else "Region"

def relevance(title, summary, source):
    s = (title + " " + summary).lower()
    score = 0
    if "mannheim" in s: score += 9
    if any(w in s for w in ["gemeinderat", "stadtrat", "haushalt", "verkehr", "wohnen", "sozial", "klima", "kultur"]): score += 4
    if source.startswith("Stadt Mannheim"): score += 2
    if source.startswith("RNZ Mannheim"): score += 3
    if source.startswith("RNZ Kultur") and any(w in s for w in ["mannheim", "heidelberg", "ludwigshafen"]): score += 3
    return score

def parse_feed(source, url, default_category):
    req = urllib.request.Request(url, headers={"User-Agent": "Mannheim-am-Morgen/1.0 (+https://github.com/)","Accept":"application/rss+xml, application/atom+xml, application/xml, text/xml"})
    with urllib.request.urlopen(req, timeout=25) as response:
        raw = response.read()
    root = ET.fromstring(raw)
    items = [el for el in root.iter() if el.tag.split("}")[-1] in ("item", "entry")]
    results = []
    for item in items:
        title = clean(text_of(item, ["title"]))
        link = get_link(item)
        summary = clean(text_of(item, ["description", "summary", "encoded", "content"]))
        date_raw = text_of(item, ["pubDate", "published", "updated", "date"])
        dt = local_date(date_raw)
        if not title or not link:
            continue
        if dt and dt < datetime.now(BERLIN) - timedelta(days=5):
            continue
        cat = category_for(title, summary, default_category)
        ident = hashlib.sha1(link.encode("utf-8")).hexdigest()[:14]
        results.append({
            "id": ident, "title": title[:240], "summary": summary[:520],
            "url": link, "source": source, "category": cat,
            "date": dt.strftime("%d.%m.%Y %H:%M") if dt else "",
            "_date": dt.isoformat() if dt else "",
            "_score": relevance(title, summary, source),
        })
    return results

def main():
    now = datetime.now(BERLIN)
    # The two UTC schedule triggers cover CET/CEST. Skip the earlier trigger
    # in winter and skip the second trigger if today's file is already current.
    if __import__("os").environ.get("GITHUB_EVENT_NAME") == "schedule":
        if now.hour < 8 or (now.hour == 8 and now.minute < 15):
            print("Local time is before the morning publication window; skipping.")
            return
        if OUT.exists():
            try:
                old = json.loads(OUT.read_text(encoding="utf-8"))
                old_dt = datetime.fromisoformat(old.get("generatedAt", ""))
                if old_dt.astimezone(BERLIN).date() == now.date() and old_dt.astimezone(BERLIN).hour >= 8:
                    print("Today's news file already exists; skipping duplicate run.")
                    return
            except Exception:
                pass

    all_items, errors = [], []
    for source, url, default in FEEDS:
        try:
            entries = parse_feed(source, url, default)
            all_items.extend(entries)
            print(f"{source}: {len(entries)} entries")
        except Exception as exc:
            errors.append(f"{source}: {type(exc).__name__}: {exc}")
            print(errors[-1])

    # De-duplicate and rank recent, locally relevant items.
    unique = {}
    for item in all_items:
        if item["url"] not in unique:
            unique[item["url"]] = item
    items = list(unique.values())
    items.sort(key=lambda x: (x["_score"], x["_date"]), reverse=True)
    items = items[:5]
    for item in items:
        item.pop("_date", None)
        item.pop("_score", None)

    payload = {
        "generatedAt": now.isoformat(),
        "stories": items,
        "sourceStatus": {"checked": len(FEEDS), "errors": errors},
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {len(items)} stories to {OUT}")

if __name__ == "__main__":
    main()
