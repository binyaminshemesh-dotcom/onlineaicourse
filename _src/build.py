"""Builds every page of the static site.

Run from anywhere:  python3 _src/build.py
- WordPress posts (migrated) live in _src/wp/, each at its original URL.
- New articles live in _src/articles/<slug>.json (see _src/README.md).
- index.html is hand-written; only its "latest posts" block is regenerated.
"""
import json, os, re, html, sys, math, urllib.parse, datetime, glob
from bs4 import BeautifulSoup

SRC = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(SRC)
DATA = os.path.join(SRC, "wp")
DOMAIN = "https://www.onlineaicourse.co.il"
PAY = "https://wa.me/972544456795?text=%D7%A9%D7%9C%D7%95%D7%9D%20%D7%9E%D7%A2%D7%95%D7%A0%D7%99%D7%99%D7%9F%20%D7%9C%D7%94%D7%A8%D7%A9%D7%9D%20%D7%9C%D7%A7%D7%95%D7%A8%D7%A1%20Ai%20%D7%90%D7%95%D7%A0%D7%9C%D7%99%D7%99%D7%9F"
WA = "https://wa.me/972544456795"
PER_PAGE = 6
CAT_SLUG = "בינה-מלאכותית"
ACCESS_SLUG = "הצהרת-נגישות"
MONTHS = ["ינואר","פברואר","מרץ","אפריל","מאי","יוני","יולי","אוגוסט","ספטמבר","אוקטובר","נובמבר","דצמבר"]

def esc(s): return html.escape(s or "", quote=True)
def url_of(path):  # "/about/" -> absolute URL, percent-encoded in lower case exactly as WordPress writes it
    return DOMAIN + re.sub(r"%[0-9A-F]{2}", lambda m: m.group().lower(), urllib.parse.quote(path))
def wa_link(text): return WA + "?text=" + urllib.parse.quote(text, safe="")
def heb_date(iso):
    d = datetime.date.fromisoformat(iso[:10]); return f"{d.day} ב{MONTHS[d.month-1]} {d.year}"

WA_SVG = '<svg width="28" height="28" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2Zm0 18.2a8.2 8.2 0 0 1-4.2-1.1l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1 1 12 20.2Zm4.5-6.1c-.2-.1-1.5-.7-1.7-.8-.2-.1-.4-.1-.6.1l-.8 1c-.1.2-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.2-.4.3-.4.8-1.3.1-.2 0-.3 0-.4l-.8-1.9c-.2-.5-.4-.4-.6-.4h-.5a1 1 0 0 0-.7.3 3 3 0 0 0-.9 2.2 5.2 5.2 0 0 0 1.1 2.7 11.8 11.8 0 0 0 4.5 4c1.7.7 2.3.8 3.1.6.5-.1 1.5-.6 1.7-1.2.2-.6.2-1.1.1-1.2l-.4-.2Z"/></svg>'

