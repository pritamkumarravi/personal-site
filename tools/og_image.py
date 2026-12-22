#!/usr/bin/env python3
"""Render the social preview: the homepage headline over its northern lights.

    uv run --locked tools/og_image.py
"""

from io import BytesIO
from math import cos, exp, floor, sin
from pathlib import Path

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont
import yaml

ROOT = Path(__file__).resolve().parent.parent
SERIF = ROOT / "static" / "assets" / "fonts" / "SourceSerif4-Roman.woff2"
OUT = ROOT / "static" / "assets" / "branding" / "og-homepage-v3.png"
W, H = 1200, 630
MARGIN = 80
RAYS = 150
REST = 0.55
PAPER = (17, 20, 27)
INK = (230, 232, 236)
LOW = (143, 221, 185)
MID = (95, 168, 184)
HIGH = (140, 123, 208)


def serif(size: int, weight: int) -> ImageFont.FreeTypeFont:
    font = TTFont(SERIF)
    font.flavor = None  # Pillow reads TTF, not WOFF2
    data = BytesIO()
    font.save(data)
    data.seek(0)
    face = ImageFont.truetype(data, size)
    values = {b"Optical Size": min(60, size), b"Weight": weight}
    face.set_variation_by_axes([values[axis["name"]] for axis in face.get_variation_axes()])
    return face


def wrap(draw, text, font, width):
    lines = [""]
    for word in text.split():
        trial = f"{lines[-1]} {word}".strip()
        if draw.textlength(trial, font=font) > width:
            lines.append(word)
        else:
            lines[-1] = trial
    return lines


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def curtain(t):
    """Colour and strength at height t (0 bottom, 1 top): .ray in main.css."""
    stops = [(0, LOW, 0), (0.07, LOW, 1), (0.32, MID, 1), (0.62, HIGH, 1), (1, HIGH, 0)]
    for (a, c1, s1), (b, c2, s2) in zip(stops, stops[1:]):
        if t <= b:
            k = (t - a) / (b - a)
            return mix(c1, c2, k), s1 + (s2 - s1) * k
    return HIGH, 0


def draw_rays(img, arms, base, height):
    """The same curtain as static/js/policy.js, at rest and edge to edge."""
    total = sum(exp(a["weight"]) for a in arms)
    p = [exp(a["weight"]) / total for a in arms]
    lit = next(i for i, a in enumerate(arms) if a.get("first"))
    per = RAYS / len(p)
    pixels = img.load()
    for px in range(W):
        i = px / W * RAYS
        at = (i + 0.5) / per - 0.5
        a = floor(at)
        t = (at - a) ** 2 * (3 - 2 * (at - a))
        v = p[max(0, a)] * (1 - t) + p[min(len(p) - 1, a + 1)] * t
        x = i / RAYS
        tall = (0.2 + 0.68 * (v / max(p)) ** 0.8) * (0.88 + 0.12 * sin(i * 1.3) * cos(i * 0.47))
        hang = (6 + 3.5 * sin(x * 11) + 2.5 * sin(x * 23 + 1)) / 100
        grain = 0.72 + 0.28 * sin(i * 0.9) * sin(i * 0.37 + 2)
        near = exp(-((at - lit) ** 2) * 2.2)
        strength = grain * (REST + (1 - REST) * near)
        ray = round(height * tall)
        foot = base - round(height * hang)
        for y in range(ray):
            colour, alpha = curtain(y / ray)
            pixels[px, foot - y] = mix(PAPER, colour, alpha * strength)


def main() -> None:
    site = yaml.safe_load((ROOT / "data/site.yaml").read_text(encoding="utf-8"))
    img = Image.new("RGB", (W, H), PAPER)
    draw = ImageDraw.Draw(img)
    draw.text((MARGIN, 64), site["name"], font=serif(34, 600), fill=INK)
    headline = serif(62, 400)
    y = 150
    for line in wrap(draw, site["headline"], headline, 960):
        draw.text((MARGIN, y), line, font=headline, fill=INK)
        y += 80
    draw_rays(img, site["policy"], H - 24, 300)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT, optimize=True)
    print(f"wrote {OUT} ({OUT.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
