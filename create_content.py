
import json
import re
from pathlib import Path
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

from PIL import Image, ImageDraw, ImageFont


# ==========================================================
# WORLD360 MEDIA NETWORK — CONTENT GENERATION ENGINE
# Creates social media graphics and YouTube Shorts drafts.
# ==========================================================

ROOT = Path(__file__).resolve().parent

INPUT_FILE = ROOT / "data" / "latest_stories.json"
OUTPUT_DIR = ROOT / "output"

GRAPHICS_DIR = OUTPUT_DIR / "news_graphics"
SCRIPTS_DIR = OUTPUT_DIR / "video_scripts"
INDEX_FILE = OUTPUT_DIR / "content_index.json"

WIDTH = 1080
HEIGHT = 1350

MAX_STORIES = 6
MAX_AGE_DAYS = 7

BG_TOP = (9, 17, 39)
BG_BOTTOM = (20, 39, 76)
WHITE = (255, 255, 255)
BLUE = (91, 177, 255)
MUTED = (185, 201, 222)


# ==========================================================
# FOLDER SETUP
# ==========================================================

def setup_folders():
    GRAPHICS_DIR.mkdir(parents=True, exist_ok=True)
    SCRIPTS_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================================
# FONT MANAGEMENT
# ==========================================================

def load_font(size, bold=False):
    font_name = (
        "DejaVuSans-Bold.ttf"
        if bold
        else "DejaVuSans.ttf"
    )

    font_path = Path(
        "/usr/share/fonts/truetype/dejavu"
    ) / font_name

    try:
        return ImageFont.truetype(str(font_path), size)
    except OSError:
        return ImageFont.load_default()


# ==========================================================
# TEXT HELPERS
# ==========================================================

def safe_slug(text):
    text = re.sub(
        r"[^a-zA-Z0-9]+",
        "-",
        str(text).lower()
    )

    return text.strip("-")[:65] or "world360-story"


def wrap_text(draw, text, font, max_width):
    words = str(text).split()

    lines = []
    current_line = ""

    for word in words:
        candidate = (
            f"{current_line} {word}".strip()
        )

        if draw.textlength(
            candidate,
            font=font
        ) <= max_width:
            current_line = candidate
        else:
            if current_line:
                lines.append(current_line)

            current_line = word

    if current_line:
        lines.append(current_line)

    return lines


def fit_headline(draw, title):
    for size in range(58, 33, -2):
        font = load_font(size, True)

        lines = wrap_text(
            draw,
            title,
            font,
            850
        )

        if len(lines) <= 7:
            return font, lines

    font = load_font(34, True)

    lines = wrap_text(
        draw,
        title,
        font,
        850
    )

    if len(lines) > 8:
        lines = lines[:8]
        lines[-1] = lines[-1].rstrip(" .") + "..."

    return font, lines


# ==========================================================
# DATE VALIDATION
# ==========================================================

def get_timestamp(story):
    raw_timestamp = story.get("timestamp")

    if raw_timestamp not in (None, ""):
        try:
            return float(raw_timestamp)
        except (TypeError, ValueError):
            pass

    published = story.get("published")

    if published:
        try:
            parsed = parsedate_to_datetime(
                str(published)
            )

            if parsed.tzinfo is None:
                parsed = parsed.replace(
                    tzinfo=timezone.utc
                )

            return parsed.timestamp()

        except (TypeError, ValueError, OverflowError):
            pass

    return None


def format_date(timestamp):
    if timestamp is None:
        return "Date unavailable"

    return datetime.fromtimestamp(
        timestamp,
        timezone.utc
    ).strftime("%d %b %Y")


# ==========================================================
# NEWS VALIDATION AND FILTERING
# ==========================================================

