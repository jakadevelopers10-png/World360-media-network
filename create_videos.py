
import re
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

ROOT = Path(__file__).parent
SCRIPTS = ROOT / "output" / "video_scripts"
GRAPHICS = ROOT / "output" / "news_graphics"
VIDEOS = ROOT / "output" / "videos"

WIDTH = 1080
HEIGHT = 1920

VIDEOS.mkdir(parents=True, exist_ok=True)


def get_font(size, bold=True):
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in paths:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            pass
    return ImageFont.load_default()


def wrap_text(draw, text, font, max_width):
    words = text.split()
    lines = []
    current = ""

    for word in words:
        test = f"{current} {word}".strip()
        if draw.textbbox((0, 0), test, font=font)[2] <= max_width:
            current = test
        else:
            if current:
                lines.append(current)
            current = word

    if current:
        lines.append(current)

    return lines


def extract_content(path):
    text = path.read_text(encoding="utf-8")

    headline_match = re.search(
        r"HEADLINE:\s*(.+)", text, re.IGNORECASE
    )
    headline = headline_match.group(1).strip() if headline_match else path.stem

    narration = []

    sections = re.findall(
        r"NARRATION:\s*(.*?)(?=\n[A-Z][A-Z _-]+:\s*|\Z)",
        text,
        flags=re.IGNORECASE | re.DOTALL,
    )

    for section in sections:
        narration.extend(re.findall(r'"([^"]+)"', section))

    narration = " ".join(narration).strip()

    if not narration:
        narration = headline

    return headline, narration


def make_cover(headline, graphic, destination):
    if graphic.exists():
        original = Image.open(graphic).convert("RGB")
        background = ImageOps.fit(
            original, (WIDTH, HEIGHT), method=Image.Resampling.LANCZOS
        )
        background = background.filter(ImageFilter.GaussianBlur(5))
        background = ImageEnhance.Brightness(background).enhance(0.42)
    else:
        background = Image.new("RGB", (WIDTH, HEIGHT), (12, 20, 35))

    draw = ImageDraw.Draw(background, "RGBA")

    # Dark overlay for readable text
    draw.rectangle(
        (0, 0, WIDTH, HEIGHT),
        fill=(4, 10, 22, 115)
    )

    small_font = get_font(38)
    headline_font = get_font(78)

    draw.text(
        (75, 130),
        "WORLD360  |  NEWS",
        font=small_font,
        fill=(255, 255, 255, 255)
    )

    lines = wrap_text(draw, headline, headline_font, 900)
    y = 610

    for line in lines[:6]:
        draw.text(
            (75, y),
            line,
            font=headline_font,
            fill=(255, 255, 255, 255),
            stroke_width=2,
            stroke_fill=(0, 0, 0, 180)
        )
        y += 105

    draw.rounded_rectangle(
        (75, 1450, 1005, 1600),
        radius=25,
        fill=(15, 95, 180, 220)
    )

    draw.text(
        (110, 1495),
        "STAY INFORMED. SEE THE WORLD DIFFERENTLY.",
        font=get_font(29),
        fill="white"
    )

    draw.text(
        (75, 1790),
        "AUTOMATED DRAFT • VERIFY BEFORE PUBLISHING",
        font=get_font(25),
        fill=(255, 220, 150, 255)
    )

    background.save(destination, quality=95)


def create_video(script):
    headline, narration = extract_content(script)

    stem = script.stem
    graphic = GRAPHICS / f"{stem}.png"

    cover = VIDEOS / f"{stem}_cover.jpg"
    audio = VIDEOS / f"{stem}_voice.wav"
    output = VIDEOS / f"{stem}.mp4"

    make_cover(headline, graphic, cover)

    # Generate narration with the free espeak-ng voice engine
    subprocess.run(
        ["espeak-ng", "-s", "145", "-w", str(audio), narration],
        check=True
    )

    # Render vertical MP4 video
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-loop", "1",
            "-i", str(cover),
            "-i", str(audio),
            "-c:v", "libx264",
            "-tune", "stillimage",
            "-c:a", "aac",
            "-b:a", "128k",
            "-pix_fmt", "yuv420p",
            "-vf", "scale=1080:1920",
            "-shortest",
            "-movflags", "+faststart",
            str(output)
        ],
        check=True
    )

    print(f"Created video: {output}")


def main():
    scripts = sorted(SCRIPTS.glob("*.txt"))

    if not scripts:
        print("No video scripts found.")
        return

    for script in scripts:
        try:
            create_video(script)
        except Exception as error:
            print(f"Could not process {script.name}: {error}")

    print("World360 video generation finished.")


if __name__ == "__main__":
    from PIL import ImageOps
    main()
