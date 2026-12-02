"""Alive Play branding: app name, launcher icon, round icon, TV banner.
Runs from the repo root. Safe to run more than once.
Resources are written into the app module, which overrides library resources."""
import re
import pathlib
from PIL import Image, ImageDraw

ROOT = pathlib.Path(".")
LOGO_PATH = ROOT / "branding" / "alive_play.png"
APP_NAME = "Alive Play"
APP_RES = ROOT / "application" / "app" / "src" / "main" / "res"

DENS_ICON = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
DENS_FG = {"mdpi": 108, "hdpi": 162, "xhdpi": 216, "xxhdpi": 324, "xxxhdpi": 432}
DENS_BANNER = {"mdpi": (320, 180), "hdpi": (480, 270), "xhdpi": (640, 360)}

logo = Image.open(LOGO_PATH).convert("RGB")


def square_logo(size):
    side = max(logo.size)
    canvas = Image.new("RGB", (side, side), (0, 0, 0))
    canvas.paste(logo, ((side - logo.width) // 2, (side - logo.height) // 2))
    return canvas.resize((size, size), Image.LANCZOS)


def round_logo(size):
    img = square_logo(size).convert("RGBA")
    mask = Image.new("L", (size * 4, size * 4), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size * 4 - 1, size * 4 - 1), fill=255)
    img.putalpha(mask.resize((size, size), Image.LANCZOS))
    return img


def foreground(size):
    inner = int(size * 0.62)
    fg = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    fg.paste(square_logo(inner).convert("RGBA"), ((size - inner) // 2, (size - inner) // 2))
    return fg


def banner(w, h):
    canvas = Image.new("RGB", (w, h), (0, 0, 0))
    scale = h / logo.height
    img = logo.resize((int(logo.width * scale), h), Image.LANCZOS)
    canvas.paste(img, ((w - img.width) // 2, 0))
    return canvas


def drop_same_stem(folder, stem, keep_suffix):
    if not folder.exists():
        return
    for f in folder.iterdir():
        if f.stem == stem and f.suffix != keep_suffix:
            print("  removing conflicting", f)
            f.unlink()


def save_png(folder, stem, img):
    folder.mkdir(parents=True, exist_ok=True)
    drop_same_stem(folder, stem, ".png")
    img.save(folder / f"{stem}.png")


# ---- find resource names used by the manifests ----
manifests = [p for p in ROOT.glob("application/**/AndroidManifest.xml")
             if "/build/" not in str(p)]
icon = round_icon = None
banners = set()
for m in manifests:
    txt = m.read_text(errors="ignore")
    for attr, store in (("icon", "i"), ("roundIcon", "r")):
        for t, n in re.findall(rf'android:{attr}="@(mipmap|drawable)/(\w+)"', txt):
            if store == "i" and icon is None:
                icon = (t, n)
            if store == "r" and round_icon is None:
                round_icon = (t, n)
    for t, n in re.findall(r'android:banner="@(mipmap|drawable)/(\w+)"', txt):
        banners.add((t, n))
print("manifests:", [str(m) for m in manifests])
print("icon:", icon, "roundIcon:", round_icon, "banners:", banners)

if icon is None:
    icon = ("mipmap", "ic_launcher")
if round_icon is None:
    round_icon = ("mipmap", "ic_launcher_round")

ADAPTIVE = ('<?xml version="1.0" encoding="utf-8"?>\n'
            '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
            '    <background android:drawable="@android:color/black"/>\n'
            '    <foreground android:drawable="@mipmap/alive_ic_foreground"/>\n'
            '</adaptive-icon>\n')

# ---- launcher icons ----
for d, s in DENS_FG.items():
    save_png(APP_RES / f"mipmap-{d}", "alive_ic_foreground", foreground(s))

for (typ, name), maker in ((icon, square_logo), (round_icon, round_logo)):
    for d, s in DENS_ICON.items():
        save_png(APP_RES / f"{typ}-{d}", name, maker(s))
    anydpi = APP_RES / f"{typ}-anydpi-v26"
    anydpi.mkdir(parents=True, exist_ok=True)
    (anydpi / f"{name}.xml").write_text(ADAPTIVE)
    print("launcher icon written:", typ, name)

# ---- TV banner ----
for typ, name in banners:
    for d, (w, h) in DENS_BANNER.items():
        save_png(APP_RES / f"{typ}-{d}", name, banner(w, h))
    print("banner written:", typ, name)

# ---- app name ----
pat = re.compile(r'(<string\b[^>]*\bname="app_name"[^>]*>)(.*?)(</string>)', re.S)
count = 0
for f in ROOT.glob("application/**/res/values*/*.xml"):
    if "/build/" in str(f):
        continue
    t = f.read_text(errors="ignore")
    new = pat.sub(lambda m: m.group(1) + APP_NAME + m.group(3), t)
    if new != t:
        f.write_text(new)
        count += 1
print("app_name replaced in", count, "files")

# ---- show labels so leftovers can be found ----
for m in manifests:
    for i, line in enumerate(m.read_text(errors="ignore").splitlines(), 1):
        if "android:label" in line:
            print(f"label {m}:{i}: {line.strip()}")
