#!/usr/bin/env python3
"""Seamless 12 s loop for the greetings hero (northern lights + disco ball glints).

Usage: python3 tools/hero_aurora_loop.py --render       # full 2000x1116 mp4
       python3 tools/hero_aurora_loop.py --preview      # quick contact sheets in .tmp/
"""
import argparse, math, os, random, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'greetings/img/hero-aurora.jpg'
T = 12.0           # loop length (seconds)
FPS = 30
W0, H0 = 2000, 1116
TAU = 2 * math.pi


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def resize_f(arr, w, h):
    return np.asarray(Image.fromarray(arr.astype(np.float32), mode='F').resize((w, h), Image.BILINEAR))


def srgb_add(im, layer):
    """Screen blend layer over image (both float 0..1)."""
    return 1.0 - (1.0 - im) * (1.0 - layer)


# ----------------------------------------------------------------------------
# Base image & static masks
# ----------------------------------------------------------------------------
src_img = Image.open(SRC).convert('RGB')
base_full = np.asarray(src_img, dtype=np.float32) / 255.0

# Aurora masks, computed at 1000 x 558 (soft light can live at half res)
AW, AH = 1000, 558
base_low = np.asarray(src_img.resize((AW, AH), Image.LANCZOS), dtype=np.float32) / 255.0
lr, lg, lb = base_low[..., 0], base_low[..., 1], base_low[..., 2]
ly, lx = np.mgrid[0:AH, 0:AW].astype(np.float32)
U = lx / (AW - 1)
V = ly / (AH - 1)
green_dom = np.clip((lg - lr) * 2.6, 0, 1) * np.clip((lg - 0.78 * lb) * 2.2, 0, 1)
vy = smoothstep(0.018, 0.080, V) * (1.0 - smoothstep(0.27, 0.385, V))
AUR_MASK = np.clip(green_dom * 2.6, 0, 1) * vy
# soften the mask edges slightly so no hard boundary can pulse
AUR_MASK = np.asarray(Image.fromarray((AUR_MASK * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(2.2)), dtype=np.float32) / 255.0
# Top sky (violet/blue upper area) weight for a faint top shimmer
TOPMASK = np.exp(-((V - 0.075) / 0.065) ** 2) * smoothstep(0.0, 0.04, V)
AUR_MASK = np.clip(AUR_MASK, 0, 1)

# Disco ball geometry (original 2000 x 1116 pixels)
BALL_CX, BALL_CY, BALL_R = 978.0, 978.0, 130.5
by, bx = np.mgrid[0:H0, 0:W0].astype(np.float32)
br = np.sqrt((bx - BALL_CX) ** 2 + (by - BALL_CY) ** 2)
ball_soft = np.clip((BALL_R - 6 - br) / 8.0, 0, 1)       # 0 outside, 1 inside
base_lum = 0.2126 * base_full[..., 0] + 0.7152 * base_full[..., 1] + 0.0722 * base_full[..., 2]
tile_bright = np.clip((base_lum - 0.42) / 0.28, 0, 1) * ball_soft

# Glint points inside the ball (prefer existing bright mirror tiles)
rng = random.Random(20261219)
ys, xs = np.where((br < BALL_R * 0.90) & (base_lum > 0.34))
if len(xs) > 0:
    pick = rng.sample(range(len(xs)), min(56, len(xs)))
    ball_glints = []
    for k, idx in enumerate(pick):
        x = float(xs[idx]) + rng.uniform(-3, 3)
        y = float(ys[idx]) + rng.uniform(-3, 3)
        major = (k < 8)
        size = rng.uniform(17, 26) if major else rng.uniform(7.0, 14.5)
        amp = rng.uniform(0.80, 1.00) if major else rng.uniform(0.45, 0.74)
        c = rng.random()
        if c < 0.68:
            col = (1.0, 1.0, 1.0)
        elif c < 0.82:
            col = (0.68, 0.94, 1.0)
        elif c < 0.93:
            col = (1.0, 0.80, 0.92)
        else:
            col = (1.0, 0.88, 0.58)
        phase = (k * 0.381966 + rng.uniform(-0.05, 0.05)) % 1.0
        ball_glints.append(dict(x=x, y=y, size=size, amp=amp, col=col, phase=phase))

# Extra reflection glints around the ball: on snow / glass, coloured
extra_glints = [
    dict(x=844, y=868, size=15, amp=0.58, col=(0.72, 0.95, 1.0), phase=0.18),
    dict(x=1112, y=902, size=18, amp=0.60, col=(1.0, 0.72, 0.90), phase=0.63),
    dict(x=716, y=992, size=14, amp=0.52, col=(0.74, 0.86, 1.0), phase=0.84),
    dict(x=1302, y=1008, size=17, amp=0.56, col=(1.0, 0.86, 0.56), phase=0.36),
    dict(x=1226, y=1052, size=13, amp=0.50, col=(0.82, 1.0, 0.88), phase=0.91),
    dict(x=606, y=870, size=13, amp=0.48, col=(0.80, 0.95, 1.0), phase=0.51),
    dict(x=1482, y=900, size=14, amp=0.50, col=(1.0, 0.78, 0.92), phase=0.07),
    dict(x=566, y=1070, size=13, amp=0.46, col=(1.0, 0.9, 0.62), phase=0.72),
]

# Warm fairy-light twinkles (detected on the warm bulbs across the globes)
warm_candidates = [(688, 800), (1288, 528), (1520, 712), (280, 528), (160, 680), (736, 480),
                   (1232, 928), (1704, 760), (1656, 896), (848, 472), (792, 744), (632, 440),
                   (296, 696), (1336, 936), (728, 904), (1552, 608), (1824, 896), (872, 896),
                   (248, 968), (416, 504), (1368, 600), (1944, 736), (1272, 1016), (1128, 432),
                   (648, 568), (1600, 496)]
warm_twinkles = []
for k, (x, y) in enumerate(warm_candidates):
    rr = random.Random(1000 + k)
    warm_twinkles.append(dict(
        x=x, y=y, size=rr.uniform(9.0, 15.0), amp=rr.uniform(0.42, 0.70),
        col=(1.0, rr.uniform(0.78, 0.86), rr.uniform(0.46, 0.58)),
        phase=(k * 0.61803398875 + rr.uniform(-0.04, 0.04)) % 1.0))
# Special glint on the red ornament's gold cap
warm_twinkles.append(dict(x=1000, y=468, size=13, amp=0.62, col=(1.0, 0.86, 0.56), phase=0.31))
# A few golden glints on the golden stars / fairy lights closest to the ball
warm_twinkles.append(dict(x=874, y=960, size=11, amp=0.46, col=(1.0, 0.82, 0.5), phase=0.57))
warm_twinkles.append(dict(x=1172, y=466, size=10, amp=0.40, col=(1.0, 0.8, 0.5), phase=0.75))

# Soft coloured light spots reflected on the snow / globes around the disco ball
# cx0, cy0, ax, ay, nx, ny, phase, sigx, sigy, angle, colour, amp, pk, pph
SPOT_DEFS = [
    (878, 1008, 290, 66, 1, 1, 0.15, 37, 17, -8, (0.36, 0.93, 1.00), 0.210, 2, 0.10),
    (1118, 1002, 300, 76, 1, 1, 2.35, 32, 15, 9, (1.00, 0.52, 0.86), 0.190, 2, 0.62),
    (946, 1042, 410, 34, 1, 1, 4.25, 46, 13, -3, (1.00, 0.82, 0.46), 0.155, 3, 0.30),
    (752, 972, 160, 62, 1, 1, 1.10, 19, 10, -18, (0.70, 0.72, 1.00), 0.175, 2, 0.78),
    (1226, 976, 178, 66, 1, 1, 3.10, 19, 10, 14, (0.52, 1.00, 0.74), 0.175, 2, 0.24),
    (892, 1036, 235, 46, 2, 2, 5.15, 14, 8, 4, (0.68, 1.00, 1.00), 0.140, 3, 0.48),
    (1084, 1026, 245, 52, 2, 2, 0.92, 15, 8, -9, (1.00, 0.70, 0.56), 0.140, 3, 0.69),
    (992, 938, 130, 105, 1, 1, 2.85, 23, 12, 2, (0.74, 1.00, 0.84), 0.125, 1, 0.43),
]

# Floating snow motes / bokeh / gold dust (periodic paths; streaks circle the loop)
rr = random.Random(77)
motes = []
for i in range(96):
    x0 = rr.uniform(0, W0); y0 = rr.uniform(0, H0)
    ax = rr.uniform(5, 22); ay = rr.uniform(7, 24)
    nx = rr.choice([1, 1, 2]); ny = rr.choice([1, 1, 2])
    ph = rr.uniform(0, TAU); ph2 = rr.uniform(0, TAU); ph3 = rr.uniform(0, TAU)
    size = rr.uniform(1.2, 3.0) if i < 80 else rr.uniform(3.2, 5.2)
    amp = rr.uniform(0.24, 0.56) if i < 80 else rr.uniform(0.12, 0.22)
    motes.append(dict(x=x0, y=y0, ax=ax, ay=ay, nx=nx, ny=ny, ph=ph, ph2=ph2, ph3=ph3,
                      size=size, amp=amp, col=(0.93, 0.98, 1.0), tw=rr.choice([1, 2, 3])))
for i in range(16):
    # warm fairy-dust motes in the snow-globe field
    x0 = rr.uniform(160, W0 - 160); y0 = rr.uniform(590, 1070)
    ax = rr.uniform(6, 20); ay = rr.uniform(10, 26)
    nx = rr.choice([1, 2]); ny = rr.choice([1, 2])
    ph = rr.uniform(0, TAU); ph2 = rr.uniform(0, TAU); ph3 = rr.uniform(0, TAU)
    motes.append(dict(x=x0, y=y0, ax=ax, ay=ay, nx=nx, ny=ny, ph=ph, ph2=ph2, ph3=ph3,
                      size=rr.uniform(1.6, 2.8), amp=rr.uniform(0.28, 0.48),
                      col=(1.0, rr.uniform(0.76, 0.86), 0.48), tw=rr.choice([2, 3])))
# large very soft bokeh flakes
bokeh = []
for i in range(7):
    bokeh.append(dict(x=rr.uniform(80, W0 - 80), y=rr.uniform(80, H0 - 120),
                      ax=rr.uniform(10, 26), ay=rr.uniform(10, 24), nx=rr.choice([1, 2]), ny=rr.choice([1, 2]),
                      ph=rr.uniform(0, TAU), ph2=rr.uniform(0, TAU), ph3=rr.uniform(0, TAU),
                      size=rr.uniform(5.0, 8.5), amp=rr.uniform(0.07, 0.13), col=(0.82, 0.94, 1.0)))


# ----------------------------------------------------------------------------
# Animation layers
# ----------------------------------------------------------------------------
def aurora_fields(t):
    # tc is in loops (0..1 over the full cycle); keep every temporal term integer-harmonic.
    tc = t / T
    A = 0.55 * np.sin(TAU * (2 * U - tc) + 1.6 * V + 0.4)
    B = 0.30 * np.sin(TAU * (5 * U + tc) - 2.2 * V + 1.7)
    C = 0.25 * np.sin(TAU * (8 * U - tc) + 3.0 * V + 3.1)
    cur = np.clip(0.5 + 0.5 * (A + B + C), 0, 1)
    D = 0.5 + 0.5 * np.sin(TAU * (17 * U + 0.06 * np.sin(TAU * (2 * V - tc))) + 2.2 * V + 0.8 + 0.7 * np.sin(TAU * (2 * U + tc)))
    E = 0.5 + 0.5 * np.sin(TAU * (29 * U - tc) - 4.0 * V + 1.3)
    rays = 0.66 * D + 0.34 * E
    band_y = 0.19 + 0.028 * np.sin(TAU * (3 * U - tc) + 0.8)
    ribbon = np.exp(-((V - band_y) / 0.045) ** 2)
    bright = np.clip(0.50 * cur ** 1.35 + 0.34 * (cur * rays) ** 0.9 + 0.25 * ribbon * (0.55 + 0.45 * cur), 0, 1.15)
    gain = 1.0 + AUR_MASK * (0.045 + 0.30 * (bright - 0.43))
    # teal-green aurora light; slightly cooler at the edges, brighter at the core
    layer = AUR_MASK * (0.02 + 0.31 * bright)
    col = np.empty((AH, AW, 3), dtype=np.float32)
    col[..., 0] = layer * 0.10
    col[..., 1] = layer * 0.96
    col[..., 2] = layer * (0.63 + 0.06 * cur)
    # gentle violet shimmer high above the green band
    top = TOPMASK * (0.5 + 0.5 * np.sin(TAU * (4 * U + tc) + 1.3)) * (0.58 + 0.42 * np.sin(TAU * (7 * U - tc) + 2.0 * V))
    col[..., 0] += top * 0.030
    col[..., 1] += top * 0.018
    col[..., 2] += top * 0.060
    return gain.astype(np.float32), np.clip(col, 0, 1).astype(np.float32)


def build_spot_layers(t):
    """Half-res additive RGB for the coloured reflections around the ball."""
    extra = np.zeros((AH, AW, 3), dtype=np.float32)
    ph = TAU * t / T
    sc = 0.5
    for (cx0, cy0, ax, ay, nx, ny, phase, sigx, sigy, ang, col, amp, pk, pph) in SPOT_DEFS:
        px = (cx0 + ax * math.cos(nx * ph + phase)) * sc
        py = (cy0 + ay * math.sin(ny * ph + phase + 0.5)) * sc
        sx = sigx * sc
        sy = sigy * sc
        pulse = 0.58 + 0.42 * math.sin(pk * ph + pph)
        intensity = amp * pulse
        if intensity <= 0.004:
            continue
        rad = 2.8
        x0 = max(0, int(px - rad * max(sx, sy) - 2)); x1 = min(AW, int(px + rad * max(sx, sy) + 3))
        y0 = max(0, int(py - rad * max(sx, sy) - 2)); y1 = min(AH, int(py + rad * max(sx, sy) + 3))
        if x1 <= x0 or y1 <= y0:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        dx = xx - px; dy = yy - py
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        ru = dx * ca + dy * sa
        rv = -dx * sa + dy * ca
        g = np.exp(-0.5 * ((ru / sx) ** 2 + (rv / sy) ** 2))
        for c in range(3):
            extra[y0:y1, x0:x1, c] += g * (intensity * col[c])
    return extra


def add_sparkle(out, x, y, size, col, intensity, scale):
    if intensity <= 0.005:
        return
    cx = x * scale; cy = y * scale; s = size * scale
    reach = int(math.ceil(s * 1.45)) + 2
    x0 = max(0, int(cx) - reach); x1 = min(out.shape[1], int(cx) + reach + 1)
    y0 = max(0, int(cy) - reach); y1 = min(out.shape[0], int(cy) + reach + 1)
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    u = (xx + 0.5 - cx) / s; v = (yy + 0.5 - cy) / s
    r2 = u * u + v * v
    core = np.exp(-r2 / (2 * 0.155 ** 2))
    halo = np.exp(-r2 / (2 * 0.50 ** 2)) * 0.16
    rays = (np.exp(-(np.abs(u) / 0.95 + np.abs(v) / 0.068)) +
            np.exp(-(np.abs(v) / 0.95 + np.abs(u) / 0.068))) * 0.62
    patch = (core + halo + rays) * intensity
    out[y0:y1, x0:x1] += patch[..., None] * np.array(col, dtype=np.float32)


def add_dot(out, x, y, size, col, intensity, scale):
    if intensity <= 0.004:
        return
    cx = x * scale; cy = y * scale; s = max(0.6, size * scale * 0.5)
    reach = int(math.ceil(s * 3.0)) + 1
    x0 = max(0, int(cx) - reach); x1 = min(out.shape[1], int(cx) + reach + 1)
    y0 = max(0, int(cy) - reach); y1 = min(out.shape[0], int(cy) + reach + 1)
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    g = np.exp(-0.5 * (((xx + 0.5 - cx) / s) ** 2 + ((yy + 0.5 - cy) / s) ** 2))
    out[y0:y1, x0:x1] += (g * intensity)[..., None] * np.array(col, dtype=np.float32)


def render_frame(t, W, H):
    scale = W / float(W0)
    out = base_full.copy() if (W, H) == (W0, H0) else np.asarray(src_img.resize((W, H), Image.LANCZOS), dtype=np.float32) / 255.0
    # --- aurora ---
    gain_low, layer_low = aurora_fields(t)
    gain = resize_f(gain_low, W, H)
    out *= gain[..., None]
    lay = np.empty((H, W, 3), dtype=np.float32)
    for c in range(3):
        lay[..., c] = resize_f(layer_low[..., c], W, H)
    out = srgb_add(out, np.clip(lay, 0, 1))

    # --- disco ball: moving sheen across the mirror tiles (local crop) ---
    x0 = max(0, int((BALL_CX - BALL_R - 8) * scale)); x1 = min(W, int((BALL_CX + BALL_R + 8) * scale) + 1)
    y0 = max(0, int((BALL_CY - BALL_R - 8) * scale)); y1 = min(H, int((BALL_CY + BALL_R + 8) * scale) + 1)
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx = (xx + 0.5) / scale - BALL_CX; dy = (yy + 0.5) / scale - BALL_CY
    r = np.sqrt(dx * dx + dy * dy) / BALL_R
    ph = TAU * t / T
    # two soft diagonal sheen bands sweeping gently back and forth over the tiles
    u1 = (dx * 0.82 + dy * 0.30) / (BALL_R * 1.65)
    band1 = np.exp(-((u1 - 0.62 * math.sin(ph + 0.4)) / 0.22) ** 2)
    band2 = np.exp(-((u1 + 0.42 + 0.25 * math.sin(ph * 2 + 1.1)) / 0.16) ** 2) * 0.55
    sheen = (band1 + band2) * tile_bright[y0:y1, x0:x1]
    sheen *= (0.72 + 0.28 * np.sin(ph * 2 + r * 8.0 + 0.7))
    add = sheen[..., None] * np.array((0.72, 0.90, 1.0), dtype=np.float32) * 0.36
    out[y0:y1, x0:x1] = srgb_add(out[y0:y1, x0:x1], np.clip(add, 0, 1))

    # --- soft coloured reflections thrown around the ball ---
    extra_low = build_spot_layers(t)
    ex = np.empty((H, W, 3), dtype=np.float32)
    for c in range(3):
        ex[..., c] = resize_f(extra_low[..., c], W, H)
    out = srgb_add(out, np.clip(ex, 0, 1))

    # --- sparkles on the ball (each twinkles twice per loop) ---
    for g in ball_glints:
        u = ((t / T + g['phase']) % 0.5) / 0.5
        env = math.exp(-((u - 0.5) / 0.085) ** 2)
        add_sparkle(out, g['x'], g['y'], g['size'], g['col'], g['amp'] * env, scale)
    # --- a few coloured reflection glints on snow & glass around the ball ---
    for g in extra_glints:
        u = (t / T + g['phase']) % 1.0
        env = math.exp(-((u - 0.5) / 0.070) ** 2)
        add_sparkle(out, g['x'], g['y'], g['size'], g['col'], g['amp'] * env, scale)
    # --- warm fairy-light twinkles across the snow globes ---
    for g in warm_twinkles:
        b = 0.5 + 0.5 * math.sin(TAU * (t / T + g['phase']))
        env = 0.10 + 0.90 * (b ** 5)
        add_sparkle(out, g['x'], g['y'], g['size'], g['col'], g['amp'] * env, scale)

    # --- floating snow motes and gold dust ---
    ph = TAU * t / T
    for m in motes:
        x = m['x'] + m['ax'] * math.sin(m['nx'] * ph + m['ph']) + 0.35 * m['ax'] * math.sin(2 * m['nx'] * ph + m['ph2'])
        y = m['y'] + m['ay'] * math.sin(m['ny'] * ph + m['ph2']) + 0.35 * m['ay'] * math.sin(2 * m['ny'] * ph + m['ph'])
        tw = 0.58 + 0.42 * math.sin(m['tw'] * ph + m['ph3'])
        add_dot(out, x, y, m['size'], m['col'], m['amp'] * tw, scale)
    for b in bokeh:
        x = b['x'] + b['ax'] * math.sin(b['nx'] * ph + b['ph'])
        y = b['y'] + b['ay'] * math.sin(b['ny'] * ph + b['ph2'])
        tw = 0.55 + 0.45 * math.sin(ph + b['ph3'])
        add_dot(out, x, y, b['size'], b['col'], b['amp'] * tw, scale)

    return np.clip(out, 0, 1)


def to_u8(arr):
    return (arr * 255.0 + 0.5).astype(np.uint8)


# ----------------------------------------------------------------------------
# Modes
# ----------------------------------------------------------------------------
def preview():
    outdir = ROOT / '.tmp/hero_anim/preview'
    outdir.mkdir(parents=True, exist_ok=True)
    W, H = 1000, 558
    times = [0.0, 1.5, 3.0, 4.5, 6.0, 7.5, 9.0, 10.5]
    frames = []
    for i, t in enumerate(times):
        fr = render_frame(t, W, H)
        frames.append(fr)
        Image.fromarray(to_u8(fr)).save(outdir / f'f{i:02d}.jpg', quality=90)
    # 2 contact sheets (8 frames -> 2 sheets of 4, each 2x2 at 1000x558 per frame -> 2000x1116)
    for s in range(2):
        sheet = Image.new('RGB', (W * 2, H * 2))
        for k in range(4):
            idx = s * 4 + k
            im = Image.fromarray(to_u8(frames[idx]))
            sheet.paste(im, ((k % 2) * W, (k // 2) * H))
        sheet.save(outdir / f'sheet-{s+1}.jpg', quality=88)
    # disco crops (orig box 760..1220 x 780..1116) at those times
    dcro = []
    for i, t in enumerate(times[:4]):
        fr = render_frame(t, 2000, 1116)  # full res for crop quality? expensive x4 ok
        im = Image.fromarray(to_u8(fr)).crop((700, 740, 1320, 1116))
        dcro.append(im)
    sheet = Image.new('RGB', (620 * 2, 376 * 2))
    for k, im in enumerate(dcro):
        sheet.paste(im, ((k % 2) * 620, (k // 2) * 376))
    sheet.save(outdir / 'disco-crops.jpg', quality=90)
    # aurora crops at t 0..6 at full res
    acro = []
    for t in [0.0, 3.0, 6.0, 9.0]:
        fr = render_frame(t, 2000, 1116)
        im = Image.fromarray(to_u8(fr)).crop((0, 0, 2000, 430)).resize((1000, 215))
        acro.append(im)
    sheet = Image.new('RGB', (1000, 215 * 4))
    for k, im in enumerate(acro):
        sheet.paste(im, (0, k * 215))
    sheet.save(outdir / 'aurora-times.jpg', quality=90)
    print('preview written', outdir)


def render_video(out_path, crf=20, preset='slow'):
    W, H = W0, H0
    n = int(round(T * FPS))
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-vcodec', 'rawvideo', '-pix_fmt', 'rgb24',
           '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-an',
           '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
           '-c:v', 'libx264', '-preset', preset, '-crf', str(crf), '-pix_fmt', 'yuv420p',
           '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
           '-profile:v', 'high', '-level', '4.2', '-movflags', '+faststart', '-g', str(FPS * 2), str(out_path)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        t = i / FPS
        u8 = to_u8(render_frame(t, W, H))
        proc.stdin.write(u8.tobytes())
        if i % 30 == 0:
            print(f'frame {i}/{n}', flush=True)
    proc.stdin.close()
    rc = proc.wait()
    print('ffmpeg rc', rc, '->', out_path)
    if rc != 0:
        sys.exit(rc)
    # Pin the H.264 colour metadata and make sure the moov atom is at the front.
    out_path = Path(out_path)
    meta_path = out_path.with_suffix('.meta.mp4')
    r = subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(out_path), '-c', 'copy',
                        '-bsf:v', 'h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1',
                        '-movflags', '+faststart', str(meta_path)])
    if r.returncode == 0:
        os.replace(meta_path, out_path)
        print('finalized', out_path, out_path.stat().st_size, 'bytes')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--preview', action='store_true')
    ap.add_argument('--render', action='store_true')
    ap.add_argument('--out', default=str(ROOT / 'greetings/img/hero-aurora-loop.mp4'))
    ap.add_argument('--crf', type=int, default=21)
    a = ap.parse_args()
    if a.preview:
        preview()
    if a.render:
        render_video(a.out, a.crf)