def load_stories():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"News file not found: {INPUT_FILE}"
        )

    with INPUT_FILE.open(
        "r",
        encoding="utf-8"
    ) as file:
        stories = json.load(file)

    if not isinstance(stories, list):
        raise ValueError(
            "latest_stories.json must contain a JSON list."
        )

    now = datetime.now(
        timezone.utc
    ).timestamp()

    cutoff = now - (
        MAX_AGE_DAYS * 24 * 60 * 60
    )

    eligible = []
    seen = set()

    for story in stories:

        if not isinstance(story, dict):
            continue

        title = str(
            story.get("title", "")
        ).strip()

        url = str(
            story.get("url", "")
        ).strip()

        if not title or not url:
            continue

        timestamp = get_timestamp(story)

        # Reject stories with invalid or missing dates.
        if timestamp is None:
            continue

        # Reject future-dated stories.
        if timestamp > now:
            continue

        # Reject stories older than seven days.
        if timestamp < cutoff:
            continue

        # Remove duplicates using URL first,
        # then title if a URL is unavailable.
        unique_key = (
            url.lower()
            or title.lower()
        )

        if unique_key in seen:
            continue

        seen.add(unique_key)

        story["_world360_timestamp"] = timestamp

        eligible.append(story)

    eligible.sort(
        key=lambda item: item["_world360_timestamp"],
        reverse=True
    )

    return eligible[:MAX_STORIES]


# ==========================================================
# GRAPHIC GENERATION
# ==========================================================

def create_background():
    image = Image.new(
        "RGB",
        (WIDTH, HEIGHT)
    )

    draw = ImageDraw.Draw(image)

    for y in range(HEIGHT):
        blend = y / HEIGHT

        color = tuple(
            int(
                BG_TOP[i]
                + (BG_BOTTOM[i] - BG_TOP[i]) * blend
            )
            for i in range(3)
        )

        draw.line(
            (0, y, WIDTH, y),
            fill=color
        )

    return image


def create_graphic(story, number):
    title = str(
        story.get("title", "Untitled story")
    )

    category = str(
        story.get("category", "World News")
    ).upper()

    source = str(
        story.get("source", "Unknown source")
    )

    timestamp = story.get(
        "_world360_timestamp"
    )

    image = create_background()
    draw = ImageDraw.Draw(image)

    # Outer border
    draw.rounded_rectangle(
        (40, 40, 1040, 1310),
        radius=35,
        outline=BLUE,
        width=3
    )

    # Brand name
    draw.text(
        (85, 95),
        "WORLD360",
        font=load_font(62, True),
        fill=WHITE
    )

    draw.text(
        (90, 175),
        "GLOBAL NEWS • WORLD PERSPECTIVE",
        font=load_font(22, True),
        fill=BLUE
    )

    # Accent divider
    draw.rounded_rectangle(
        (88, 235, 270, 244),
        radius=4,
        fill=BLUE
    )

    # Category label
    category_font = load_font(25, True)

    category = category[:25]

    category_width = int(
        draw.textlength(
            category,
            font=category_font
        )
    ) + 55

    draw.rounded_rectangle(
        (85, 290, 85 + category_width, 355),
        radius=15,
        fill=(31, 76, 132)
    )

    draw.text(
        (110, 307),
        category,
        font=category_font,
        fill=WHITE
    )

    # Main headline
    headline_font, lines = fit_headline(
        draw,
        title
    )

    y = 440

    for line in lines:
        draw.text(
            (88, y),
            line,
            font=headline_font,
            fill=WHITE
        )

        y += int(
            headline_font.size * 1.4
        )

    # Source information
    draw.line(
        (88, 1090, 990, 1090),
        fill=(75, 111, 165),
        width=3
    )

    draw.text(
        (88, 1120),
        f"SOURCE: {source[:55]}",
        font=load_font(25, True),
        fill=MUTED
    )

    draw.text(
        (88, 1170),
        format_date(timestamp),
        font=load_font(24),
        fill=MUTED
    )

    draw.text(
        (88, 1240),
        "VERIFY THE ORIGINAL REPORT BEFORE SHARING",
        font=load_font(18, True),
        fill=BLUE
    )

    filename = (
        f"{number:02d}-"
        f"{safe_slug(title)}.png"
    )

    image.save(
        GRAPHICS_DIR / filename,
        format="PNG",
        optimize=True
    )

    return filename


