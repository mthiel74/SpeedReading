#!/usr/bin/env python3
"""
Generate a demo GIF animation for Speed Reader.
Shows the RSVP reading experience with the red pivot letter.
"""

import subprocess
import sys
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "pillow"])
    from PIL import Image, ImageDraw, ImageFont


def get_pivot_index(word: str) -> int:
    """Calculate the Optimal Recognition Point index."""
    import re
    clean_word = re.sub(r'[^\w]', '', word)
    length = len(clean_word)

    if length <= 1:
        return 0
    elif length <= 5:
        return 1
    elif length <= 9:
        return 2
    elif length <= 13:
        return 3
    else:
        return 4


def create_frame(word: str, width: int, height: int, font, small_font) -> Image.Image:
    """Create a single frame showing one word."""

    # Colors
    bg_color = (0, 0, 0)
    white = (255, 255, 255)
    red = (255, 0, 0)
    gray = (80, 80, 80)

    img = Image.new('RGB', (width, height), bg_color)
    draw = ImageDraw.Draw(img)

    center_x = width // 2
    center_y = height // 2

    # Draw guide lines
    draw.line([(center_x, 0), (center_x, 30)], fill=red, width=2)
    draw.line([(center_x, height - 30), (center_x, height)], fill=red, width=2)

    if word:
        pivot_idx = min(get_pivot_index(word), len(word) - 1)

        left_part = word[:pivot_idx]
        pivot_char = word[pivot_idx]
        right_part = word[pivot_idx + 1:]

        # Measure character width
        char_bbox = draw.textbbox((0, 0), "M", font=font)
        char_width = char_bbox[2] - char_bbox[0]
        half_char = char_width // 2

        # Calculate positions
        left_x = center_x - half_char
        pivot_x = center_x
        right_x = center_x + half_char

        # Draw text parts
        if left_part:
            left_bbox = draw.textbbox((0, 0), left_part, font=font)
            left_width = left_bbox[2] - left_bbox[0]
            draw.text((left_x - left_width, center_y), left_part, font=font, fill=white, anchor="lm")

        draw.text((pivot_x, center_y), pivot_char, font=font, fill=red, anchor="mm")

        if right_part:
            draw.text((right_x, center_y), right_part, font=font, fill=white, anchor="lm")

    # Draw subtle WPM indicator
    draw.text((width - 20, height - 25), "300 WPM", font=small_font, fill=gray, anchor="rm")

    # Draw progress bar
    bar_y = height - 8
    bar_height = 4
    draw.rectangle([(50, bar_y), (width - 50, bar_y + bar_height)], fill=(40, 40, 40))

    return img


def create_demo_gif():
    """Create the demo GIF animation."""

    # Demo text
    demo_text = """Speed reading works by eliminating eye movements called saccades.
    This app presents words one at a time at a fixed point.
    The red letter marks the optimal recognition point.
    Your eye stays still while your brain processes each word.
    With practice you can read much faster!"""

    words = demo_text.split()

    # Image dimensions
    width = 600
    height = 300

    # Load fonts
    font_size = 48
    small_font_size = 14

    try:
        font_paths = [
            "/System/Library/Fonts/Menlo.ttc",
            "/System/Library/Fonts/Monaco.ttf",
            "/Library/Fonts/Courier New Bold.ttf",
            "/System/Library/Fonts/Supplemental/Courier New Bold.ttf",
        ]
        font = None
        for fp in font_paths:
            if Path(fp).exists():
                try:
                    font = ImageFont.truetype(fp, font_size)
                    small_font = ImageFont.truetype(fp, small_font_size)
                    break
                except:
                    continue
        if font is None:
            font = ImageFont.load_default()
            small_font = font
    except:
        font = ImageFont.load_default()
        small_font = font

    frames = []

    # Create frames for each word
    for i, word in enumerate(words):
        frame = create_frame(word, width, height, font, small_font)

        # Update progress bar
        draw = ImageDraw.Draw(frame)
        progress = (i + 1) / len(words)
        bar_y = height - 8
        bar_width = int((width - 100) * progress)
        draw.rectangle([(50, bar_y), (50 + bar_width, bar_y + 4)], fill=(255, 0, 0))

        frames.append(frame)

    # Add a few blank frames at the end
    end_frame = create_frame("", width, height, font, small_font)
    draw = ImageDraw.Draw(end_frame)
    draw.text((width // 2, height // 2), "Try it yourself!", font=font, fill=(255, 255, 255), anchor="mm")
    draw.rectangle([(50, height - 8), (width - 50, height - 4)], fill=(255, 0, 0))

    for _ in range(8):
        frames.append(end_frame)

    # Save as GIF
    # Duration: 200ms per word = 300 WPM
    frames[0].save(
        'demo.gif',
        save_all=True,
        append_images=frames[1:],
        duration=200,
        loop=0,
        optimize=True
    )

    print(f"Created demo.gif ({len(frames)} frames)")
    print(f"Size: {width}x{height}")


if __name__ == "__main__":
    create_demo_gif()
