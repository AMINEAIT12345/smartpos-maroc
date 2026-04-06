"""
generate_images.py  —  SmartPOS Maroc
Auto-generates professional product images using PIL.
Run once:  python generate_images.py
"""
import os, math
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT_DIR = os.path.join(os.path.dirname(__file__), "images", "products")
os.makedirs(OUT_DIR, exist_ok=True)

IMG_W, IMG_H = 300, 220

# Category gradient palettes  [top_color, bottom_color]
CAT_COLORS = {
    "BOISSONS CHAUDES": ("#4a1a05", "#8b3a0f"),
    "BOISSONS FROIDS":  ("#051a4a", "#0f3a8b"),
    "PETIT DEJ":        ("#3a2800", "#8b6300"),
    "LES JUS":          ("#003a10", "#0a7a28"),
}

PRODUCTS = [
    # name,                  emoji,  category
    ("Café Crème",           "☕",   "BOISSONS CHAUDES"),
    ("Café Allongé",         "☕",   "BOISSONS CHAUDES"),
    ("Café Capsule",         "☕",   "BOISSONS CHAUDES"),
    ("Capotchino",           "☕",   "BOISSONS CHAUDES"),
    ("Café Chocolaté",       "🍫",   "BOISSONS CHAUDES"),
    ("Lait Vervien",         "🍵",   "BOISSONS CHAUDES"),
    ("Lait Nescafé",         "🥛",   "BOISSONS CHAUDES"),
    ("Thé Noir",             "🍵",   "BOISSONS CHAUDES"),
    ("Lait Lipton",          "🍵",   "BOISSONS CHAUDES"),
    ("Eau Minérale",         "💧",   "BOISSONS FROIDS"),
    ("Eau Grande",           "💧",   "BOISSONS FROIDS"),
    ("Coca Cola",            "🥤",   "BOISSONS FROIDS"),
    ("Pepsi",                "🥤",   "BOISSONS FROIDS"),
    ("Sprite",               "🥤",   "BOISSONS FROIDS"),
    ("Fanta",                "🥤",   "BOISSONS FROIDS"),
    ("Schweppes",            "🥤",   "BOISSONS FROIDS"),
    ("Hawai",                "🧃",   "BOISSONS FROIDS"),
    ("Petit dej Complet",    "🍳",   "PETIT DEJ"),
    ("Petit dej Khli3",      "🥚",   "PETIT DEJ"),
    ("Petit dej Beldi",      "🫓",   "PETIT DEJ"),
    ("Biscuits",             "🍪",   "PETIT DEJ"),
    ("1/5 Pain",             "🍞",   "PETIT DEJ"),
    ("1/5 GM",               "🥐",   "PETIT DEJ"),
    ("Croissant",            "🥐",   "PETIT DEJ"),
    ("Pain Toast",           "🍞",   "PETIT DEJ"),
    ("Jus Orange",           "🍊",   "LES JUS"),
    ("Jus Pomme",            "🍎",   "LES JUS"),
    ("Jus Ananas",           "🍍",   "LES JUS"),
    ("Jus Avocat",           "🥑",   "LES JUS"),
    ("Jus Fraise",           "🍓",   "LES JUS"),
    ("Jus Mangue",           "🥭",   "LES JUS"),
    ("Jus Citron",           "🍋",   "LES JUS"),
    ("Smoothie Mix",         "🥤",   "LES JUS"),
]


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))


def lerp_color(c1, c2, t):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def make_gradient(w, h, top_hex, bot_hex):
    c1, c2 = hex_to_rgb(top_hex), hex_to_rgb(bot_hex)
    img = Image.new("RGB", (w, h))
    for y in range(h):
        color = lerp_color(c1, c2, y / h)
        for x in range(w):
            img.putpixel((x, y), color)
    return img


def draw_circles(img, accent_hex):
    """Decorative translucent circles for depth."""
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    r, g, b = hex_to_rgb(accent_hex)
    # large faded circle top-left
    draw.ellipse([-40, -40, 160, 160], fill=(r, g, b, 30))
    # small circle bottom-right
    draw.ellipse([200, 140, 360, 300], fill=(r, g, b, 20))
    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")


