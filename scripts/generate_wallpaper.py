#!/usr/bin/env python3
"""Generate the original Dune-inspired wallpaper for the Web UI skin.

The artwork is generated entirely from the procedural shapes and gradients in
this file (no input images, no external assets). The output images and this
generator are dedicated to the public domain under CC0 1.0 Universal.

Usage: python3 scripts/generate_wallpaper.py [--out-dir assets]
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter, gaussian_filter1d

SEED = 20261223
W, H = 2560, 1440
SS = 2  # supersampling factor for the polygon masks

# Shared scene coordinates (normalised 0..1).
SUN_X, SUN_Y = 0.170, 0.365
SUN_R = 0.040 * H
PLANET_X, PLANET_Y = 0.890, 0.300
PLANET_R = 0.180 * H

RNG = np.random.default_rng(SEED)


def rgb(value: str) -> np.ndarray:
    value = value.lstrip("#")
    return np.array([int(value[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64) / 255.0


def clip01(value: np.ndarray) -> np.ndarray:
    return np.clip(value, 0.0, 1.0)


def smoothstep(edge0: float, edge1: float, value: np.ndarray) -> np.ndarray:
    x = clip01((value - edge0) / (edge1 - edge0))
    return x * x * (3.0 - 2.0 * x)


def screen(base: np.ndarray, light: np.ndarray, alpha: float | np.ndarray = 1.0) -> np.ndarray:
    """Screen-blend an RGB light (0..1) over an RGB base, scaled by alpha."""
    add = clip01(light)
    alpha_array = np.asarray(alpha, dtype=np.float64)
    if alpha_array.ndim > 0:
        add = add * alpha_array[..., None]
    else:
        add = add * float(alpha_array)
    return 1.0 - (1.0 - clip01(base)) * (1.0 - clip01(add))


def over(base: np.ndarray, color: np.ndarray, alpha: np.ndarray) -> np.ndarray:
    a = alpha[..., None]
    return base * (1.0 - a) + color * a


def vertical_gradient(stops: list[tuple[float, str]]) -> np.ndarray:
    ys = np.linspace(0.0, 1.0, H)
    positions = np.array([item[0] for item in stops], dtype=np.float64)
    colors = np.stack([rgb(item[1]) for item in stops])
    out = np.empty((H, 3), dtype=np.float64)
    for channel in range(3):
        out[:, channel] = np.interp(ys, positions, colors[:, channel])
    return np.broadcast_to(out[:, None, :], (H, W, 3)).copy()


def smooth_noise(seed: int, sigma: float, sample: int = 4) -> np.ndarray:
    """Low-frequency noise in [-1, 1], generated at 1/sample resolution and upscaled."""
    generator = np.random.default_rng(seed)
    h, w = max(2, H // sample), max(2, W // sample)
    field = generator.normal(size=(h, w)).astype(np.float64)
    field = gaussian_filter(field, sigma / sample, mode="reflect")
    field = field / (np.abs(field).max() + 1e-9)
    image = Image.fromarray(field.astype(np.float32), mode="F")
    image = image.resize((W, H), Image.BICUBIC)
    out = np.asarray(image, dtype=np.float64)
    return np.clip(out, -1.0, 1.0)


def boundary(points: list[tuple[float, float]], jagged: bool = False):
    """Return a function x -> top y for a ridge defined by control points."""
    xs = np.array([item[0] for item in points], dtype=np.float64)
    ys = np.array([item[1] for item in points], dtype=np.float64)
    if jagged:
        def function(xs_in: np.ndarray) -> np.ndarray:
            sampled = np.interp(np.clip(xs_in, 0.0, 1.0), xs, ys)
            sampled = gaussian_filter1d(sampled, 3.0)
            return sampled
        return function
    curve = PchipInterpolator(xs, ys)

    def function(xs_in: np.ndarray) -> np.ndarray:
        return curve(np.clip(xs_in, 0.0, 1.0))

    return function


def top_mask(top_fn, soft: float = 1.0, ss: int = SS) -> np.ndarray:
    """Rasterise the area below a ridge, antialiased through supersampling."""
    width, height = W * ss, H * ss
    xs = np.linspace(0.0, 1.0, width // 2 + 1)
    ys = top_fn(xs)
    canvas = Image.new("L", (width, height), 0)
    draw = ImageDraw.Draw(canvas)
    points = [(float(x * width), float(y * height)) for x, y in zip(xs, ys)]
    points.extend([(width, height), (0, height)])
    draw.polygon(points, fill=255)
    if soft > 0:
        canvas = canvas.filter(ImageFilter.GaussianBlur(soft * ss))
    canvas = canvas.resize((W, H), Image.LANCZOS)
    return np.asarray(canvas, dtype=np.float64) / 255.0


def ridge_mask(top_fn, width: float = 4.0, soft: float = 2.2, ss: int = SS) -> np.ndarray:
    """Soft line mask following a ridge."""
    canvas = Image.new("L", (W * ss, H * ss), 0)
    draw = ImageDraw.Draw(canvas)
    xs = np.linspace(0.0, 1.0, (W * ss) // 2 + 1)
    ys = top_fn(xs)
    points = [(float(x * W * ss), float(y * H * ss)) for x, y in zip(xs, ys)]
    draw.line(points, fill=255, width=max(1, int(width * ss)), joint="curve")
    canvas = canvas.filter(ImageFilter.GaussianBlur(soft * ss))
    canvas = canvas.resize((W, H), Image.LANCZOS)
    return np.asarray(canvas, dtype=np.float64) / 255.0


def stars_layer() -> np.ndarray:
    """A few faint stars in the upper sky, as an RGBA overlay."""
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    for _ in range(170):
        x = RNG.uniform(0.0, 1.0) * W
        y = RNG.uniform(0.0, 0.58) * H
        fade = clip01(np.array(1.0 - y / (0.58 * H)))
        radius = float(RNG.choice([0.7, 0.9, 1.2, 1.7], p=[0.4, 0.3, 0.2, 0.1]))
        alpha = int(255 * (0.10 + 0.42 * fade * RNG.uniform(0.2, 1.0)))
        if alpha <= 2:
            continue
        draw.ellipse([x - radius, y - radius, x + radius, y + radius], fill=(255, 238, 205, alpha))
    return np.asarray(overlay, dtype=np.float64) / 255.0


def planet_colors(band: np.ndarray, nx: np.ndarray, ny: np.ndarray, nz: np.ndarray) -> np.ndarray:
    stops = np.array([0.0, 0.28, 0.55, 0.80, 1.0])
    palette = np.stack([
        rgb("#5b2117"),
        rgb("#923f25"),
        rgb("#ca7c48"),
        rgb("#eab57d"),
        rgb("#ffd9a6"),
    ])
    base = np.empty(band.shape + (3,), dtype=np.float64)
    for channel in range(3):
        base[..., channel] = np.interp(band, stops, palette[:, channel])

    light = np.array([-0.70, 0.20, 0.68])
    light = light / np.linalg.norm(light)
    ndotl = clip01(nx * light[0] + ny * light[1] + nz * light[2])
    lit = 0.20 + 0.80 * ndotl ** 0.82
    shadow = rgb("#2c151d")
    color = base * lit[..., None] + shadow * ((1.0 - ndotl) ** 1.6)[..., None] * 0.22

    # Thin bright atmospheric rim on the sun-lit limb.
    rim = clip01(1.0 - nz) ** 3 * clip01(ndotl * 2.2)
    color = color + np.array([1.0, 0.80, 0.55]) * rim[..., None] * 0.80
    return clip01(color)


def render_planet(scene: np.ndarray, yy: np.ndarray, xx: np.ndarray) -> None:
    cx, cy = PLANET_X * W, PLANET_Y * H
    nx = (xx - cx) / PLANET_R
    ny = (yy - cy) / PLANET_R
    r2 = nx * nx + ny * ny
    r = np.sqrt(np.clip(r2, 0.0, None))
    inside = r2 < 1.0
    nz = np.sqrt(np.clip(1.0 - r2, 0.0, None))

    # A tilted latitude coordinate with a gentle swirl warp.
    tilt = np.deg2rad(-14.0)
    latitude = ny * np.cos(tilt) + nx * np.sin(tilt)
    latitude += 0.055 * np.sin(nx * 3.1 + ny * 5.2) + 0.032 * np.sin(nx * 8.0 - ny * 2.7)
    band = 0.5 + 0.22 * np.sin(7.3 * latitude + 0.4)
    band += 0.13 * np.sin(14.1 * latitude + 1.7)
    band += 0.075 * np.sin(27.0 * latitude + 0.2)
    band += 0.05 * np.sin(3.8 * latitude + 2.2)
    band += 0.04 * np.sin(nx * 10.5 + ny * 6.0 + 0.7) * np.cos(ny * 4.0)
    band = clip01(0.5 + (clip01(band) - 0.5) * 1.12)
    # A couple of narrow bright belts for definition.
    band = clip01(band + 0.05 * np.exp(-((latitude - 0.22) / 0.055) ** 2) + 0.035 * np.exp(-((latitude + 0.38) / 0.045) ** 2))

    color = planet_colors(band, nx, ny, nz)

    # Broad, soft atmosphere glow, stronger on the sun-facing limb.
    safe_r = np.maximum(r, 1e-5)
    direction_lit = clip01((-(nx / safe_r) * 0.72) + ((ny / safe_r) * 0.20) + 0.42)
    halo = np.exp(-((r - 1.075) / 0.115) ** 2) * (0.10 + 0.13 * direction_lit)
    halo_color = halo[..., None] * np.array([1.0, 0.68, 0.38])
    scene[:] = screen(scene, halo_color, 1.0)

    # Slight veil from the lower atmosphere / horizon dust.
    veil = smoothstep(0.62, 1.02, np.sqrt(((xx - cx) / (PLANET_R * 1.2)) ** 2 + ((yy - (cy + PLANET_R * 0.55)) / (PLANET_R * 0.55)) ** 2))
    alpha = clip01((1.0 - r) * PLANET_R / 1.4 + 0.5) * 0.97
    alpha *= 0.78 + 0.22 * (1.0 - veil)
    scene[:] = over(scene, color, alpha * inside * 0.96)


def render_sun(scene: np.ndarray, yy: np.ndarray, xx: np.ndarray) -> None:
    sx, sy = SUN_X * W, SUN_Y * H
    dx = xx - sx
    dy = yy - sy
    distance = np.sqrt(dx * dx + dy * dy)

    # Broad warmth, then an elongated horizon glow.
    glow = 0.94 * np.exp(-(distance / (0.130 * H)) ** 2)
    glow += 0.32 * np.exp(-(distance / (0.340 * H)) ** 2)
    glow += 0.10 * np.exp(-(distance / (0.720 * H)) ** 2)
    glow += 0.24 * np.exp(-((dx / (0.310 * H)) ** 2 + (dy / (0.065 * H)) ** 2))
    glow = clip01(glow)
    scene[:] = screen(scene, np.array([1.0, 0.74, 0.42]), glow * 0.82)

    # The disc itself, with a soft limb.
    disc = clip01((SUN_R - distance) / 2.2 + 0.5)
    radial = clip01(distance / SUN_R)
    sun_color = rgb("#fff2cd") * (1.0 - radial[..., None]) + rgb("#ffd18a") * radial[..., None]
    scene[:] = over(scene, sun_color, disc * 0.985)


def mountain_mask() -> np.ndarray:
    left = boundary([
        (0.00, 0.548), (0.06, 0.535), (0.12, 0.548), (0.18, 0.520),
        (0.23, 0.538), (0.28, 0.528), (0.36, 0.553), (0.46, 0.535),
    ], jagged=True)
    right = boundary([
        (0.70, 0.545), (0.78, 0.520), (0.84, 0.532), (0.90, 0.505),
        (0.95, 0.520), (1.00, 0.512),
    ], jagged=True)

    def top(xs: np.ndarray) -> np.ndarray:
        out = np.full_like(xs, 1.02)
        left_part = left(xs)
        right_part = right(xs)
        out = np.where(xs <= 0.46, left_part, out)
        out = np.where(xs >= 0.70, right_part, out)
        return out

    return top_mask(top, soft=1.8, ss=2)


def render_dunes(scene: np.ndarray, xx: np.ndarray, yy: np.ndarray, noise_low: np.ndarray, noise_mid: np.ndarray) -> None:
    X = xx / W
    Y = yy / H
    sun_dx = X - SUN_X
    sun_dy = Y - SUN_Y
    sun_distance = np.sqrt(sun_dx * sun_dx + sun_dy * sun_dy)
    sun_light = np.exp(-(sun_distance / 0.55) ** 2)

    # Distant, hazy dunes.
    far_ridge = boundary([
        (0.0, 0.575), (0.20, 0.558), (0.38, 0.572), (0.55, 0.550),
        (0.72, 0.565), (0.86, 0.548), (1.0, 0.575),
    ])
    mask = top_mask(far_ridge, soft=2.4)
    top_color, bottom_color = rgb("#e19a54"), rgb("#ad5a26")
    t = clip01((Y - far_ridge(X)) / 0.18)[..., None]
    color = top_color * (1.0 - t) + bottom_color * t
    color = color * (1.0 + 0.04 * noise_low[..., None])
    color = screen(color, np.array([0.95, 0.60, 0.30]), 0.10 + 0.08 * sun_light)
    scene[:] = over(scene, color, mask * 0.96)

    # Warm atmospheric band over the far distance.
    haze_band = np.exp(-((Y - 0.555) / 0.055) ** 2) * 0.16
    scene[:] = screen(scene, np.array([0.96, 0.64, 0.34]), haze_band)

    # A mid-distance dune with a softer, broad ridge.
    mid_ridge = boundary([
        (0.0, 0.590), (0.16, 0.558), (0.31, 0.545), (0.45, 0.560),
        (0.58, 0.585), (0.73, 0.560), (0.86, 0.585), (1.0, 0.600),
    ])
    mask = top_mask(mid_ridge, soft=1.6)
    top_color, bottom_color = rgb("#d9863e"), rgb("#9e461c")
    t = clip01((Y - mid_ridge(X)) / 0.26)[..., None]
    color = top_color * (1.0 - t) + bottom_color * t
    facets = 0.5 + 0.5 * np.sin(2.0 * np.pi * (X * 0.85 - Y * 0.55) + 0.9)
    color = color * (0.92 + 0.13 * facets[..., None])
    color = color * (1.0 + 0.05 * noise_low[..., None] + 0.02 * noise_mid[..., None])
    color = color + sun_light[..., None] * np.array([0.10, 0.045, 0.010])
    scene[:] = over(scene, clip01(color), mask * 0.98)

    # The bright main dune, lit by the low sun and rising to the right.
    bright_ridge = boundary([
        (0.50, 0.600), (0.63, 0.585), (0.74, 0.560), (0.82, 0.525),
        (0.88, 0.500), (0.94, 0.512), (1.00, 0.535),
    ])
    mask = top_mask(bright_ridge, soft=1.3)
    top_color, bottom_color = rgb("#f4ad55"), rgb("#b34d1a")
    t = clip01((Y - bright_ridge(X)) / 0.30)[..., None]
    color = top_color * (1.0 - t) + bottom_color * t
    facets = 0.5 + 0.5 * np.sin(2.0 * np.pi * (X * 1.05 - Y * 0.62) + 2.1)
    color = color * (0.90 + 0.17 * facets[..., None])
    color = color * (1.0 + 0.055 * noise_low[..., None] + 0.022 * noise_mid[..., None])
    color = color + sun_light[..., None] * np.array([0.15, 0.07, 0.018])

    # A second, lower bright dune peeking out on the right adds depth.
    lower_ridge = boundary([
        (0.60, 0.660), (0.72, 0.630), (0.82, 0.600), (0.92, 0.580), (1.0, 0.600),
    ])
    lower_mask = top_mask(lower_ridge, soft=1.2)
    t2 = clip01((Y - lower_ridge(X)) / 0.20)[..., None]
    lower_color = rgb("#e08a39") * (1.0 - t2) + rgb("#8d3a15") * t2
    lower_color = lower_color * (1.0 + 0.05 * noise_low[..., None])
    lower_color = lower_color + sun_light[..., None] * np.array([0.08, 0.03, 0.008])
    scene[:] = over(scene, clip01(lower_color), lower_mask * 0.95)
    scene[:] = over(scene, clip01(color), mask * 0.99)

    # A soft highlight along the sun-facing crest.
    rim = ridge_mask(bright_ridge, width=4.2, soft=3.0)
    rim_light = np.exp(-((X - SUN_X) / 0.30) ** 2) * 0.85 + 0.15
    scene[:] = screen(scene, np.array([1.0, 0.79, 0.46]), rim * rim_light * 0.62)

    # The dark foreground dune: a deep umber silhouette with a lit edge.
    foreground_ridge = boundary([
        (0.00, 0.620), (0.10, 0.575), (0.20, 0.525), (0.30, 0.460),
        (0.36, 0.415), (0.40, 0.395), (0.44, 0.400), (0.50, 0.430),
        (0.58, 0.470), (0.66, 0.510), (0.74, 0.555), (0.82, 0.605),
        (0.90, 0.645), (1.00, 0.680),
    ])
    mask = top_mask(foreground_ridge, soft=1.0)
    t = clip01((Y - foreground_ridge(X)) / 0.26)[..., None]
    dark_top, dark_bottom = rgb("#4c160a"), rgb("#110302")
    color = dark_top * (1.0 - t) + dark_bottom * t
    color = color * (0.92 + 0.16 * facets[..., None])
    color = color * (1.0 + 0.04 * noise_low[..., None])
    color = color + sun_light[..., None] * np.array([0.055, 0.022, 0.006])
    scene[:] = over(scene, clip01(color), mask * 0.995)

    # Bright rim light on the dark dune's crest, concentrated near the sun.
    rim = ridge_mask(foreground_ridge, width=5.0, soft=3.4)
    rim_light = np.exp(-((X - (SUN_X + 0.02)) / 0.22) ** 2)
    scene[:] = screen(scene, np.array([1.0, 0.60, 0.28]), rim * rim_light * 0.85)
    scene[:] = screen(scene, np.array([0.85, 0.38, 0.15]), rim * (1.0 - rim_light) * 0.28)

    # Soft light scatter over the lower-left sand.
    scatter = np.exp(-((sun_distance) / 0.34) ** 2) * 0.12
    scene[:] = screen(scene, np.array([1.0, 0.62, 0.30]), scatter)


def add_figure(scene: np.ndarray) -> None:
    """A small generic cloaked traveller on the foreground crest."""
    # Recompute the foreground ridge to anchor the figure exactly on it.
    foreground_ridge = boundary([
        (0.00, 0.620), (0.10, 0.575), (0.20, 0.525), (0.30, 0.460),
        (0.36, 0.415), (0.40, 0.395), (0.44, 0.400), (0.50, 0.430),
        (0.58, 0.470), (0.66, 0.510), (0.74, 0.555), (0.82, 0.605),
        (0.90, 0.645), (1.00, 0.680),
    ])
    fx = 0.438
    base_x = fx * W
    base_y = float(foreground_ridge(np.array([fx]))[0]) * H
    height = 0.052 * H
    width = height * 0.46

    ss = 4
    patch_w, patch_h = int(width * 2.4 * ss), int(height * 1.5 * ss)
    canvas = Image.new("RGBA", (patch_w, patch_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    # Local coordinates, with feet at the bottom centre.
    ox, oy = patch_w * 0.50, patch_h - height * 0.25 * ss
    h, w = height * ss, width * ss
    dark = (20, 6, 3, 255)
    rim = (125, 45, 16, 150)

    # Cloak and torso.
    draw.polygon([
        (ox - w * 0.16, oy - h * 0.66),
        (ox + w * 0.09, oy - h * 0.66),
        (ox + w * 0.40, oy),
        (ox - w * 0.44, oy),
    ], fill=dark)
    # Wind-swept cloak edge.
    draw.polygon([
        (ox - w * 0.22, oy - h * 0.62),
        (ox - w * 0.60, oy - h * 0.26),
        (ox - w * 0.42, oy - h * 0.08),
        (ox - w * 0.12, oy - h * 0.34),
    ], fill=dark)
    # Hood and head.
    draw.ellipse([ox - w * 0.21, oy - h * 0.92, ox + w * 0.17, oy - h * 0.62], fill=dark)
    draw.polygon([
        (ox - w * 0.26, oy - h * 0.66),
        (ox + w * 0.20, oy - h * 0.66),
        (ox + w * 0.12, oy - h * 0.80),
        (ox - w * 0.16, oy - h * 0.80),
    ], fill=dark)
    # A thin staff to the right.
    draw.line([(ox + w * 0.27, oy - h * 0.05), (ox + w * 0.31, oy - h * 0.86)], fill=dark, width=max(1, int(0.035 * w)))
    # Warm rim on the sun-facing side.
    draw.line([(ox - w * 0.20, oy - h * 0.80), (ox - w * 0.26, oy - h * 0.60),
               (ox - w * 0.38, oy - h * 0.20)], fill=rim, width=max(1, int(0.025 * w)))

    canvas = canvas.resize((patch_w // ss, patch_h // ss), Image.LANCZOS)
    patch = np.asarray(canvas, dtype=np.float64) / 255.0
    px0 = int(base_x - patch_w / ss * 0.50)
    py0 = int(base_y - patch_h / ss * 0.75)
    ph, pw = patch.shape[:2]
    x0, y0 = max(0, px0), max(0, py0)
    x1, y1 = min(W, px0 + pw), min(H, py0 + ph)
    if x1 <= x0 or y1 <= y0:
        return
    sub = patch[y0 - py0:y1 - py0, x0 - px0:x1 - px0]
    region = scene[y0:y1, x0:x1]
    scene[y0:y1, x0:x1] = region * (1.0 - sub[..., 3:4]) + sub[..., :3] * sub[..., 3:4]


def render() -> np.ndarray:
    global RNG
    RNG = np.random.default_rng(SEED)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)

    scene = vertical_gradient([
        (0.00, "#4c1208"),
        (0.16, "#711f0c"),
        (0.30, "#a33b12"),
        (0.42, "#cd601b"),
        (0.51, "#e9852a"),
        (0.58, "#f4a13e"),
        (0.68, "#f6ae53"),
        (1.00, "#f8b96a"),
    ])

    # The warm light pools around the sun on the left; keep the right sky smoky
    # so the planet reads against it.
    right = smoothstep(0.32, 1.0, xx / W)
    scene *= (1.0 - 0.22 * right)[..., None]

    # Stars are behind everything else in the sky.
    stars = stars_layer()
    scene[:] = over(scene, stars[..., :3], stars[..., 3])

    render_planet(scene, yy, xx)
    render_sun(scene, yy, xx)

    # Distant mountains.
    mountains = mountain_mask()
    mountain_color = vertical_gradient([(0.48, "#c86b2e"), (0.56, "#9f461b"), (1.0, "#8a3815")])
    mountain_color = screen(mountain_color, np.array([0.9, 0.52, 0.25]), 0.10)
    scene[:] = over(scene, mountain_color, mountains * 0.72)

    noise_low = smooth_noise(SEED + 11, 110.0)
    noise_mid = smooth_noise(SEED + 23, 28.0)
    render_dunes(scene, xx, yy, noise_low, noise_mid)
    add_figure(scene)

    # A final breath of light and a gentle vignette.
    X, Y = xx / W, yy / H
    warm_glow = np.exp(-(((X - SUN_X) / 0.42) ** 2 + ((Y - SUN_Y) / 0.30) ** 2))
    scene[:] = screen(scene, np.array([1.0, 0.66, 0.34]), warm_glow * 0.10)
    vignette = 1.0 - 0.16 * clip01(np.sqrt(((X - 0.48) / 0.58) ** 2 + ((Y - 0.45) / 0.62) ** 2) - 0.45) / 0.55
    scene *= vignette[..., None]
    grain = RNG.normal(0.0, 0.0032, size=(H, W, 1))
    scene = clip01(scene + grain)
    return scene


def day_grade(scene: np.ndarray) -> np.ndarray:
    """A warm sunrise variant that keeps the amber tones of the master."""
    warm_light = rgb("#ffd5a0")
    day = scene * 0.82 + warm_light * 0.18
    day = (day - 0.5) * 0.96 + 0.5
    day = day * 1.02
    mean = day.mean(axis=2, keepdims=True)
    day = mean + (day - mean) * 0.98
    return clip01(day)


def save_webp(arr: np.ndarray, path: Path, size: tuple[int, int] | None = None, quality: int = 84) -> None:
    image = Image.fromarray((clip01(arr) * 255.0 + 0.5).astype(np.uint8), "RGB")
    if size is not None:
        image = image.resize(size, Image.LANCZOS)
    image.save(path, "WEBP", quality=quality, method=6)
    print(f"wrote {path} ({image.width}x{image.height}, {path.stat().st_size} bytes)")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=Path(__file__).resolve().parent.parent / "assets")
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    scene = render()
    save_webp(scene, args.out_dir / "arrakis-wallpaper.webp", quality=88)
    save_webp(scene, args.out_dir / "arrakis-dusk.webp", size=(1920, 1080), quality=82)
    save_webp(day_grade(scene), args.out_dir / "arrakis-day.webp", size=(1920, 1080), quality=82)


if __name__ == "__main__":
    main()
