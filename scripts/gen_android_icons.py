#!/usr/bin/env python3
"""Generate all PWA + Android launcher/splash art for the Quest 3 Horizon sim.

Outputs (under quest3-sim/public/icons and quest3-sim/android-res/):
  PWA:  icon-192 / icon-512 / maskable-192 / maskable-512 / apple-touch-icon (180)
  Android legacy launchers: ic_launcher.png + ic_launcher_round.png at
      mdpi 48 / hdpi 72 / xhdpi 96 / xxhdpi 144 / xxxhdpi 192
  Android adaptive foreground: ic_launcher_foreground.png at
      mdpi 108 / hdpi 162 / xhdpi 216 / xxhdpi 324 / xxxhdpi 432
  Splash logo (transparent art only): splash-logo.png (1024)
"""
import os
from PIL import Image, ImageDraw, ImageFilter

SS = 4  # supersampling factor for the master canvas
M = 1024 * SS  # master canvas (art drawn at 4096, downscaled with LANCZOS)
# Repo root: overridable (CI) — defaults to the parent of this scripts/ dir,
# which is the repo root both locally and in a checkout.
ROOT = os.environ.get("QUEST3_SIM_ROOT") or os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))
PWA = os.path.join(ROOT, "public", "icons")
DROID = os.path.join(ROOT, "android-res")
os.makedirs(PWA, exist_ok=True)
for d in (DROID,):
    os.makedirs(d, exist_ok=True)

# ---------------------------------------------------------------- helpers
def vgrad(size, top, bottom):
    """Vertical linear gradient stretched from a 1x2 image (fast)."""
    w, h = size
    tiny = Image.new("RGB", (1, 2))
    tiny.putpixel((0, 0), top)
    tiny.putpixel((0, 1), bottom)
    return tiny.resize((w, h), Image.BILINEAR)

def radial_glow(size, color, alpha, radius_frac=0.62, cx=0.5, cy=0.42):
    """Soft radial glow via blurred circle."""
    w, h = size
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    r = int(min(w, h) * radius_frac)
    cxp, cyp = int(w * cx), int(h * cy)
    d.ellipse([cxp - r, cyp - r, cxp + r, cyp + r], fill=color + (alpha,))
    return layer.filter(ImageFilter.GaussianBlur(int(min(w, h) * 0.10)))

def rounded_mask(size, radius):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius=radius, fill=255)
    return m

def circle_mask(size):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).ellipse([0, 0, size[0] - 1, size[1] - 1], fill=255)
    return m

def alpha_paste(base, layer):
    base.alpha_composite(layer)

# ---------------------------------------------------------------- background
def make_background():
    bg = vgrad((M, M), (13, 18, 38), (5, 6, 10)).convert("RGBA")
    alpha_paste(bg, radial_glow((M, M), (56, 189, 248), 46, 0.66, 0.5, 0.40))
    alpha_paste(bg, radial_glow((M, M), (124, 58, 237), 34, 0.60, 0.26, 0.86))
    alpha_paste(bg, radial_glow((M, M), (34, 211, 238), 26, 0.42, 0.72, 0.62))
    return bg

