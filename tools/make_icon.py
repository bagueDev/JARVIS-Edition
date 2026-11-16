"""Erzeugt das Jarvis-App-Icon (PNG) in static/. Aufruf: python tools/make_icon.py
Benötigt nur Pillow. Voll-Icon mit Schriftzug + reine Ring-Variante für kleine Größen."""
import math
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static")
S = 2048                      # Arbeitsgröße (wird heruntergerechnet)
CYAN = (0, 214, 255)
CYAN_SOFT = (120, 230, 255)
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def background(size):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    grad = Image.new("RGBA", (size, size))
    px = grad.load()
    for y in range(size):
        for x in range(size):
            d = math.hypot(x - size * 0.5, y - size * 0.38) / (size * 0.75)
            d = min(d, 1.0)
            px[x, y] = (int(16 - 10 * d), int(32 - 22 * d), int(52 - 38 * d), 255)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size - 1, size - 1), radius=int(size * 0.225), fill=255)
    img.paste(grad, (0, 0), mask)
    return img, mask


def ring_layer(size, cx, cy, r):
    """Arc-Reaktor: Außenring (segmentiert), Mittelring, Dreiecks-Kern, Leuchtpunkt."""
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    w = max(2, int(r * 0.075))

    def arc_ring(radius, width, segs, gap_deg, color, start=-90):
        step = 360 / segs
        for i in range(segs):
            a0 = start + i * step + gap_deg / 2
            a1 = start + (i + 1) * step - gap_deg / 2
            d.arc((cx - radius, cy - radius, cx + radius, cy + radius), a0, a1, fill=color, width=width)

    arc_ring(r, w, 8, 9, CYAN + (255,))
    arc_ring(r * 0.78, int(w * 0.55), 1, 0, CYAN_SOFT + (200,))
    arc_ring(r * 0.62, w, 3, 22, CYAN + (255,), start=-60)
    # Dreieckskern
    tri_r = r * 0.34
    pts = [(cx + tri_r * math.cos(math.radians(a)), cy + tri_r * math.sin(math.radians(a))) for a in (-90, 30, 150)]
    d.polygon(pts, outline=CYAN_SOFT + (255,), width=max(2, int(w * 0.55)))
    # Kern
    cr = r * 0.13
    d.ellipse((cx - cr, cy - cr, cx + cr, cy + cr), fill=(235, 252, 255, 255))
    return layer


def glow(layer, radius):
    return layer.filter(ImageFilter.GaussianBlur(radius))


def text_centered(draw, cx, y, text, font, fill, spacing):
    widths = [draw.textlength(ch, font=font) for ch in text]
    total = sum(widths) + spacing * (len(text) - 1)
    x = cx - total / 2
    for ch, wd in zip(text, widths):
        draw.text((x, y), ch, font=font, fill=fill)
        x += wd + spacing


def build(full=True):
    img, mask = background(S)
    cx = S // 2
    if full:
        cy, r = int(S * 0.37), int(S * 0.245)
    else:
        cy, r = S // 2, int(S * 0.33)
    ring = ring_layer(S, cx, cy, r)
    img = Image.alpha_composite(img, glow(ring, S * 0.02))
    img = Image.alpha_composite(img, glow(ring, S * 0.006))
    img = Image.alpha_composite(img, ring)
    if full:
        d = ImageDraw.Draw(img)
        f1 = ImageFont.truetype(FONT_BOLD, int(S * 0.115))
        text_centered(d, cx, int(S * 0.665), "JARVIS", f1, (232, 248, 255, 255), int(S * 0.016))
        f2 = ImageFont.truetype(FONT_REG, int(S * 0.04))
        text_centered(d, cx, int(S * 0.835), "by bagueDev", f2, (110, 150, 175, 255), int(S * 0.004))
    out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    return out


def save(img, name, size):
    img.resize((size, size), Image.LANCZOS).save(os.path.join(OUT, name), optimize=True)


if __name__ == "__main__":
    full, mark = build(True), build(False)
    save(full, "icon-512.png", 512)
    save(full, "icon-192.png", 192)
    save(full, "apple-touch-icon.png", 180)
    save(mark, "favicon-32.png", 32)
    save(mark, "favicon-64.png", 64)
    print("Icons geschrieben nach", OUT)