# ==========================================================
# YOUTUBE SHORTS SCRIPT GENERATION
# ==========================================================

def create_video_script(story, number):
    title = str(
        story.get("title", "Untitled story")
    )

    category = str(
        story.get("category", "World News")
    )

    source = str(
        story.get("source", "Unknown source")
    )

    url = str(
        story.get("url", "")
    )

    timestamp = story.get(
        "_world360_timestamp"
    )

    script = f"""WORLD360 MEDIA NETWORK
YOUTUBE SHORTS VIDEO SCRIPT

========================================

HEADLINE:
{title}

CATEGORY:
{category}

SOURCE:
{source}

PUBLISHED:
{format_date(timestamp)}

TARGET LENGTH:
30–45 seconds

========================================

SCENE 1 — THE HOOK
0–5 SECONDS

NARRATION:

"Here's a story you need to know about."

ON-SCREEN TEXT:

{title}

========================================

SCENE 2 — THE STORY
5–25 SECONDS

NARRATION:

"{title}"

EDITORIAL CHECK:

Before recording, research the original report
and add verified information covering:

1. What actually happened?
2. Who is involved?
3. Where did it happen?
4. When did it happen?
5. Why does it matter?

Do not invent missing details.

========================================

SCENE 3 — THE ENDING
25–40 SECONDS

NARRATION:

"Stay informed. Follow World360 for more
updates from around the world."

========================================

VIDEO CAPTION:

{title}

SOURCE LINK:

{url}

========================================

EDITORIAL STATUS:

AUTOMATICALLY GENERATED DRAFT.

This script was created from a collected news
headline. It is not a verified news report.

The original source must be checked and
confirmed details added before publication.

WORLD360 — SEE THE WORLD DIFFERENTLY.
"""

    filename = (
        f"{number:02d}-"
        f"{safe_slug(title)}.txt"
    )

    output_file = SCRIPTS_DIR / filename

    output_file.write_text(
        script,
        encoding="utf-8"
    )

    return filename


# ==========================================================
# REMOVE OLD GENERATED FILES
# ==========================================================

def clear_previous_outputs():
    for folder, extension in (
        (GRAPHICS_DIR, ".png"),
        (SCRIPTS_DIR, ".txt")
    ):

        for file in folder.iterdir():

            if file.is_file() and file.suffix.lower() == extension:
                file.unlink()


# ==========================================================
# MAIN CONTENT GENERATION
# ==========================================================

def main():
    print("===================================")
    print(" WORLD360 CONTENT GENERATION ENGINE")
    print("===================================")

    setup_folders()

    stories = load_stories()

    clear_previous_outputs()

    if not stories:
        print("No eligible news stories found.")

        INDEX_FILE.write_text(
            json.dumps([], indent=2),
            encoding="utf-8"
        )

        return

    results = []

    for number, story in enumerate(
        stories,
        start=1
    ):

        print(
            f"Processing story {number}: "
            f"{story.get('title', '')}"
        )

        graphic = create_graphic(
            story,
            number
        )

        script = create_video_script(
            story,
            number
        )

        results.append({
            "title": story.get("title", ""),
            "category": story.get("category", ""),
            "source": story.get("source", ""),
            "published": format_date(
                story.get("_world360_timestamp")
            ),
            "url": story.get("url", ""),
            "graphic": f"news_graphics/{graphic}",
            "video_script": f"video_scripts/{script}"
        })

    INDEX_FILE.write_text(
        json.dumps(
            results,
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    print()
    print("===================================")
    print(" WORLD360 GENERATION SUCCESSFUL")
    print("===================================")

    print(
        f"News graphics created: {len(results)}"
    )

    print(
        f"Video scripts created: {len(results)}"
    )

    print(
        f"Output folder: {OUTPUT_DIR}"
    )


if __name__ == "__main__":
    main()