# ---------------------------------------------------------------- the headset art
def make_art():
    """Transparent 4096 canvas carrying: horizon arc, headset body, lenses,
    nose notch, dwell ring + glows."""
    art = Image.new("RGBA", (M, M), (0, 0, 0, 0))

    # --- planet-horizon arc behind the headset (cyan -> violet) ---
    arc = Image.new("RGBA", (M, M), (0, 0, 0, 0))
    d = ImageDraw.Draw(arc)
    cx, cy, r = M * 0.5, M * 1.06, M * 0.72
    bbox = [cx - r, cy - r, cx + r, cy + r]
    steps = 220
    for i in range(steps):
        t0 = 180 + (i / steps) * 165
        t1 = 180 + ((i + 1.4) / steps) * 165
        # gradient along the arc: violet -> cyan -> violet
        hue = abs(i / steps - 0.5) * 2  # 0 center, 1 edges
        cr = int(124 + (34 - 124) * (1 - hue))
        cg = int(58 + (211 - 58) * (1 - hue))
        cb = int(237 + (238 - 237) * (1 - hue))
        a = int(235 - 55 * hue)
        d.arc(bbox, t0, t1, fill=(cr, cg, cb, a), width=int(M * 0.016))
    glow = arc.filter(ImageFilter.GaussianBlur(int(M * 0.012)))
    alpha_paste(art, glow)
    alpha_paste(art, arc)

    # --- soft drop shadow under the headset ---
    sh = Image.new("RGBA", (M, M), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle(
        [M * 0.155, M * 0.335, M * 0.845, M * 0.655], radius=int(M * 0.1),
        fill=(0, 0, 0, 130))
    sh = sh.filter(ImageFilter.GaussianBlur(int(M * 0.028)))
    alpha_paste(art, sh)

    # --- headset body (rounded pill, dark slate gradient) ---
    body_bbox = [M * 0.165, M * 0.325, M * 0.835, M * 0.645]
    body = vgrad((int(M * 0.67), int(M * 0.32)), (46, 56, 88), (17, 22, 40)).convert("RGBA")
    body_mask = Image.new("L", body.size, 0)
    ImageDraw.Draw(body_mask).rounded_rectangle(
        [0, 0, body.size[0] - 1, body.size[1] - 1], radius=int(M * 0.098), fill=255)
    body_layer = Image.new("RGBA", (M, M), (0, 0, 0, 0))
    body_layer.paste(body, (int(M * 0.165), int(M * 0.325)), body_mask)
    alpha_paste(art, body_layer)

    # top rim highlight
    rim = Image.new("RGBA", (M, M), (0, 0, 0, 0))
    ImageDraw.Draw(rim).rounded_rectangle(
        [M * 0.165, M * 0.325, M * 0.835, M * 0.40], radius=int(M * 0.098),
        fill=(148, 180, 255, 0))
    ImageDraw.Draw(rim).rounded_rectangle(
        [M * 0.185, M * 0.345, M * 0.815, M * 0.415], radius=int(M * 0.082),
        outline=(150, 183, 255, 110), width=int(M * 0.006))
    alpha_paste(art, rim.filter(ImageFilter.GaussianBlur(int(M * 0.004))))

    # --- lenses ---
    lens_c = [(M * 0.392, M * 0.482), (M * 0.608, M * 0.482)]
    lr = M * 0.093
    # cyan glows behind lenses
    for (lx, ly) in lens_c:
        alpha_paste(art, radial_glow((M, M), (34, 211, 238), 120, lr * 2.2 / min(M, M), lx / M, ly / M))
    for (lx, ly) in lens_c:
        # outer bezel ring
        bezel = Image.new("RGBA", (M, M), (0, 0, 0, 0))
        ImageDraw.Draw(bezel).ellipse(
            [lx - lr, ly - lr, lx + lr, ly + lr],
            fill=(10, 14, 26, 255), outline=(96, 122, 168, 255), width=int(M * 0.009))
        alpha_paste(art, bezel)
        # lens fill: radial cyan gradient (draw small, stretch)
        g = 512
        tiny = Image.new("RGB", (2, 2))
        tiny.putpixel((0, 0), (158, 244, 254))   # top-left bright
        tiny.putpixel((1, 0), (56, 189, 248))
        tiny.putpixel((0, 1), (14, 116, 144))
        tiny.putpixel((1, 1), (7, 59, 76))       # bottom-right dark
        lens_fill = tiny.resize((g, g), Image.BILINEAR)
        lm = Image.new("L", (g, g), 0)
        ImageDraw.Draw(lm).ellipse([0, 0, g - 1, g - 1], fill=255)
        lens_layer = Image.new("RGBA", (M, M), (0, 0, 0, 0))
        lens_layer.paste(lens_fill, (int(lx - lr), int(ly - lr)), lm)
        alpha_paste(art, lens_layer)
        # specular highlight
        sp = Image.new("RGBA", (M, M), (0, 0, 0, 0))
        ImageDraw.Draw(sp).ellipse(
            [lx - lr * 0.52, ly - lr * 0.62, lx - lr * 0.02, ly - lr * 0.18],
            fill=(255, 255, 255, 190))
        alpha_paste(art, sp.filter(ImageFilter.GaussianBlur(int(M * 0.006))))

    # --- nose notch at bottom center of the body ---
    notch = Image.new("RGBA", (M, M), (0, 0, 0, 0))
    ImageDraw.Draw(notch).rounded_rectangle(
        [M * 0.460, M * 0.575, M * 0.540, M * 0.660], radius=int(M * 0.030),
        fill=(8, 11, 20, 255))
    alpha_paste(art, notch)

    # --- dwell ring: 3/4 progress arc around the right lens (gaze + dwell) ---
    ring = Image.new("RGBA", (M, M), (0, 0, 0, 0))
    (lx, ly) = lens_c[1]
    rr = lr * 1.22
    ImageDraw.Draw(ring).arc(
        [lx - rr, ly - rr, lx + rr, ly + rr], start=-88, end=178,
        fill=(255, 255, 255, 235), width=int(M * 0.013))
    alpha_paste(art, ring.filter(ImageFilter.GaussianBlur(int(M * 0.0018))))
    return art

def fit(art, box_frac):
    """Scale the transparent art so its bounding box covers box_frac of the
    canvas, centered."""
    size = int(M * box_frac)
    a = art.resize((size, size), Image.LANCZOS)
    out = Image.new("RGBA", (M, M), (0, 0, 0, 0))
    out.alpha_composite(a, ((M - size) // 2, (M - size) // 2))
    return out

print("rendering master layers ...")
BG = make_background()
ART = make_art()

def save_icon(img, path, size):
    img.resize((size, size), Image.LANCZOS).save(path, "PNG", optimize=True)
    print(f"  {path}  {size}x{size}")

# ---------------------------------------------------------------- PWA icons
print("PWA icons:")
full_any = BG.copy(); full_any.alpha_composite(fit(ART, 0.72))
save_icon(full_any, os.path.join(PWA, "icon-192.png"), 192)
save_icon(full_any, os.path.join(PWA, "icon-512.png"), 512)

maskable = BG.copy(); maskable.alpha_composite(fit(ART, 0.56))
save_icon(maskable, os.path.join(PWA, "maskable-192.png"), 192)
save_icon(maskable, os.path.join(PWA, "maskable-512.png"), 512)

apple = BG.copy(); apple.alpha_composite(fit(ART, 0.78))
save_icon(apple, os.path.join(PWA, "apple-touch-icon.png"), 180)

# ---------------------------------------------------------------- Android launchers
print("Android legacy launcher icons:")
dens = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
rounded = BG.copy(); rounded.alpha_composite(fit(ART, 0.70))
round_sq = BG.copy(); round_sq.alpha_composite(fit(ART, 0.66))
for name, px in dens.items():
    d = os.path.join(DROID, f"mipmap-{name}")
    os.makedirs(d, exist_ok=True)
    # legacy square: baked rounded corners (radius ~21%) on transparency
    sq = rounded.resize((px, px), Image.LANCZOS).convert("RGBA")
    sq.putalpha(rounded_mask((px, px), int(px * 0.21)))
    sq.save(os.path.join(d, "ic_launcher.png"), "PNG", optimize=True)
    # legacy round: circular
    rc = round_sq.resize((px, px), Image.LANCZOS).convert("RGBA")
    rc.putalpha(circle_mask((px, px)))
    rc.save(os.path.join(d, "ic_launcher_round.png"), "PNG", optimize=True)
    print(f"  mipmap-{name}/ic_launcher(_round).png  {px}x{px}")

print("Android adaptive foreground:")
dens2 = {"mdpi": 108, "hdpi": 162, "xhdpi": 216, "xxhdpi": 324, "xxxhdpi": 432}
fg = fit(ART, 0.58)  # transparent canvas, art inside the 66% adaptive safe zone
for name, px in dens2.items():
    d = os.path.join(DROID, f"mipmap-{name}")
    fg.resize((px, px), Image.LANCZOS).save(os.path.join(d, "ic_launcher_foreground.png"), "PNG", optimize=True)
    print(f"  mipmap-{name}/ic_launcher_foreground.png  {px}x{px}")

print("Splash logo (transparent):")
fit(ART, 0.98).resize((1024, 1024), Image.LANCZOS).save(
    os.path.join(DROID, "splash-logo.png"), "PNG", optimize=True)
print("  android-res/splash-logo.png 1024x1024")
print("done.")