def layout(path, title, desc, body, og_image=None, og_type="website", extra_head="", noindex=False, main_class="page", crumbs=None, article=None):
    # on articles the WhatsApp links carry the article title, so each lead shows where it came from
    pay = wa_link(f'שלום, קראתי את הכתבה "{article}" ומעוניין להירשם לקורס AI אונליין') if article else PAY
    wa = wa_link(f'שלום, קראתי את הכתבה "{article}" ואשמח לפרטים על הקורס') if article else WA
    canonical = url_of(path) if path else ""
    img = og_image or DOMAIN + "/images/og-default.jpg"
    og = f'\n<meta property="og:image" content="{esc(img)}">' + ('\n<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">' if not og_image else "")
    og += '\n<meta name="twitter:card" content="summary_large_image">'
    if crumbs:
        items = [{"@type": "ListItem", "position": i + 1, "name": n, "item": url_of(u)} for i, (n, u) in enumerate([("ראשי", "/")] + crumbs)]
        extra_head += '\n<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": items}, ensure_ascii=False) + "</script>"
    robots = '\n<meta name="robots" content="noindex">' if noindex else ""
    can = f'\n<link rel="canonical" href="{canonical}">\n<meta property="og:url" content="{canonical}">' if path else ""
    return f'''<!doctype html>
<html lang="he" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">{robots}{can}
<meta property="og:locale" content="he_IL">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">{og}
<meta property="og:site_name" content="קורס Ai אונליין">
<meta name="theme-color" content="#10121A">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Heebo:wght@400;500;700&family=Rubik:wght@600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/css/style.css">{extra_head}
</head>
<body>
<a class="skip-link" href="#main">דלג לתוכן</a>

<header class="site-header">
  <div class="container">
    <a class="logo" href="/" aria-label="קורס AI אונליין – דף הבית">
      <span class="logo__mark" aria-hidden="true">AI</span>
      קורס AI אונליין
    </a>
    <button class="nav-toggle" type="button" aria-expanded="false" aria-controls="main-nav" aria-label="פתיחת תפריט">
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M3 6h18M3 12h18M3 18h18"/></svg>
    </button>
    <nav id="main-nav" class="nav" aria-label="ניווט ראשי">
      <a href="/#modules">תוכן הקורס</a>
      <a href="/about/">אודות</a>
      <a href="/blog/">בלוג</a>
      <a href="/#faq">שאלות נפוצות</a>
      <a href="/contact-us/">צור קשר</a>
      <a class="btn btn--sm" href="{pay}">להרשמה – 690 ₪</a>
    </nav>
  </div>
</header>

<main id="main" class="{main_class}">
{body}
</main>

<footer class="site-footer">
  <div class="container">
    <span>© <span id="year">2026</span> קורס AI אונליין · AI Lectures</span>
    <nav aria-label="קישורי תחתית">
      <a href="/about/">אודות</a>
      <a href="/blog/">בלוג</a>
      <a href="/contact-us/">צור קשר</a>
      <a href="/{ACCESS_SLUG}/">הצהרת נגישות</a>
    </nav>
  </div>
</footer>

<a class="wa-float" href="{wa}" target="_blank" rel="noopener" aria-label="שליחת הודעה בוואטסאפ">{WA_SVG}</a>
<script src="/js/main.js" defer></script>
</body>
</html>
'''

def write(path, content):
    full = os.path.join(SITE, path.strip("/"), "index.html") if not path.endswith(".html") else os.path.join(SITE, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, "w", encoding="utf-8").write(content)

# ---------- data ----------
posts = json.load(open(f"{DATA}/posts.json", encoding="utf-8"))
media = {m["id"]: m for m in json.load(open(f"{DATA}/media.json", encoding="utf-8"))}
heads = json.load(open(f"{DATA}/heads.json", encoding="utf-8"))
ALT = json.load(open(f"{DATA}/alt.json", encoding="utf-8"))  # descriptive alt text per WordPress image id
INTROS = json.load(open(os.path.join(SRC, "intros.json"), encoding="utf-8"))

# new articles written after the migration
for f in sorted(glob.glob(os.path.join(SRC, "articles", "*.json"))):
    a = json.load(open(f, encoding="utf-8"))
    link = DOMAIN + "/" + urllib.parse.quote(a["slug"]) + "/"
    posts.append({"slug": a["slug"], "title": {"rendered": esc(a["title"])}, "content": {"rendered": a["body_html"]},
                  "excerpt": {"rendered": esc(a["description"])}, "date": a["date"], "modified": a.get("modified", a["date"]),
                  "featured_media": 0, "link": link, "hero": a.get("image"), "hero_alt": a.get("image_alt", a["title"])})
    heads[link] = {"title": a.get("seo_title") or f'{a["title"]} - קורס Ai אונליין', "desc": a["description"]}
    INTROS[a["slug"]] = a["intro"]
posts.sort(key=lambda p: p["date"], reverse=True)

def local_img(u):
    return urllib.parse.unquote(urllib.parse.urlparse(u).path) if u else None
