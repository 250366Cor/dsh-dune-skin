#!/usr/bin/env python3
"""Generate the original sandworm banner used in the sidebar brand area.

The image is built entirely from procedural shapes; it uses no input images and
is dedicated to the public domain under CC0 1.0 Universal together with the
other original illustrations of this skin.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.interpolate import PchipInterpolator

SEED = 20261223
W, H = 1800, 300
SS = 2
WW, HH = W * SS, H * SS
RNG = np.random.default_rng(SEED)

# Mouth geometry in final-image pixels (kept inside the cover-crop safe area).
MOUTH_X, MOUTH_Y, MOUTH_R = 0.42, 0.52, 95.0


def rgb(value: str) -> np.ndarray:
    value = value.lstrip("#")
    return np.array([int(value[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64) / 255.0


def clip01(value: np.ndarray) -> np.ndarray:
    return np.clip(value, 0.0, 1.0)


def over(base: np.ndarray, color: np.ndarray, alpha: np.ndarray) -> np.ndarray:
    a = alpha[..., None] if alpha.ndim == 2 else alpha
    return base * (1.0 - a) + color * a


def screen(base: np.ndarray, light: np.ndarray, alpha: float | np.ndarray = 1.0) -> np.ndarray:
    add = clip01(light)
    a = np.asarray(alpha, dtype=np.float64)
    add = add * (a[..., None] if a.ndim > 0 else float(a))
    return 1.0 - (1.0 - clip01(base)) * (1.0 - clip01(add))


def vgrad(stops: list[tuple[float, str]]) -> np.ndarray:
    ys = np.linspace(0.0, 1.0, HH)
    positions = np.array([s[0] for s in stops], dtype=np.float64)
    colors = np.stack([rgb(s[1]) for s in stops])
    lines = np.empty((HH, 3), dtype=np.float64)
    for channel in range(3):
        lines[:, channel] = np.interp(ys, positions, colors[:, channel])
    return np.broadcast_to(lines[:, None, :], (HH, WW, 3)).copy()


def boundary(points: list[tuple[float, float]]):
    xs = np.array([p[0] for p in points], dtype=np.float64)
    ys = np.array([p[1] for p in points], dtype=np.float64)
    curve = PchipInterpolator(xs, ys)

    def f(x: np.ndarray) -> np.ndarray:
        return curve(np.clip(x, 0.0, 1.0))

    return f


def top_mask(fn, soft: float = 0.0) -> np.ndarray:
    xs = np.linspace(0.0, 1.0, WW)
    ys = fn(xs)
    canvas = Image.new("L", (WW, HH), 0)
    draw = ImageDraw.Draw(canvas)
    points = [(float(x * WW), float(y * HH)) for x, y in zip(xs, ys)]
    points.extend([(WW, HH), (0, HH)])
    draw.polygon(points, fill=255)
    if soft > 0:
        canvas = canvas.filter(ImageFilter.GaussianBlur(soft))
    return np.asarray(canvas, dtype=np.float64) / 255.0


def line_mask(fn, width: float, soft: float = 0.0) -> np.ndarray:
    xs = np.linspace(0.0, 1.0, WW // 2 + 1)
    ys = fn(xs)
    canvas = Image.new("L", (WW, HH), 0)
    draw = ImageDraw.Draw(canvas)
    points = [(float(x * WW), float(y * HH)) for x, y in zip(xs, ys)]
    draw.line(points, fill=255, width=max(1, int(width)), joint="curve")
    if soft > 0:
        canvas = canvas.filter(ImageFilter.GaussianBlur(soft))
    return np.asarray(canvas, dtype=np.float64) / 255.0


def cubic(p0: np.ndarray, p1: np.ndarray, p2: np.ndarray, p3: np.ndarray, t: np.ndarray) -> np.ndarray:
    u = 1.0 - t
    return (u ** 3)[:, None] * p0 + (3 * u * u * t)[:, None] * p1 + (3 * u * t * t)[:, None] * p2 + (t ** 3)[:, None] * p3


def worm_geometry():
    p0 = np.array([0.44 * WW, 0.52 * HH])
    p1 = np.array([0.59 * WW, 0.27 * HH])
    p2 = np.array([0.72 * WW, 0.64 * HH])
    p3 = np.array([0.97 * WW, 0.81 * HH])
    t = np.linspace(0.0, 1.0, 360)
    points = cubic(p0, p1, p2, p3, t)
    tangent = cubic(p0, p1, p2, p3, np.clip(t + 0.001, 0, 1)) - cubic(p0, p1, p2, p3, np.clip(t - 0.001, 0, 1))
    tangent = tangent / (np.linalg.norm(tangent, axis=1, keepdims=True) + 1e-9)
    normal = np.stack([-tangent[:, 1], tangent[:, 0]], axis=1)
    radius = (85.0 - 53.0 * t ** 0.9) * SS
    return points, tangent, normal, radius


def ribbon_polygon(points: np.ndarray, normal: np.ndarray, radius: np.ndarray, offset: float = 0.0, width_scale: float = 1.0, shift: np.ndarray | None = None) -> list[tuple[float, float]]:
    centers = points + (normal * (radius * offset)[:, None] if shift is None else shift)
    half = radius * width_scale
    left = centers + normal * half[:, None]
    right = centers - normal * half[:, None]
    return [tuple(p) for p in np.concatenate([left, right[::-1]], axis=0)]


def draw_worm(base: Image.Image) -> Image.Image:
    overlay = Image.new("RGBA", (WW, HH), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    points, tangent, normal, radius = worm_geometry()

    # Continuous dark tube.
    draw.polygon(ribbon_polygon(points, normal, radius), fill=(39, 13, 7, 255))

    # Cylindrical shading toward the low sun on the left: thin longitudinal
    # strips cover the tube without the ladder-like look of flat bands.
    light_dir = np.array([-0.55, -0.83])
    light_dir = light_dir / np.linalg.norm(light_dir)
    light_normals = light_dir[None, :] - (tangent @ light_dir)[:, None] * tangent
    lengths = np.linalg.norm(light_normals, axis=1, keepdims=True)
    light_normals = np.where(lengths > 1e-6, light_normals / (lengths + 1e-9), normal)

    def strip(offset: float, half: float, color: tuple[int, int, int, int]) -> None:
        centers = points + light_normals * (radius * offset)[:, None]
        half_width = radius * half
        left = centers + normal * half_width[:, None]
        right = centers - normal * half_width[:, None]
        draw.polygon([tuple(p) for p in np.concatenate([left, right[::-1]], axis=0)], fill=color)

    dark_tube = np.array([37, 13, 7], dtype=np.float64)
    light_tube = np.array([166, 81, 36], dtype=np.float64)
    for offset in np.linspace(-0.88, 0.88, 15):
        t = (offset + 1.0) * 0.5
        color = dark_tube + (light_tube - dark_tube) * (t ** 1.35)
        strip(float(offset), 0.098, tuple(int(c) for c in color) + (255,))
    # Soft edge shadows for roundness.
    strip(-0.90, 0.10, (14, 4, 2, 180))
    strip(0.91, 0.075, (196, 108, 52, 130))

    # Ring the tube with slightly bowed segment ridges.
    for t in np.linspace(0.055, 0.95, 20):
        idx = int(t * (len(points) - 1))
        center = points[idx]
        n = normal[idx]
        tangent_dir = tangent[idx]
        r = radius[idx]
        start = center + n * r * 0.94
        end = center - n * r * 0.94
        mid = center - tangent_dir * r * 0.24
        s = np.linspace(0.0, 1.0, 22)[:, None]
        curve = ((1 - s) ** 2) * start + (2 * (1 - s) * s) * mid + (s ** 2) * end
        draw.line([tuple(p) for p in curve], fill=(19, 5, 2, 210), width=9, joint="curve")
        # A narrow sunlit lip on the ridge adds depth without forming a lattice.
        highlight = curve + n * (r * 0.035)
        draw.line([tuple(p) for p in highlight], fill=(150, 66, 30, 55), width=3, joint="curve")

    # Mouth.
    cx, cy, R = MOUTH_X * WW, MOUTH_Y * HH, MOUTH_R * SS
    # A soft dark halo makes the maw read against the sky and the body.
    halo = Image.new("RGBA", (WW, HH), (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    hd.ellipse([cx - R * 1.17, cy - R * 1.17, cx + R * 1.17, cy + R * 1.17], fill=(12, 3, 2, 120))
    halo = halo.filter(ImageFilter.GaussianBlur(14 * SS))
    overlay = Image.alpha_composite(halo, overlay)
    draw = ImageDraw.Draw(overlay)

    def ellipse(radius_scale: float, fill):
        r = R * radius_scale
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill)

    ellipse(1.00, (43, 14, 7, 255))
    ellipse(0.94, (130, 60, 28, 255))
    ellipse(0.86, (79, 30, 13, 255))
    ellipse(0.79, (17, 4, 3, 255))
    ellipse(0.68, (30, 7, 5, 255))
    ellipse(0.57, (12, 2, 2, 255))

    # Lips ridges and sun-facing highlight.
    for scale, color, width in [
        (0.985, (60, 20, 10, 150), 3),
        (0.905, (205, 125, 65, 115), 4),
        (0.84, (112, 45, 20, 135), 3),
        (0.805, (36, 10, 5, 150), 3),
    ]:
        r = R * scale
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color, width=width * SS)
    r = R * 0.95
    draw.arc([cx - r, cy - r, cx + r, cy + r], start=176, end=292, fill=(235, 164, 95, 170), width=5 * SS)
    draw.arc([cx - r, cy - r, cx + r, cy + r], start=18, end=120, fill=(20, 5, 3, 145), width=6 * SS)

    # Teeth: two staggered rings of broad triangles pointing into the throat.
    teeth = 18
    for row, (base_scale, tip_scale, phase, dark) in enumerate([
        (0.67, 0.40, 0.5, True),
        (0.80, 0.50, 0.0, False),
    ]):
        base_r = R * base_scale
        tip_r = R * tip_scale
        for i in range(teeth):
            angle = 2.0 * np.pi * (i + phase) / teeth + 0.10
            half = (2.0 * np.pi / teeth) * 0.43
            tip_variation = 1.0 - 0.035 * (0.5 + 0.5 * np.sin(i * 2.7 + row))
            p1 = (cx + np.cos(angle - half) * base_r, cy + np.sin(angle - half) * base_r)
            p2 = (cx + np.cos(angle + half) * base_r, cy + np.sin(angle + half) * base_r)
            p3 = (cx + np.cos(angle) * tip_r * tip_variation, cy + np.sin(angle) * tip_r * tip_variation)
            if dark:
                fill = (168, 130, 84, 255) if i % 2 == 0 else (150, 112, 70, 255)
            else:
                fill = (241, 214, 162, 255) if i % 2 == 0 else (213, 181, 128, 255)
            draw.polygon([p1, p2, p3], fill=fill, outline=(68, 25, 10, 190))
            draw.line([p1, p2], fill=(80, 30, 12, 200), width=2 * SS)

    return Image.alpha_composite(base.convert("RGBA"), overlay)


def render() -> Image.Image:
    global RNG
    RNG = np.random.default_rng(SEED)
    yy, xx = np.mgrid[0:HH, 0:WW].astype(np.float64)
    X = xx / WW
    Y = yy / HH

    scene = vgrad([
        (0.00, "#4f1408"),
        (0.22, "#7b240d"),
        (0.42, "#b34a16"),
        (0.56, "#da7222"),
        (0.66, "#ef9135"),
        (0.78, "#f6ae54"),
        (1.00, "#e18a37"),
    ])
    right = clip01((X - 0.30) / 0.70)
    scene *= (1.0 - 0.12 * right)[..., None]

    # Low sun and its long, warm glow.
    sx, sy = 0.120 * WW, 0.300 * HH
    dx = xx - sx
    dy = yy - sy
    distance = np.sqrt(dx * dx + dy * dy)
    glow = 0.90 * np.exp(-(distance / (0.13 * HH)) ** 2)
    glow += 0.32 * np.exp(-(distance / (0.38 * HH)) ** 2)
    glow += 0.12 * np.exp(-((dx / (0.35 * HH)) ** 2 + (dy / (0.075 * HH)) ** 2))
    scene = screen(scene, np.array([1.0, 0.73, 0.40]), clip01(glow) * 0.82)
    disc = clip01((0.105 * HH - distance) / (2.0 * SS) + 0.5)
    radial = clip01(distance / (0.105 * HH))
    sun_color = rgb("#fff0c7") * (1.0 - radial[..., None]) + rgb("#ffc979") * radial[..., None]
    scene = over(scene, sun_color, disc * 0.98)

    # Far dunes.
    far = boundary([(0.0, 0.670), (0.18, 0.645), (0.38, 0.665), (0.58, 0.640), (0.78, 0.660), (1.0, 0.645)])
    mask = top_mask(far, soft=5 * SS)
    t = clip01((Y - far(X)) / 0.16)[..., None]
    color = rgb("#d9853a") * (1.0 - t) + rgb("#aa5523") * t
    scene = over(scene, color, mask * 0.94)

    # Intermediate dune with a crest left of the worm.
    mid = boundary([(0.0, 0.750), (0.16, 0.705), (0.32, 0.735), (0.50, 0.700), (0.68, 0.735), (0.84, 0.700), (1.0, 0.725)])
    mask = top_mask(mid, soft=3 * SS)
    t = clip01((Y - mid(X)) / 0.18)[..., None]
    color = rgb("#c66c2b") * (1.0 - t) + rgb("#8c3d16") * t
    scene = over(scene, color, mask * 0.96)

    base = Image.fromarray((clip01(scene) * 255 + 0.5).astype(np.uint8), "RGB")
    base = draw_worm(base)
    scene = np.asarray(base.convert("RGB"), dtype=np.float64) / 255.0

    # The worm's tail disappears behind a foreground dune.
    foreground = boundary([
        (0.0, 0.880), (0.15, 0.845), (0.30, 0.865), (0.42, 0.905),
        (0.55, 0.865), (0.68, 0.790), (0.80, 0.700), (0.90, 0.645),
        (0.97, 0.645), (1.0, 0.700),
    ])
    mask = top_mask(foreground, soft=2 * SS)
    t = clip01((Y - foreground(X)) / 0.25)[..., None]
    color = rgb("#531a0b") * (1.0 - t) + rgb("#160402") * t
    light = np.exp(-((X - 0.23) / 0.26) ** 2)
    color = color + light[..., None] * np.array([0.09, 0.035, 0.008])
    scene = over(scene, clip01(color), mask * 0.995)

    # Warm rim light on the dune crest.
    rim = line_mask(foreground, width=7 * SS, soft=4 * SS)
    intensity = np.exp(-((X - 0.16) / 0.28) ** 2)
    scene = screen(scene, np.array([1.0, 0.62, 0.30]), rim * intensity * 0.75)

    # Dust clouds and grains around the emergence point.
    dust = Image.new("RGBA", (WW, HH), (0, 0, 0, 0))
    dd = ImageDraw.Draw(dust)
    for cx, cy, rx, ry, alpha in [
        (0.57, 0.86, 0.060, 0.075, 60),
        (0.73, 0.84, 0.085, 0.080, 48),
        (0.88, 0.79, 0.060, 0.055, 40),
        (0.36, 0.86, 0.045, 0.045, 38),
    ]:
        dd.ellipse([(cx - rx) * WW, (cy - ry) * HH, (cx + rx) * WW, (cy + ry) * HH], fill=(244, 185, 112, alpha))
    dust = dust.filter(ImageFilter.GaussianBlur(16 * SS))
    scene = over(scene, np.asarray(dust, dtype=np.float64)[..., :3] / 255.0, np.asarray(dust, dtype=np.float64)[..., 3] / 255.0)
    # Fine sand particles.
    particles = Image.new("RGBA", (WW, HH), (0, 0, 0, 0))
    pd = ImageDraw.Draw(particles)
    for _ in range(95):
        x = RNG.uniform(0.28, 0.98) * WW
        y = RNG.uniform(0.70, 0.96) * HH
        r = RNG.uniform(0.6, 2.2) * SS
        alpha = int(RNG.uniform(40, 150))
        pd.ellipse([x - r, y - r, x + r, y + r], fill=(248, 210, 150, alpha))
    scene = over(scene, np.asarray(particles, dtype=np.float64)[..., :3] / 255.0, np.asarray(particles, dtype=np.float64)[..., 3] / 255.0)

    # A final soft light wash and light grain.
    glow = np.exp(-(((X - 0.16) / 0.34) ** 2 + ((Y - 0.40) / 0.28) ** 2))
    scene = screen(scene, np.array([1.0, 0.62, 0.30]), glow * 0.11)
    scene = clip01(scene + RNG.normal(0.0, 0.0030, size=(HH, WW, 1)))

    image = Image.fromarray((scene * 255.0 + 0.5).astype(np.uint8), "RGB")
    return image.resize((W, H), Image.LANCZOS)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=Path(__file__).resolve().parent.parent / "assets")
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    image = render()
    path = args.out_dir / "sandworm-banner.webp"
    image.save(path, "WEBP", quality=88, method=6)
    print(f"wrote {path} ({image.width}x{image.height}, {path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
