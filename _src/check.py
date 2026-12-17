"""Quality gate for new articles in _src/articles/*.json.

Usage:  python3 _src/check.py [slug ...]      (no args = check every new article)
Exit code 1 if any article fails. Run it before every build and push.
"""
import json, os, re, sys, glob, urllib.parse
from bs4 import BeautifulSoup

SRC = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(SRC)
MIN_WORDS = 600
REQUIRED = ["slug", "title", "description", "date", "keyword", "intro", "body_html"]
BANNED = ["lorem", "ipsum", "[להשלים]", "TODO", "XXX", "כמודל שפה", "as an ai"]


def site_paths():
    """Every internal path that exists on the site (folders with index.html)."""
    paths = {"/"}
    for f in glob.glob(os.path.join(SITE, "**", "index.html"), recursive=True):
        rel = os.path.relpath(os.path.dirname(f), SITE)
        if rel.startswith("_src") or rel.startswith("."):
            continue
        paths.add("/" if rel == "." else "/" + rel.replace(os.sep, "/") + "/")
    return paths


def words(text):
    return re.findall(r"[\w\u0590-\u05FF'״׳\"-]+", text)


def check(path, known, slugs_seen):
    errors, a = [], json.load(open(path, encoding="utf-8"))
    for k in REQUIRED:
        if not str(a.get(k, "")).strip():
            errors.append(f"missing field: {k}")
    if errors:
        return a.get("slug", path), errors, {}
    slug, kw = a["slug"], a["keyword"].strip()
    if os.path.basename(path) != f"{slug}.json":
        errors.append("file name must be <slug>.json")
    if not re.fullmatch(r"[\w\u0590-\u05FF]+(?:-[\w\u0590-\u05FF]+)*", slug):
        errors.append("slug: letters/digits joined by single hyphens only")
    if slug in slugs_seen:
        errors.append("slug used twice")
    slugs_seen.add(slug)
    body = BeautifulSoup(a["body_html"], "html.parser")
    text = a["intro"] + " " + body.get_text(" ", strip=True)
    n = len(words(text))
    if n < MIN_WORDS:
        errors.append(f"too short: {n} words (min {MIN_WORDS})")
    if body.find("h1"):
        errors.append("no <h1> in body_html (the page title is the h1)")
    if len(body.find_all("h2")) < 3:
        errors.append("need at least 3 <h2> sections")
    if kw not in a["title"]:
        errors.append(f"keyword '{kw}' missing from title")
    if kw not in a["intro"]:
        errors.append(f"keyword '{kw}' missing from intro (first paragraph)")
    if not 70 <= len(a["description"]) <= 160:
        errors.append(f"description length {len(a['description'])} (want 70-160)")
    if len(a["title"]) > 65:
        errors.append(f"title too long: {len(a['title'])} chars (max 65)")
    internal = []
    for link in body.find_all("a", href=True):
        h = link["href"]
        if h.startswith("https://www.onlineaicourse.co.il"):
            h = h[len("https://www.onlineaicourse.co.il"):] or "/"
        if h.startswith("/"):
            p = urllib.parse.unquote(h.split("#")[0])
            if not p.endswith("/"):
                p += "/"
            if p not in known:
                errors.append(f"internal link to missing page: {p}")
            internal.append(p)
    if not internal:
        errors.append("needs at least 1 internal link")
    if not any(p != "/" for p in internal):
        errors.append("needs at least 1 internal link to another article or page (not only the home page)")
    img, alt = a.get("image", ""), a.get("image_alt", "").strip()
    if not img:
        errors.append("missing hero image (field: image) – every article needs an original AI image")
    else:
        for f in (img, img.rsplit(".", 1)[0] + "-768.jpg"):
            if not os.path.exists(os.path.join(SITE, f.lstrip("/"))):
                errors.append(f"image file not found: {f} (run _src/hero.py)")
    if len(alt) < 25:
        errors.append("image_alt must describe the image in Hebrew (at least 25 characters)")
    elif alt == a["title"]:
        errors.append("image_alt must describe what is in the image, not repeat the title")
    for im in body.find_all("img"):
        if len(im.get("alt", "").strip()) < 10:
            errors.append(f"image in body without descriptive alt: {im.get('src')}")
    low = text.lower()
    for b in BANNED:
        if b.lower() in low:
            errors.append(f"banned text: {b}")
    return slug, errors, {"words": n, "internal_links": len(internal)}


def main():
    files = sorted(glob.glob(os.path.join(SRC, "articles", "*.json")))
    if len(sys.argv) > 1:
        files = [f for f in files if os.path.basename(f)[:-5] in sys.argv[1:]]
    known = site_paths() | {"/" + json.load(open(f, encoding="utf-8"))["slug"] + "/" for f in files}
    known |= {"/" + os.path.basename(f)[:-5] + "/" for f in glob.glob(os.path.join(SRC, "articles", "*.json"))}
    bad, seen = 0, set()
    for f in files:
        slug, errs, stats = check(f, known, seen)
        print(("FAIL " if errs else "OK   ") + slug, stats)
        for e in errs:
            print("     -", e)
        bad += bool(errs)
    print(f"{len(files)} checked, {bad} failed")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
