#!/usr/bin/env python3
"""
Create icon files for Tauri application
"""

from PIL import Image, ImageDraw
import os

def create_icon():
    """Create a simple icon with gradient background and checkmark"""

    # Create icons directory
    icons_dir = "src-tauri/icons"
    os.makedirs(icons_dir, exist_ok=True)

    # Icon sizes needed by Tauri
    sizes = [32, 128, 256]

    for size in sizes:
        # Create image with transparent background
        img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        # Draw gradient circle (simplified - single color)
        # Purple color from our theme
        purple = (102, 126, 234, 230)  # #667eea with transparency

        # Draw circle
        margin = size * 0.1
        draw.ellipse(
            [margin, margin, size - margin, size - margin],
            fill=purple,
            outline=(255, 255, 255, 100),
            width=max(1, size // 32)
        )

        # Draw checkmark
        check_color = (255, 255, 255, 255)
        line_width = max(2, size // 16)

        # Checkmark points (scaled to icon size)
        start_x = size * 0.25
        start_y = size * 0.5
        mid_x = size * 0.45
        mid_y = size * 0.65
        end_x = size * 0.75
        end_y = size * 0.35

        # Draw checkmark lines
        draw.line(
            [(start_x, start_y), (mid_x, mid_y)],
            fill=check_color,
            width=line_width
        )
        draw.line(
            [(mid_x, mid_y), (end_x, end_y)],
            fill=check_color,
            width=line_width
        )

        # Save PNG files
        if size == 32:
            img.save(f"{icons_dir}/32x32.png", "PNG")
        elif size == 128:
            img.save(f"{icons_dir}/128x128.png", "PNG")
            # Also save @2x version
            img.save(f"{icons_dir}/128x128@2x.png", "PNG")
        elif size == 256:
            img.save(f"{icons_dir}/icon.png", "PNG")

    # Create ICO file (Windows icon)
    # For ICO, we'll create multiple sizes
    ico_sizes = [(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    ico_images = []

    for width, height in ico_sizes:
        img = Image.new('RGBA', (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        # Draw circle
        purple = (102, 126, 234, 230)
        margin = width * 0.1
        draw.ellipse(
            [margin, margin, width - margin, height - margin],
            fill=purple,
            outline=(255, 255, 255, 100),
            width=max(1, width // 32)
        )

        # Draw checkmark
        check_color = (255, 255, 255, 255)
        line_width = max(1, width // 16)

        start_x = width * 0.25
        start_y = height * 0.5
        mid_x = width * 0.45
        mid_y = height * 0.65
        end_x = width * 0.75
        end_y = height * 0.35

        draw.line(
            [(start_x, start_y), (mid_x, mid_y)],
            fill=check_color,
            width=line_width
        )
        draw.line(
            [(mid_x, mid_y), (end_x, end_y)],
            fill=check_color,
            width=line_width
        )

        ico_images.append(img)

    # Save ICO file
    ico_images[0].save(
        f"{icons_dir}/icon.ico",
        format="ICO",
        sizes=ico_sizes
    )

    # Create ICNS file placeholder (macOS) - just copy largest PNG
    # Note: Proper ICNS creation requires additional tools
    largest = ico_images[-1]
    largest.save(f"{icons_dir}/icon.icns", "PNG")

    print("Icons created successfully!")
    print(f"Created icons in {icons_dir}/")
    print("- icon.ico (Windows)")
    print("- icon.icns (macOS placeholder)")
    print("- 32x32.png")
    print("- 128x128.png")
    print("- 128x128@2x.png")
    print("- icon.png")

if __name__ == "__main__":
    try:
        from PIL import Image, ImageDraw
        create_icon()
    except ImportError:
        print("Pillow not installed. Creating placeholder icons...")
        # Create placeholder files if PIL is not available
        icons_dir = "src-tauri/icons"
        os.makedirs(icons_dir, exist_ok=True)

        # Create empty placeholder files
        placeholder_files = [
            "icon.ico",
            "icon.icns",
            "32x32.png",
            "128x128.png",
            "128x128@2x.png",
            "icon.png"
        ]

        for filename in placeholder_files:
            filepath = os.path.join(icons_dir, filename)
            with open(filepath, 'wb') as f:
                # Write minimal PNG header for PNG files
                if filename.endswith('.png'):
                    # Minimal 1x1 transparent PNG
                    f.write(b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\rIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05\xf2\n\x0e\x00\x00\x00\x00IEND\xaeB`\x82')
                else:
                    # Empty file for ICO/ICNS
                    f.write(b'\x00')

        print("Created placeholder icon files (install Pillow for proper icons)")
        print("Run: pip install Pillow")
        print("Then run this script again to generate proper icons")