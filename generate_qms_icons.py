"""
Generate high-resolution professional aviation QMS icon for UUDS Aero DWC.
Produces multi-resolution ICO, Web App Manifest icons, and Favicons.
"""
import math
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

def create_qms_icon(size=512):
    # Create image with transparent background (RGBA)
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Scale factor relative to 512
    s = size / 512.0

    # 1. Outer rounded squircle background
    margin = int(20 * s)
    radius = int(105 * s)
    box = [margin, margin, size - margin, size - margin]

    # Draw gradient background by drawing concentric / stacked rounded rectangles
    # Dark navy to rich royal blue
    for i in range(margin, margin + int(140 * s)):
        ratio = (i - margin) / (140 * s)
        r = int(6 + ratio * (15 - 6))
        g = int(35 + ratio * (85 - 35))
        b = int(85 + ratio * (180 - 85))

    # Base rounded rect with deep navy-blue
    # We can create a vertical linear gradient inside the rounded rect
    gradient_img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    grad_draw = ImageDraw.Draw(gradient_img)

    for y in range(margin, size - margin):
        t = (y - margin) / float(size - 2 * margin)
        # Deep aviation gradient: Top=#0c54a3, Middle=#073c80, Bottom=#031a3d
        if t < 0.5:
            local_t = t / 0.5
            r = int(12 * (1 - local_t) + 7 * local_t)
            g = int(84 * (1 - local_t) + 60 * local_t)
            b = int(165 * (1 - local_t) + 130 * local_t)
        else:
            local_t = (t - 0.5) / 0.5
            r = int(7 * (1 - local_t) + 3 * local_t)
            g = int(60 * (1 - local_t) + 26 * local_t)
            b = int(130 * (1 - local_t) + 65 * local_t)
        grad_draw.line([(margin, y), (size - margin, y)], fill=(r, g, b, 255))

    # Mask for rounded rectangle squircle
    mask = Image.new("L", (size, size), 0)
    mask_draw = ImageDraw.Draw(mask)
    mask_draw.rounded_rectangle(box, radius=radius, fill=255)

    # Composite gradient with mask
    img.paste(gradient_img, (0, 0), mask)

    # 2. Outer border ring (Cyan / Ice-blue aerospace glow)
    border_width = max(2, int(7 * s))
    draw.rounded_rectangle(box, radius=radius, outline=(56, 189, 248, 230), width=border_width)

    # Subtle inner border ring
    inner_box = [margin + border_width + 2, margin + border_width + 2, size - margin - border_width - 2, size - margin - border_width - 2]
    draw.rounded_rectangle(inner_box, radius=max(2, radius - border_width), outline=(255, 255, 255, 75), width=max(1, int(2 * s)))

    # 3. Aeronautical Wings & Flight Arc
    center_x = size // 2
    arc_y = int(155 * s)

    # Upper stylized aerodynamic wing arc (Left & Right)
    wing_pts_left = [
        (center_x, int(138 * s)),
        (int(165 * s), int(160 * s)),
        (int(75 * s), int(210 * s)),
        (int(150 * s), int(195 * s)),
        (center_x, int(175 * s)),
    ]
    draw.polygon(wing_pts_left, fill=(45, 212, 255, 210))

    wing_pts_right = [
        (center_x, int(138 * s)),
        (int(347 * s), int(160 * s)),
        (int(437 * s), int(210 * s)),
        (int(362 * s), int(195 * s)),
        (center_x, int(175 * s)),
    ]
    draw.polygon(wing_pts_right, fill=(45, 212, 255, 210))

    # Center Jet / Supersonic delta motif
    delta_pts = [
        (center_x, int(112 * s)),
        (int(center_x - 30 * s), int(172 * s)),
        (center_x, int(158 * s)),
        (int(center_x + 30 * s), int(172 * s)),
    ]
    draw.polygon(delta_pts, fill=(255, 255, 255, 255))

    # 4. Central Quality Shield with Golden/Cyan Accent
    shield_top = int(185 * s)
    shield_bottom = int(375 * s)
    shield_w = int(145 * s)

    shield_pts = [
        (center_x - shield_w, shield_top),
        (center_x + shield_w, shield_top),
        (center_x + shield_w, int(285 * s)),
        (center_x, shield_bottom),
        (center_x - shield_w, int(285 * s)),
    ]
    # Subtle dark shield backdrop for contrast
    draw.polygon(shield_pts, fill=(4, 25, 58, 220), outline=(255, 255, 255, 180))

    # 5. Bold "QMS" Text inside shield
    # Try system fonts: Arial Black, Segoe UI Bold, or default
    font_bold = None
    font_sub = None
    font_paths = [
        "C:/Windows/Fonts/ariblk.ttf",       # Arial Black
        "C:/Windows/Fonts/seguiemb.ttf",     # Segoe UI Semibold
        "C:/Windows/Fonts/segoeuib.ttf",     # Segoe UI Bold
        "C:/Windows/Fonts/arialbd.ttf",      # Arial Bold
    ]
    for fp in font_paths:
        if Path(fp).exists():
            try:
                font_bold = ImageFont.truetype(fp, int(98 * s))
                font_sub = ImageFont.truetype(fp, int(28 * s))
                break
            except Exception:
                continue

    if font_bold is None:
        font_bold = ImageFont.load_default()
        font_sub = ImageFont.load_default()

    # Draw QMS text centered
    text = "QMS"
    bbox = draw.textbbox((0, 0), text, font=font_bold)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    tx = (size - tw) // 2
    ty = int(212 * s)

    # Soft drop shadow for QMS
    draw.text((tx + int(3 * s), ty + int(4 * s)), text, font=font_bold, fill=(2, 12, 28, 220))
    # Crisp white text with slight cyan highlight
    draw.text((tx, ty), text, font=font_bold, fill=(255, 255, 255, 255))

    # Quality Checkmark under QMS
    check_pts = [
        (int(center_x - 38 * s), int(310 * s)),
        (int(center_x - 10 * s), int(338 * s)),
        (int(center_x + 42 * s), int(278 * s)),
        (int(center_x + 32 * s), int(274 * s)),
        (int(center_x - 10 * s), int(324 * s)),
        (int(center_x - 28 * s), int(304 * s)),
    ]
    draw.polygon(check_pts, fill=(52, 211, 153, 255))  # Emerald/mint green checkmark

    # 6. Bottom Ribbon / Badge "UUDS AERO"
    ribbon_y = int(398 * s)
    ribbon_h = int(48 * s)
    ribbon_box = [int(95 * s), ribbon_y, size - int(95 * s), ribbon_y + ribbon_h]

    # Gradient/Fill ribbon
    draw.rounded_rectangle(ribbon_box, radius=int(14 * s), fill=(10, 110, 205, 255), outline=(56, 189, 248, 200), width=max(1, int(2 * s)))

    sub_text = "UUDS AERO DWC"
    s_bbox = draw.textbbox((0, 0), sub_text, font=font_sub)
    stw = s_bbox[2] - s_bbox[0]
    sth = s_bbox[3] - s_bbox[1]
    stx = (size - stw) // 2
    sty = ribbon_y + (ribbon_h - sth) // 2 - int(2 * s)

    draw.text((stx + 1, sty + 2), sub_text, font=font_sub, fill=(2, 20, 50, 180))
    draw.text((stx, sty), sub_text, font=font_sub, fill=(255, 255, 255, 255))

    return img