def img_for(p, size="medium_large"):
    if p.get("hero"):  # new articles: one 1600x900 image (plus a 768px copy for cards)
        if size == "medium_large":
            small = p["hero"].rsplit(".", 1)[0] + "-768.jpg"
            if os.path.exists(os.path.join(SITE, small.lstrip("/"))):
                return small, 768, 432, p["hero_alt"]
        return p["hero"], 1600, 900, p["hero_alt"]
    m = media.get(p["featured_media"])
    if not m: return None, None, None, None
    full = m["source_url"]; s = m.get("media_details", {}).get("sizes", {})
    pick = s.get(size) or s.get("large") or {"source_url": full, "width": m["media_details"].get("width"), "height": m["media_details"].get("height")}
    return local_img(pick["source_url"]), pick.get("width"), pick.get("height"), ALT.get(str(m["id"])) or m.get("alt_text") or ""
def path_of(p): return "/" + urllib.parse.unquote(p["slug"]) + "/"
def title_of(p): return html.unescape(BeautifulSoup(p["title"]["rendered"], "html.parser").get_text()) or "קורס AI למתחילים"
def excerpt_of(p, n=150):
    t = BeautifulSoup(p["excerpt"]["rendered"], "html.parser").get_text(" ", strip=True)
    t = re.sub(r"\s*\[…\]|\s*\[&hellip;\]", "", html.unescape(t))
    return (t[:n].rsplit(" ", 1)[0] + "…") if len(t) > n else t

def clean_content(h):
    s = BeautifulSoup(h, "html.parser")
    for t in s.find_all(True):
        if t.name == "iframe":
            src = t.get("src", "")
            wrap = s.new_tag("div", attrs={"class": "embed"})
            t.attrs = {"src": src, "title": t.get("title", "וידאו"), "loading": "lazy", "allowfullscreen": "", "allow": "autoplay; fullscreen; picture-in-picture"}
            t.wrap(wrap); continue
        keep = {k: v for k, v in t.attrs.items() if k in ("href", "target", "rel") or (t.name == "div" and k == "class" and v == ["embed"])}
        t.attrs = keep
        if t.name == "a" and t.get("target") == "_blank": t["rel"] = "noopener"
        if t.name == "h1": t.name = "h2"
        if t.name == "a" and t.get("href", "").startswith(DOMAIN):
            t["href"] = t["href"][len(DOMAIN):] or "/"
    for p in s.find_all("p"):
        if not p.get_text(strip=True).replace("\xa0", "") and not p.find(True): p.decompose()
    for fig in s.find_all("figure"): fig.unwrap()
    for d in s.find_all("div"):
        if d.get("class") != ["embed"]: d.unwrap()
    out = str(s)
    return re.sub(r"\n{3,}", "\n\n", out).strip()

def card(p, h="h2"):
    src, w, hgt, alt = img_for(p)
    img = (f'<div class="post-card__img"><img src="{esc(src)}" alt="{esc(alt or "תמונה לכתבה: " + title_of(p))}" width="{w}" height="{hgt}" loading="lazy"></div>'
           if src else '<div class="post-card__img post-card__img--empty" aria-hidden="true">AI</div>')
    ex = excerpt_of(p)
    return f'''<a class="post-card" href="{esc(path_of(p))}">
  {img}
  <div class="post-card__body">
    <time datetime="{p["date"][:10]}">{heb_date(p["date"])}</time>
    <{h}>{esc(title_of(p))}</{h}>
    {f"<p>{esc(ex)}</p>" if ex else ""}
  </div>
</a>'''

def pagination(base, cur, total):
    def href(n): return base if n == 1 else f"{base}page/{n}/"
    parts = []
    if cur > 1: parts.append(f'<a href="{esc(href(cur-1))}" rel="prev">→ הקודם</a>')
    for n in range(1, total + 1):
        parts.append(f'<span aria-current="page">{n}</span>' if n == cur else f'<a href="{esc(href(n))}">{n}</a>')
    if cur < total: parts.append(f'<a href="{esc(href(cur+1))}" rel="next">הבא ←</a>')
    return '<nav class="pagination" aria-label="עמודי הבלוג">' + "".join(parts) + "</nav>"

# ---------- posts ----------

