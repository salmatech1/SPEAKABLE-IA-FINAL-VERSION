import io
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

IMAGES = Path(__file__).resolve().parent.parent / "assets" / "asl"
SIZE = 260
BACKGROUND = (238, 242, 248)
LETTER_MS, PAUSE_MS = 700, 350
OVERLAY = (1280, 200)


@lru_cache(maxsize=26)
def _sign(letter):
    """The ASL picture of a letter, scaled to fit, or None."""
    path = IMAGES / f"{letter.lower()}.png"
    if not (letter.isalpha() and path.exists()):
        return None
    image = Image.open(path).convert("RGBA")
    ratio = (SIZE - 50) / max(image.size)
    return image.resize((round(image.width * ratio), round(image.height * ratio)), Image.LANCZOS)


def hand_picture(letter, shift=0):
    """One letter of the alphabet; a space gives an empty picture."""
    picture = Image.new("RGB", (SIZE, SIZE), BACKGROUND)
    sign = _sign(letter)
    if sign is not None:
        position = ((SIZE - sign.width) // 2 + shift, (SIZE - sign.height) // 2 + 15)
        picture.paste(sign, position, sign)
    return picture


def animation(letters):
    """Animated PNG that fingerspells the letters once, then stays on the last."""
    frames, durations, previous, shift = [], [], None, 0
    for letter in "".join(letters).rstrip():
        # A double letter moves a little so that both are seen.
        shift = 18 - shift if letter == previous else 0
        frames.append(hand_picture(letter, shift))
        durations.append(PAUSE_MS if letter == " " else LETTER_MS)
        previous = letter
    buffer = io.BytesIO()
    frames[0].save(buffer, "PNG", save_all=True, append_images=frames[1:], duration=durations, loop=1)
    return buffer.getvalue()


def overlay(text):
    """Transparent picture with the message on a dark band (up to two lines)."""
    width, height = OVERLAY
    image = Image.new("RGBA", OVERLAY, (0, 0, 0, 0))
    if text.strip():
        draw = ImageDraw.Draw(image)
        for size in range(80, 30, -4):
            font = ImageFont.load_default(size)
            lines, line = [], ""
            for word in text.split():
                candidate = f"{line} {word}".strip()
                if line and draw.textlength(candidate, font=font) > width * 0.92:
                    lines.append(line)
                    line = word
                else:
                    line = candidate
            lines.append(line)
            if len(lines) <= 2:
                break
        lines = lines[-2:]
        band = int(size * 1.25 * len(lines) + size * 0.5)
        draw.rectangle([0, height - band, width, height], fill=(0, 0, 0, 185))
        for index, value in enumerate(lines):
            y = height - band + size * 0.25 + size * 1.25 * (index + 0.5)
            draw.text((width / 2, y), value, fill="white", font=font, anchor="mm")
    buffer = io.BytesIO()
    image.save(buffer, "PNG")
    return buffer.getvalue()
