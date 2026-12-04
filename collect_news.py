
import json
import re
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

FEEDS = {
    "World": "https://feeds.bbci.co.uk/news/world/rss.xml",
    "Africa": "https://feeds.bbci.co.uk/news/world/africa/rss.xml",
    "Technology": "https://feeds.bbci.co.uk/news/technology/rss.xml",
    "Business": "https://feeds.bbci.co.uk/news/business/rss.xml",
    "Sports": "https://feeds.bbci.co.uk/sport/rss.xml",
}

OUTPUT = Path("data/latest_stories.json")


def local_name(tag):
    return tag.split("}")[-1].lower()


def clean(text):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text or "")).strip()


def get_text(element, names):
    for child in element:
        if local_name(child.tag) in names:
            return "".join(child.itertext()).strip()
    return ""


def get_link(element):
    for child in element:
        if local_name(child.tag) == "link":
            return child.attrib.get("href") or (child.text or "").strip()
    return ""


def date_value(value):
    try:
        return parsedate_to_datetime(value).timestamp()
    except Exception:
        return 0


def collect():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    old = []
    if OUTPUT.exists():
        try:
            old = json.loads(OUTPUT.read_text(encoding="utf-8"))
        except Exception:
            old = []

    stories = {item["url"]: item for item in old if item.get("url")}

    for category, url in FEEDS.items():
        try:
            request = Request(
                url,
                headers={"User-Agent": "World360NewsCollector/1.0"}
            )
            with urlopen(request, timeout=20) as response:
                root = ET.fromstring(response.read())

            entries = [
                element for element in root.iter()
                if local_name(element.tag) in ("item", "entry")
            ]

            for entry in entries:
                title = clean(get_text(entry, {"title"}))
                link = get_link(entry)
                published = get_text(
                    entry, {"pubdate", "published", "updated"}
                )

                if not title or not link:
                    continue

                stories[link] = {
                    "title": title,
                    "url": link,
                    "category": category,
                    "source": "BBC",
                    "published": published,
                    "timestamp": date_value(published),
                }

            print(f"Collected: {category}")

        except Exception as error:
            print(f"Feed unavailable ({category}): {error}")

    ordered = sorted(
        stories.values(),
        key=lambda item: item.get("timestamp", 0),
        reverse=True
    )[:100]

    OUTPUT.write_text(
        json.dumps(ordered, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    print(f"World360 saved {len(ordered)} stories.")


if __name__ == "__main__":
    collect()