all_paths = []
for i, p in enumerate(posts):
    path = path_of(p); t = title_of(p); hd = heads.get(p["link"], {})
    src, w, hgt, alt = img_for(p, "large")
    hero = f'<div class="post-hero"><img src="{esc(src)}" alt="{esc(alt or t)}" width="{w}" height="{hgt}"></div>' if src else ""
    related = [q for q in posts if q is not p][:0] or (posts[i+1:i+4] if i + 4 <= len(posts) else posts[max(0, i-3):i])
    ld = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": t, "datePublished": p["date"], "dateModified": p["modified"],
          "author": {"@type": "Person", "name": "בנימין שמש"}, "publisher": {"@type": "Organization", "name": "AI Lectures"},
          "mainEntityOfPage": url_of(path), "inLanguage": "he"}
    if src: ld["image"] = DOMAIN + urllib.parse.quote(src)
    body = f'''<article data-article="{esc(t)}">
  <nav class="breadcrumbs" aria-label="פירורי לחם"><a href="/">ראשי</a> › <a href="/blog/">בלוג</a></nav>
  <h1>{esc(t)}</h1>
  <p class="post-meta"><time datetime="{p["date"][:10]}">{heb_date(p["date"])}</time> · בנימין שמש</p>
  {hero}
  <div class="prose">
{(f'<p class="lead-answer">{esc(INTROS[urllib.parse.unquote(p["slug"])])}</p>' + chr(10)) if urllib.parse.unquote(p["slug"]) in INTROS else ""}{clean_content(p["content"]["rendered"])}
  </div>
  <aside class="post-cta">
    <div><h2>רוצים ליצור תוכן עם AI בעצמכם?</h2><p>קורס מעשי, שיעורים מוקלטים, ליווי ועדכונים לכל החיים.</p></div>
    <a class="btn" href="/">לפרטים על הקורס – 690 ₪</a>
  </aside>
</article>
<section class="related" aria-labelledby="rel-h">
  <h2 id="rel-h">עוד מהבלוג</h2>
  <div class="post-grid">{"".join(card(q, "h3") for q in related)}</div>
</section>'''
    extra = '\n<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>"
    write(path, layout(path, hd.get("title") or t, hd.get("desc") or excerpt_of(p, 155), body,
                       og_image=(DOMAIN + urllib.parse.quote(src)) if src else None, og_type="article", extra_head=extra,
                       crumbs=[("בלוג", "/blog/"), (t, path)], article=t))
    all_paths.append((path, p["modified"][:10], "0.6"))

# ---------- blog + category archives ----------
total = math.ceil(len(posts) / PER_PAGE)
for base, h1, title, desc in [
    ("/blog/", "בלוג", "בלוג AI בינה מלאכותית", "בבלוג שלנו תמצאו שפע של כתבות וטיפים בנושא בינה מלאכותית"),
    (f"/category/{CAT_SLUG}/", "בינה מלאכותית", "בינה מלאכותית - קורס Ai אונליין", "כל מה שקשור לבינה מלאכותית"),
]:
    for n in range(1, total + 1):
        chunk = posts[(n-1)*PER_PAGE: n*PER_PAGE]
        path = base if n == 1 else f"{base}page/{n}/"
        page_t = title if n == 1 else f"{title} - עמוד {n}"
        body = f'''<h1>{h1}</h1>
<p class="section-lead" style="margin-bottom:0">{esc(desc)}.</p>
<div class="post-grid">{"".join(card(q) for q in chunk)}</div>
{pagination(base, n, total)}'''
        write(path, layout(path, page_t, desc, body, main_class="page page--wide", crumbs=[(h1, base)] + ([(f"עמוד {n}", path)] if n > 1 else [])))
        if base == "/blog/": all_paths.append((path, None, "0.7" if n == 1 else "0.4"))

