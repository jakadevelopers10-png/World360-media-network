
import json
import re
from pathlib import Path
from datetime import datetime, timezone

from PIL import Image, ImageDraw, ImageFont

# WORLD360 CONTENT ENGINE
# Reads collected stories and creates:
# 1. Social media news graphics
# 2. YouTube Shorts script drafts

ROOT = Path(__file__).parent
INPUT_FILE = ROOT / "data" / "latest_stories.json"

GRAPHICS_DIR = ROOT / "output" / "news_graphics"
SCRIPTS_DIR = ROOT / "output" / "video_scripts"

WIDTH = 1080
HEIGHT = 1350
MAX_STORIES = 6

GRAPHICS_DIR.mkdir(parents=True, exist_ok=True)
SCRIPTS_DIR.mkdir(parents=True, exist_ok=True)


def load_font(size, bold=False):
    font_path = (
        "/usr/share/fonts/truetype/dejavu/"
        + ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")
    )

    try:
        return ImageFont.truetype(font_path, size)
    except OSError:
        return ImageFont.load_default()


def safe_slug(text):
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower())
    return text.strip("-")[:65] or "world360-story"


def wrap_text(draw, text, font, max_width):
    words = str(text).split()
    lines = []
    current = ""

    for word in words:
        candidate = f"{current} {word}".strip()

        if draw.textlength(candidate, font=font) <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word

    if current:
        lines.append(current)

    return lines


def get_story_date(story):
    timestamp = story.get("timestamp")

    try:
        if timestamp:
            return datetime.fromtimestamp(
                float(timestamp), timezone.utc
            ).strftime("%d %b %Y")
    except (ValueError, TypeError, OSError):
        pass

    return str(story.get("published", "Date unavailable"))


def create_graphic(story, number):
    title = str(story.get("title", "Untitled story"))
    category = str(story.get("category", "World News")).upper()
    source = str(story.get("source", "Source unavailable"))
    date = get_story_date(story)

    # Dark navy gradient background
    image = Image.new("RGB", (WIDTH, HEIGHT))
    pixels = image.load()

    for y in range(HEIGHT):
        blend = y / HEIGHT
        red = int(10 + 12 * blend)
        green = int(18 + 10 * blend)
        blue = int(42 + 28 * blend)

        for x in range(WIDTH):
            pixels[x, y] = (red, green, blue)

    draw = ImageDraw.Draw(image)

    # Decorative accent
    draw.rounded_rectangle(
        (55, 55, 1025, 1295),
        radius=35,
        outline=(54, 112, 190),
        width=3
    )

    # Brand
    draw.text(
        (85, 95),
        "WORLD360",
        font=load_font(58, True),
        fill=(255, 255, 255)
    )

    draw.text(
        (88, 175),
        "WORLD NEWS • EXPLAINED",
        font=load_font(23, True),
        fill=(105, 190, 255)
    )

    # Category label
    draw.rounded_rectangle(
        (85, 280, 440, 345),
        radius=18,
        fill=(29, 75, 130)
    )

    draw.text(
        (110, 296),
        category[:22],
        font=load_font(27, True),
        fill=(255, 255, 255)
    )

    # Headline
    font = load_font(53, True)
    lines = wrap_text(draw, title, font, 850)

    if len(lines) > 7:
        lines = lines[:7]
        lines[-1] = lines[-1].rstrip(" .") + "..."

    y = 430

    for line in lines:
        draw.text(
            (88, y),
            line,
            font=font,
            fill=(255, 255, 255)
        )
        y += 78

    # Source and date
    draw.line(
        (88, 1080, 990, 1080),
        fill=(75, 105, 150),
        width=3
    )

    draw.text(
        (88, 1110),
        f"SOURCE: {source[:55]}",
        font=load_font(25, True),
        fill=(180, 205, 230)
    )

    draw.text(
        (88, 1160),
        date[:45],
        font=load_font(24),
        fill=(155, 175, 200)
    )

    draw.text(
        (88, 1230),
        "CHECK THE ORIGINAL REPORT BEFORE SHARING",
        font=load_font(19, True),
        fill=(105, 190, 255)
    )

    filename = f"{number:02d}-{safe_slug(title)}.png"
    image.save(GRAPHICS_DIR / filename, quality=95)

    return filename


def create_video_script(story, number):
    title = str(story.get("title", "Untitled story"))
    category = str(story.get("category", "World News"))
    source = str(story.get("source", "Unknown"))
    url = str(story.get("url", ""))
    date = get_story_date(story)

    script = f"""WORLD360 — YOUTUBE SHORTS DRAFT

STORY: {title}
CATEGORY: {category}
SOURCE: {source}
PUBLISHED: {date}

VIDEO LENGTH TARGET: 30–45 seconds

[HOOK — 0–5 seconds]
"Here's a story making headlines in {category.lower()}."

[STORY — 5–25 seconds]
"{title}"

[VERIFICATION REQUIRED]
Read the original source and add 2–3 verified details:
- What happened?
- Who is involved?
- Where and when did it happen?
- Why does it matter?

Do not publish until these details have been checked.

[ENDING — 25–40 seconds]
"We'll keep following this story. Follow World360 for more
updates from around the world."

ON-SCREEN TEXT:
{title}

VIDEO CAPTION:
{title}

SOURCE:
{url}

EDITORIAL NOTE:
This is an automatically generated draft based on a collected
headline. It is not a verified news report. Check the original
source and add confirmed details before recording or publishing.
"""

    filename = f"{number:02d}-{safe_slug(title)}.txt"
    (SCRIPTS_DIR / filename).write_text(script, encoding="utf-8")

    return filename


def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Could not find the news file: {INPUT_FILE}"
        )

    with INPUT_FILE.open("r", encoding="utf-8") as file:
        stories = json.load(file)

    if not isinstance(stories, list):
        raise ValueError("Expected latest_stories.json to contain a list.")

    # Newest stories first
    stories = sorted(
        stories,
        key=lambda item: float(item.get("timestamp") or 0),
        reverse=True
    )

    selected = stories[:MAX_STORIES]

    if not selected:
        print("No stories were found.")
        return

    results = []

    for number, story in enumerate(selected, start=1):
        graphic = create_graphic(story, number)
        script = create_video_script(story, number)

        results.append({
            "title": story.get("title", ""),
            "category": story.get("category", ""),
            "source": story.get("source", ""),
            "url": story.get("url", ""),
            "graphic": graphic,
            "video_script": script
        })

        print(f"Created content for story {number}: {story.get('title', '')}")

    index_file = ROOT / "output" / "content_index.json"
    index_file.parent.mkdir(parents=True, exist_ok=True)

    index_file.write_text(
        json.dumps(results, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    print()
    print("WORLD360 CONTENT GENERATION COMPLETE")
    print(f"Graphics created: {len(results)}")
    print(f"Video scripts created: {len(results)}")
    print("Output folder: output/")


if __name__ == "__main__":
    main()