def draw_shine(img):
    """Subtle top-left diagonal shine."""
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    for i in range(60):
        alpha = int(18 * (1 - i / 60))
        draw.line([(0, i), (i, 0)], fill=(255, 255, 255, alpha), width=1)
    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")


def draw_bottom_bar(img, name, cat_hex):
    """Semi-transparent bottom label with product name."""
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    bar_h = 44
    r, g, b = hex_to_rgb(cat_hex)
    for y in range(img.height - bar_h, img.height):
        alpha = int(200 * ((y - (img.height - bar_h)) / bar_h))
        draw.line([(0, y), (img.width, y)], fill=(0, 0, 0, alpha))
    result = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")

    # text
    draw2 = ImageDraw.Draw(result)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 16)
    except Exception:
        font = ImageFont.load_default()

    # centered text
    bbox = draw2.textbbox((0, 0), name, font=font)
    tw = bbox[2] - bbox[0]
    tx = (img.width - tw) // 2
    ty = img.height - bar_h + 10
    # shadow
    draw2.text((tx + 1, ty + 1), name, font=font, fill=(0, 0, 0, 180))
    draw2.text((tx, ty), name, font=font, fill=(255, 255, 255))
    return result


def draw_emoji_centered(base_img, emoji_char):
    """Draw emoji centered on image using a temp canvas approach."""
    try:
        # Use Segoe UI Emoji font for Windows
        font_path = "C:/Windows/Fonts/seguiemj.ttf"
        font = ImageFont.truetype(font_path, 90)
    except Exception:
        try:
            font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 70)
        except Exception:
            font = ImageFont.load_default()

    draw = ImageDraw.Draw(base_img)
    # measure
    try:
        bbox = draw.textbbox((0, 0), emoji_char, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        tx = (base_img.width  - tw) // 2 - bbox[0]
        ty = (base_img.height - th) // 2 - bbox[1] - 16  # shift up a bit
    except Exception:
        tx, ty = base_img.width // 2 - 40, base_img.height // 2 - 50

    # soft shadow
    shadow = Image.new("RGBA", base_img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.text((tx + 4, ty + 4), emoji_char, font=font, fill=(0, 0, 0, 80))
    shadow = shadow.filter(ImageFilter.GaussianBlur(6))
    base_img = Image.alpha_composite(base_img.convert("RGBA"), shadow).convert("RGB")

    draw = ImageDraw.Draw(base_img)
    draw.text((tx, ty), emoji_char, font=font, fill=(255, 255, 255))
    return base_img


def normalize_name(name):
    result = name.lower()
    replacements = {
        "é": "e", "è": "e", "ê": "e", "ë": "e",
        "à": "a", "â": "a", "ä": "a",
        "ù": "u", "û": "u", "ü": "u",
        "î": "i", "ï": "i",
        "ô": "o", "ö": "o",
        "ç": "c",
        " ": "_", "/": "_", "\\": "_", "'": "",
    }
    for src, dst in replacements.items():
        result = result.replace(src, dst)
    return result


def generate_all():
    accent_map = {
        "BOISSONS CHAUDES": "#e74c3c",
        "BOISSONS FROIDS":  "#3498db",
        "PETIT DEJ":        "#f39c12",
        "LES JUS":          "#2ecc71",
    }
    count = 0
    for name, emoji, cat in PRODUCTS:
        top_c, bot_c = CAT_COLORS.get(cat, ("#1a1a2e", "#2a2a4e"))
        accent = accent_map.get(cat, "#ffffff")

        img = make_gradient(IMG_W, IMG_H, top_c, bot_c)
        img = draw_circles(img, accent)
        img = draw_shine(img)
        img = draw_emoji_centered(img, emoji)
        img = draw_bottom_bar(img, name, accent)

        filename = normalize_name(name) + ".png"
        path = os.path.join(OUT_DIR, filename)
        img.save(path, "PNG", optimize=True)
        count += 1
        print(f"  OK  {filename}")

    print(f"\nDone. {count} images generated in:\n    {OUT_DIR}")


if __name__ == "__main__":
    print("Generating product images...\n")
    generate_all()
