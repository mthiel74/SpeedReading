#!/usr/bin/env python3
"""
Generate application icon for Speed Reader.
Creates a modern, minimalist icon with the red pivot letter concept.
"""

import subprocess
import sys
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    print("Installing Pillow...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "pillow"])
    from PIL import Image, ImageDraw, ImageFont


def create_icon():
    """Create the Speed Reader app icon."""

    # Icon sizes needed for macOS
    sizes = [16, 32, 64, 128, 256, 512, 1024]

    # Create the base icon at highest resolution
    size = 1024
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Draw rounded rectangle background (dark)
    margin = int(size * 0.08)
    radius = int(size * 0.18)

    # Background color - dark gray
    bg_color = (30, 30, 30, 255)

    # Draw rounded rectangle
    draw.rounded_rectangle(
        [margin, margin, size - margin, size - margin],
        radius=radius,
        fill=bg_color
    )

    # Draw the "SR" text with red pivot
    # S in white, R with red first letter

    # Try to use a bold system font
    font_size = int(size * 0.45)
    try:
        # Try common macOS fonts
        font_paths = [
            "/System/Library/Fonts/Helvetica.ttc",
            "/System/Library/Fonts/SFNSMono.ttf",
            "/Library/Fonts/Arial Bold.ttf",
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        ]
        font = None
        for fp in font_paths:
            if Path(fp).exists():
                try:
                    font = ImageFont.truetype(fp, font_size)
                    break
                except:
                    continue
        if font is None:
            font = ImageFont.load_default()
    except:
        font = ImageFont.load_default()

    # Colors
    white = (255, 255, 255, 255)
    red = (255, 0, 0, 255)

    # Calculate text position - center the "SR"
    text = "SR"

    # Get text bounding box
    bbox = draw.textbbox((0, 0), text, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]

    # Center position
    x = (size - text_width) // 2
    y = (size - text_height) // 2 - int(size * 0.05)

    # Draw "S" in white
    draw.text((x, y), "S", font=font, fill=white)

    # Get width of "S" to position "R"
    s_bbox = draw.textbbox((0, 0), "S", font=font)
    s_width = s_bbox[2] - s_bbox[0]

    # Draw "R" in red (the pivot letter concept)
    draw.text((x + s_width, y), "R", font=font, fill=red)

    # Add a subtle red underline accent
    line_y = y + text_height + int(size * 0.05)
    line_height = int(size * 0.02)
    center_x = size // 2
    line_width = int(size * 0.3)

    draw.rectangle(
        [center_x - line_width//2, line_y,
         center_x + line_width//2, line_y + line_height],
        fill=red
    )

    # Save PNG versions at different sizes
    png_dir = Path("icon.iconset")
    png_dir.mkdir(exist_ok=True)

    for s in sizes:
        resized = img.resize((s, s), Image.Resampling.LANCZOS)
        resized.save(png_dir / f"icon_{s}x{s}.png")
        # Also save @2x versions for Retina
        if s <= 512:
            resized_2x = img.resize((s * 2, s * 2), Image.Resampling.LANCZOS)
            resized_2x.save(png_dir / f"icon_{s}x{s}@2x.png")

    # Create the .icns file using iconutil (macOS)
    try:
        subprocess.run(
            ["iconutil", "-c", "icns", str(png_dir), "-o", "icon.icns"],
            check=True
        )
        print("Created icon.icns")
    except subprocess.CalledProcessError:
        print("Warning: Could not create .icns file (iconutil failed)")
        print("The PNG icons are available in icon.iconset/")
    except FileNotFoundError:
        print("Warning: iconutil not found (not on macOS?)")
        print("The PNG icons are available in icon.iconset/")

    # Also save a simple PNG for other uses
    img.save("icon.png")
    print("Created icon.png")


if __name__ == "__main__":
    create_icon()