def main():
    print("Generating QMS Icon suite...")
    base_512 = create_qms_icon(512)

    # Destination directories
    dirs = [
        Path("static/img"),
        Path("static"),
        Path("qms_launcher"),
        Path("."),
        Path("C:/Project/UUDS_QMS_Portal/static/img"),
        Path("C:/Project/UUDS_QMS_Portal/static"),
        Path("C:/Project/UUDS_QMS_Portal/qms_launcher"),
        Path("C:/Project/UUDS_QMS_Portal"),
    ]
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)

    # Export PNG sizes
    sizes = [16, 24, 32, 48, 64, 128, 180, 192, 256, 512]
    icon_images = {}
    for sz in sizes:
        if sz == 512:
            resized = base_512
        else:
            resized = base_512.resize((sz, sz), Image.Resampling.LANCZOS)
        icon_images[sz] = resized

        # Save specific standard web files
        for base_dir in [Path("static/img"), Path("C:/Project/UUDS_QMS_Portal/static/img")]:
            resized.save(base_dir / f"qms_icon_{sz}.png")

    # Save favicon.ico (multi-frame ICO with 16, 24, 32, 48, 64, 128, 256)
    ico_sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    ico_targets = [
        Path("static/favicon.ico"),
        Path("favicon.ico"),
        Path("qms_launcher/qms_icon.ico"),
        Path("qms_icon.ico"),
        Path("C:/Project/UUDS_QMS_Portal/static/favicon.ico"),
        Path("C:/Project/UUDS_QMS_Portal/favicon.ico"),
        Path("C:/Project/UUDS_QMS_Portal/qms_launcher/qms_icon.ico"),
        Path("C:/Project/UUDS_QMS_Portal/qms_icon.ico"),
    ]
    for ico_path in ico_targets:
        base_512.save(ico_path, format="ICO", sizes=ico_sizes)
        print(f"Saved: {ico_path}")

    # Standard apple-touch-icon & android icons
    for base_dir in [Path("static"), Path("C:/Project/UUDS_QMS_Portal/static")]:
        icon_images[180].save(base_dir / "apple-touch-icon.png")
        icon_images[192].save(base_dir / "android-chrome-192x192.png")
        icon_images[512].save(base_dir / "android-chrome-512x512.png")

    print("All icons successfully generated!")

if __name__ == "__main__":
    main()
