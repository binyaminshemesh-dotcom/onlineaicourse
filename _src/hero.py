"""Turn a downloaded AI image into the article's hero image (1600x900 + 768x432 JPEG).

Usage:  python3 _src/hero.py <downloaded.png> <english-file-name> <article-slug> "<alt text in Hebrew>"
Example: python3 _src/hero.py /tmp/x.png learn-ai-fast כמה-זמן-לוקח-ללמוד-ai "אישה ליד מחשב נייד..."
Writes images/articles/<name>.jpg and <name>-768.jpg and sets "image" and "image_alt" in the article JSON.
"""
import json, os, re, sys
from PIL import Image

SRC = os.path.dirname(os.path.abspath(__file__)); SITE = os.path.dirname(SRC)
src, name, slug, alt = sys.argv[1:5]
assert re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name), "file name: lowercase english words joined by hyphens"
im = Image.open(src).convert("RGB")
w, h = im.size
if w / h > 16 / 9:
    nw = int(h * 16 / 9); im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
else:
    nh = int(w * 9 / 16); im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
out = os.path.join(SITE, "images", "articles"); os.makedirs(out, exist_ok=True)
im.resize((1600, 900), Image.LANCZOS).save(os.path.join(out, f"{name}.jpg"), quality=82, optimize=True, progressive=True)
im.resize((768, 432), Image.LANCZOS).save(os.path.join(out, f"{name}-768.jpg"), quality=80, optimize=True, progressive=True)
p = os.path.join(SRC, "articles", f"{slug}.json")
a = json.load(open(p, encoding="utf-8")); a["image"] = f"/images/articles/{name}.jpg"; a["image_alt"] = alt
json.dump(a, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ok", a["image"])