# ---------- simple pages ----------
write("/about/", layout("/about/", "אודות - קורס Ai אונליין",
  'אתר הקורס הוקם ע"י חברת Ai Lectures במטרה לענות על צורך גובר של הנגשת תחום הבינה המלאכותית לקהל הרחב.', f'''
  <div class="about">
    <div class="about__photo">
      <picture>
        <source srcset="/images/binyamin-shemesh.webp" type="image/webp">
        <img src="/images/binyamin-shemesh.jpg" alt="בנימין שמש, מרצה הקורס" width="760" height="950">
      </picture>
    </div>
    <div class="about__text">
  <span class="eyebrow">אודות</span>
  <h1>על הקורס</h1>
  <p>אתר הקורס הוקם ע"י חברת Ai Lectures במטרה לענות על צורך גובר של הנגשת תחום הבינה המלאכותית לקהל הרחב.</p>
  <p>הקורס מועבר אישית ע"י בעלי החברה, בנימין שמש, מתוך רצון לתת אפשרות לכל מי שרוצה ללמוד את תחום ה־AI לקבל את התכנים הכי מעודכנים ובמחיר שווה לכל כיס.</p>
  <h2>מה מיוחד אצלנו?</h2>
  <ul>
    <li>מחיר נגיש – כדי שכל אחד יוכל ללמוד</li>
    <li>עדכונים שוטפים לתוכנות הנלמדות, ללא עלות נוספת</li>
    <li>גישה לקורס 24/7, מכל מכשיר</li>
    <li>ליווי ותמיכה בוואטסאפ ובמייל</li>
  </ul>
  <p style="margin-top:32px"><a class="btn" href="{PAY}">להרשמה לקורס – 690 ₪</a></p>
    </div>
  </div>''', main_class="page page--wide", crumbs=[("אודות", "/about/")]))
all_paths.append(("/about/", None, "0.6"))

write("/contact-us/", layout("/contact-us/", "צור קשר - קורס Ai אונליין", "שלחו לנו הודעה", f'''
  <h1>צור קשר</h1>
  <p>יש שאלה על הקורס? שלחו לנו הודעה בוואטסאפ ונחזור אליכם.</p>
  <p style="margin-top:28px"><a class="btn" href="{WA}" target="_blank" rel="noopener">שליחת הודעה בוואטסאפ</a></p>
  <p style="margin-top:20px">או בטלפון: <a href="tel:+972544456795">054-4456795</a></p>''', crumbs=[("צור קשר", "/contact-us/")]))
all_paths.append(("/contact-us/", None, "0.5"))

write(f"/{ACCESS_SLUG}/", layout(f"/{ACCESS_SLUG}/", "הצהרת נגישות - קורס Ai אונליין",
  'אנו לא מחוייבים עפ"י חוק להנגיש את האתר. יחד עם זאת אנו בשלבי הנגשתו.', f'''
  <h1>הצהרת נגישות</h1>
  <p>אנו לא מחוייבים עפ"י חוק להנגיש את האתר. יחד עם זאת, אנו פועלים להנגשתו לכלל הגולשים.</p>
  <h2>מה הונגש באתר</h2>
  <ul>
    <li>תפריט נגישות (הכפתור בפינה השמאלית התחתונה): הגדלת טקסט, ניגודיות גבוהה, גווני אפור, הדגשת קישורים, גופן קריא, ריווח שורות ועצירת אנימציות</li>
    <li>מבנה סמנטי עם כותרות, אזורי ניווט וקישור "דלג לתוכן"</li>
    <li>ניווט מלא במקלדת וסימון פוקוס בולט</li>
    <li>ניגודיות צבעים ברמה AA לפי WCAG 2.1</li>
    <li>התאמה למסכים בכל גודל ותמיכה בהגדלת טקסט</li>
    <li>כיבוד הגדרת "הפחתת תנועה" של מערכת ההפעלה</li>
  </ul>
  <h2>נתקלתם בבעיה?</h2>
  <p>נשמח לשמוע ולתקן: <a href="{WA}" target="_blank" rel="noopener">וואטסאפ</a> או <a href="tel:+972544456795">054-4456795</a>.</p>''', crumbs=[("הצהרת נגישות", f"/{ACCESS_SLUG}/")]))
all_paths.append((f"/{ACCESS_SLUG}/", None, "0.3"))

write("404.html", layout(None, "העמוד לא נמצא | קורס AI אונליין", "העמוד שחיפשתם לא נמצא.", '''
  <h1>העמוד לא נמצא</h1>
  <p>ייתכן שהקישור השתנה. אפשר לחזור לדף הבית או לבלוג.</p>
  <p style="margin-top:24px;display:flex;gap:12px;flex-wrap:wrap"><a class="btn" href="/">לדף הבית</a> <a class="btn" href="/blog/">לבלוג</a></p>''', noindex=True))

