#!/usr/bin/env python3
"""Replace the Capacitor template launcher icons with the generated Quest 3
icons and render splash screens at the template's exact dimensions."""
import os
import shutil
from PIL import Image, ImageDraw, ImageFilter

# Repo root: overridable (CI) — defaults to the parent of this scripts/ dir,
# which is the repo root both locally and in a checkout.
ROOT = os.environ.get("QUEST3_SIM_ROOT") or os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "android", "app", "src", "main", "res")
SRC = os.path.join(ROOT, "android-res")

# 1) launcher icons: overwrite template PNGs (same names + sizes)
dens = ["mdpi", "hdpi", "xhdpi", "xxhdpi", "xxxhdpi"]
for d in dens:
    src = os.path.join(SRC, f"mipmap-{d}")
    dst = os.path.join(RES, f"mipmap-{d}")
    for f in os.listdir(src):
        shutil.copy2(os.path.join(src, f), os.path.join(dst, f))
    print(f"icons -> mipmap-{d}: " + ", ".join(sorted(os.listdir(src))))

# 2) adaptive icon background color -> app dark
bgc = os.path.join(RES, "values", "ic_launcher_background.xml")
with open(bgc, "w") as fh:
    fh.write(
        '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
        '    <color name="ic_launcher_background">#05060A</color>\n</resources>\n'
    )
print("ic_launcher_background -> #05060A")

# 3) splash screens — dark vertical gradient + centered logo, one PNG per
#    template slot (drawable/ + drawable-land-*/ + drawable-port-*/)
logo = Image.open(os.path.join(SRC, "splash-logo.png")).convert("RGBA")

def make_splash(w, h):
    tiny = Image.new("RGB", (1, 2))
    tiny.putpixel((0, 0), (13, 18, 38))
    tiny.putpixel((0, 1), (5, 6, 10))
    bg = tiny.resize((w, h), Image.BILINEAR).convert("RGBA")
    # soft cyan aura behind the logo
    aura = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    r = int(min(w, h) * 0.55)
    ImageDraw.Draw(aura).ellipse(
        [w // 2 - r, h // 2 - r, w // 2 + r, h // 2 + r], fill=(34, 120, 170, 60))
    aura = aura.filter(ImageFilter.GaussianBlur(int(min(w, h) * 0.10)))
    bg.alpha_composite(aura)
    # logo sized to ~46% of the smaller dimension, centered
    s = int(min(w, h) * 0.46)
    lg = logo.resize((s, s), Image.LANCZOS)
    bg.alpha_composite(lg, ((w - s) // 2, (h - s) // 2))
    return bg.convert("RGB")

sizes = {
    "drawable": (480, 320),
    "drawable-land-mdpi": (480, 320),
    "drawable-land-hdpi": (800, 480),
    "drawable-land-xhdpi": (1280, 720),
    "drawable-land-xxhdpi": (1600, 960),
    "drawable-land-xxxhdpi": (1920, 1280),
    "drawable-port-mdpi": (320, 480),
    "drawable-port-hdpi": (480, 800),
    "drawable-port-xhdpi": (720, 1280),
    "drawable-port-xxhdpi": (960, 1600),
    "drawable-port-xxxhdpi": (1280, 1920),
}
for folder, (w, h) in sizes.items():
    p = os.path.join(RES, folder, "splash.png")
    make_splash(w, h).save(p, "PNG", optimize=True)
    print(f"splash -> {folder}/splash.png  {w}x{h}")
print("done.")