# ---------- latest posts on the home page ----------
ip = os.path.join(SITE, "index.html"); ih = open(ip, encoding="utf-8").read()
latest = '<div class="post-grid">' + "".join(card(q, "h3") for q in posts[:3]) + '</div>'
ih = re.sub(r"<!--LATEST-->.*?<!--/LATEST-->", "<!--LATEST-->" + latest + "<!--/LATEST-->", ih, flags=re.S)
open(ip, "w", encoding="utf-8").write(ih)

# ---------- llms.txt ----------
L = ["# קורס AI אונליין", "",
     "> קורס אונליין מעשי בעברית ליצירת תוכן עם בינה מלאכותית: טקסטים (ChatGPT), תמונות, וידאו ומוזיקה. שיעורים מוקלטים, גישה 24/7, ליווי בוואטסאפ ועדכונים שוטפים ללא עלות נוספת. מחיר: 690 ₪. ההרשמה בוואטסאפ 054-4456795.", "",
     "הקורס מועבר על ידי בנימין שמש, בעלים של AI Lectures – חברת הרצאות וסדנאות בינה מלאכותית בישראל. מתאים למתחילים בלי ניסיון קודם: נדרשת היכרות בסיסית עם מחשב ואנגלית בסיסית.", "",
     "## מבנה הקורס", "",
     "- מודול 1 – עבודה עמוקה עם ChatGPT: פרומפטים, תוכן שיווקי, תסריטים, ניתוח נתונים",
     "- מודול 2 – יצירת תמונות ב־AI: תמונות מותאמות מותג ושילוב בקמפיינים",
     "- מודול 3 – וידאו ורשתות חברתיות: וידאו מתמונה או מטקסט, עריכה ואנימציה",
     "- מודול 4 – מוזיקה ב־AI: טרקים מקוריים ומוזיקת רקע לפרסומות",
     "- בונוסים: חוברת פרומפטים, מדריך ליצירת פודקאסט ב־AI, מצגות מקצועיות", "",
     "## עמודים עיקריים", "",
     f"- [דף הבית]({url_of('/')}): פרטי הקורס, מחיר, שאלות נפוצות והרשמה",
     f"- [אודות]({url_of('/about/')}): על הקורס והמרצה",
     f"- [צור קשר]({url_of('/contact-us/')}): וואטסאפ וטלפון",
     f"- [בלוג]({url_of('/blog/')}): מדריכים וכתבות על בינה מלאכותית", "",
     "## כתבות", ""]
for p in posts:
    hd = heads.get(p["link"], {})
    L.append(f"- [{title_of(p)}]({url_of(path_of(p))}): {(hd.get('desc') or excerpt_of(p, 150)).strip()}")
open(os.path.join(SITE, "llms.txt"), "w", encoding="utf-8").write("\n".join(L) + "\n")

bots = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "Claude-User", "PerplexityBot", "Perplexity-User", "Google-Extended", "Applebot-Extended", "CCBot", "Bingbot"]
open(os.path.join(SITE, "robots.txt"), "w", encoding="utf-8").write(
    "User-agent: *\nAllow: /\n\n# סורקי בינה מלאכותית – מורשים במפורש\n" +
    "".join(f"User-agent: {b}\nAllow: /\n\n" for b in bots) +
    f"Sitemap: {DOMAIN}/sitemap.xml\n")

# ---------- sitemap ----------
items = [("/", None, "1.0")] + all_paths
xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
for pth, mod, pr in items:
    xml.append(f"  <url><loc>{esc(url_of(pth))}</loc>{f'<lastmod>{mod}</lastmod>' if mod else ''}<priority>{pr}</priority></url>")
xml.append("</urlset>")
open(os.path.join(SITE, "sitemap.xml"), "w", encoding="utf-8").write("\n".join(xml) + "\n")
print("posts", len(posts), "archive pages", total, "urls in sitemap", len(items))
