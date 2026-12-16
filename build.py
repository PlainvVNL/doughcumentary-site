#!/usr/bin/env python3
"""Static site builder for doughcumentary.com

Usage:
  python3 build.py                 -> dist/  (production, clean URLs, only posts dated <= today KST)
  python3 build.py --preview       -> preview/ (links end with index.html, all posts shown)
"""
import argparse, datetime, hashlib, html, os, re, shutil, sys

SITE = "https://doughcumentary.com"
FB = "https://www.facebook.com/doughcumentary"
NAME = "Doughcumentary"
TAGLINE = "Flour, water, salt, yeast. And time."
DESC = "วิทยาศาสตร์ของโดพิซซ่านาโปลี อธิบายให้เข้าใจง่าย เรียนรู้ไปพร้อมกันทีละเรื่อง"
ROOT = os.path.dirname(os.path.abspath(__file__))
CSS_VER = hashlib.sha1(open(os.path.join(ROOT, "assets", "style.css"), "rb").read()).hexdigest()[:10]
TH_MONTHS = ["มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน", "พฤษภาคม", "มิถุนายน",
             "กรกฎาคม", "สิงหาคม", "กันยายน", "ตุลาคม", "พฤศจิกายน", "ธันวาคม"]

CURRICULUM = [
    ("L0", "สไตล์ของพิซซ่า", "Pizza styles"),
    ("L1", "วัตถุดิบ", "แป้ง น้ำ เกลือ ยีสต์"),
    ("L2", "สูตรโดและเบเกอร์เปอร์เซ็นเทจ", "Baker's percentage"),
    ("L3", "ขั้นตอนการเตรียมโด", "ผสม นวด พับ"),
    ("L4", "การหมักและการบ่มแป้งโด", "Fermentation & maturation"),
    ("L5", "พรีเฟอร์เมนต์", "Poolish และ biga"),
    ("L6", "ขึ้นรูปและอบ", "ยืดโด เตา อุณหภูมิ"),
    ("L7", "หน้าพิซซ่า", "Toppings"),
    ("L8", "ปัญหาต่าง ๆ", "Troubleshooting"),
]
CURRENT_LEVEL = "L1"


EN_MONTHS = ["January", "February", "March", "April", "May", "June", "July",
             "August", "September", "October", "November", "December"]


def thai_date(iso):
    y, m, d = map(int, iso.split("-"))
    return f"{d} {EN_MONTHS[m-1]} {y}"


def esc(s):
    return html.escape(s, quote=True)


def parse_post(path):
    raw = open(path, encoding="utf-8").read()
    head, body = raw.split("\n---\n", 1)
    meta = {}
    for line in head.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    lines = [l.rstrip() for l in body.splitlines()]
    # drop signature
    while lines and (not lines[-1].strip() or lines[-1].strip() == "— Doughcumentary"):
        lines.pop()
    sources = credit = ""
    tags = []
    kept = []
    for l in lines:
        s = l.strip()
        if s.startswith("ที่มา:"):
            s = s[len("ที่มา:"):].strip()
            if "ภาพประกอบ:" in s:
                s, credit = s.split("ภาพประกอบ:", 1)
                s = s.strip(" ·")
                credit = credit.strip()
            sources = s
            continue
        if s.startswith("#") and all(t.startswith("#") for t in s.split()):
            tags = [t.lstrip("#") for t in s.split()]
            continue
        kept.append(l)
    # title
    i = 0
    while not kept[i].strip():
        i += 1
    title = kept[i].strip().strip("“”")
    rest = kept[i + 1:]
    # sections split by divider lines
    sections, cur = [], []
    for l in rest:
        if re.fullmatch(r"—{3,}", l.strip()):
            sections.append(cur)
            cur = []
        else:
            cur.append(l)
    sections.append(cur)
    out = []
    for si, sec in enumerate(sections):
        while sec and not sec[0].strip():
            sec = sec[1:]
        h2 = None
        if sec and sec[0].strip().startswith("“") and sec[0].strip().endswith("”"):
            h2 = sec[0].strip().strip("“”")
            sec = sec[1:]
        out.append((h2, sec))
    # defaults so that automated posts need only: date, image, level, topic
    meta.setdefault("slug", meta.get("date", ""))
    m = re.search(r"/photos/(\d+)/", meta.get("image", ""))
    if m:
        meta.setdefault("image_id", m.group(1))
    meta["level"] = meta.get("level", "").strip(" :")
    if not re.fullmatch(r"L\d", meta["level"]):
        meta["level"] = ""
    meta["topic"] = meta.get("topic", "").strip(" :")
    if not meta.get("description"):
        intro = [l.strip() for l in (out[0][1] if out else []) if l.strip()]
        text = " ".join(intro[:3])
        meta["description"] = text[:140].rstrip() + ("…" if len(text) > 140 else "")
    return dict(meta=meta, title=title, sections=out, sources=sources, credit=credit, tags=tags)


def render_block(lines):
    """lines: list of raw lines for one section -> html string, plus detects last paragraph."""
    blocks, cur = [], []
    for l in lines:
        if not l.strip():
            if cur:
                blocks.append(cur)
                cur = []
        else:
            cur.append(l.strip())
    if cur:
        blocks.append(cur)
    parts = []
    for b in blocks:
        para, items = [], []

        def flush_p():
            if para:
                parts.append("<p>" + esc(" ".join(para)) + "</p>")
                para.clear()

        def flush_l():
            if items:
                parts.append("<ul>" + "".join(f"<li>{esc(x)}</li>" for x in items) + "</ul>")
                items.clear()

        for l in b:
            if l.startswith("- "):
                flush_p()
                items.append(l[2:].strip())
            else:
                flush_l()
                para.append(l)
        flush_p()
        flush_l()
    return parts


def slugify_id(s, n):
    return f"s{n}"


# Glossary: first mention of each term in an article gets a definition on hover/tap.
# (pattern, definition) — longer/more specific patterns first. Keep definitions verified.
GLOSSARY = [
    (r"\bhydration\b", "สัดส่วนน้ำเทียบกับน้ำหนักแป้ง เช่น แป้ง 1,000 กรัม น้ำ 700 กรัม คือ 70%"),
    (r"ค่า W", "ตัวเลขบอกความแข็งแรงของแป้ง ได้จากการทดสอบด้วยเครื่อง alveograph ยิ่งสูง โดยิ่งทนการหมักนาน"),
    (r"กลูเตนิน", "โปรตีนในแป้งสาลีที่ให้ความเหนียวและความยืดหยุ่นกับโด"),
    (r"กลิอาดิน", "โปรตีนในแป้งสาลีที่ให้ความยืดและความหนืดกับโด"),
    (r"กลูเต็น", "เครือข่ายโปรตีนที่ทำให้โดยืดและกักแก๊สได้ เกิดเมื่อกลิอาดินกับกลูเตนินเจอน้ำและแรงนวด"),
    (r"\bpreferment\b|พรีเฟอร์เมนต์", "ส่วนผสมแป้ง น้ำ และยีสต์ที่หมักไว้ล่วงหน้า ก่อนนำไปผสมโดหลัก เช่น biga และ poolish"),
    (r"\bbiga\b", "preferment แบบน้ำน้อย ลักษณะร่วนและค่อนข้างแข็ง"),
    (r"\bpoolish\b", "preferment แบบเหลว ใช้น้ำกับแป้งน้ำหนักเท่ากัน"),
    (r"เบอร์ 00|Tipo 00", "เกรดแป้งอิตาลีที่สีละเอียดที่สุด เลข 00 บอกระดับการสี (ปริมาณเถ้า) ไม่ได้บอกปริมาณโปรตีน"),
    (r"\bAVPN\b", "Associazione Verace Pizza Napoletana สมาคมที่กำหนดมาตรฐานพิซซ่านาโปลีแบบดั้งเดิม"),
    (r"\bplasmolysis\b", "การที่เซลล์หดตัวเพราะเสียน้ำออกไปสู่สารละลายที่เข้มข้นกว่า เช่น น้ำเกลือ"),
    (r"baker&#x27;s percentage|baker's percentage", "วิธีเขียนสูตรที่คิดทุกส่วนผสมเป็นเปอร์เซ็นต์ของน้ำหนักแป้ง โดยให้แป้งเป็น 100%"),
    (r"\bcornicione\b", "ขอบพิซซ่าที่พองขึ้นระหว่างอบ"),
]


def add_glossary(body_html):
    """Wrap the first mention of each glossary term in paragraphs/lists (not headings or the CTA)."""
    tokens = re.split(r"(<h2[^>]*>.*?</h2>|<aside.*?</aside>|<[^>]+>)", body_html, flags=re.S)
    used, n = set(), 0
    for i, tok in enumerate(tokens):
        if not tok or tok.startswith("<"):
            continue
        hits = []  # (start, end, definition) on the original text only
        for gi, (pat, definition) in enumerate(GLOSSARY):
            if gi in used:
                continue
            for m in re.finditer(pat, tok):
                if any(m.start() < e and s0 < m.end() for s0, e, _ in hits):
                    continue
                hits.append((m.start(), m.end(), definition))
                used.add(gi)
                break
        if not hits:
            continue
        out, pos = [], 0
        for s0, e, definition in sorted(hits):
            n += 1
            out.append(tok[pos:s0])
            out.append(f'<span class="term" tabindex="0" aria-describedby="g{n}">{tok[s0:e]}'
                       f'<span class="tip" role="tooltip" id="g{n}">{esc(definition)}</span></span>')
            pos = e
        out.append(tok[pos:])
        tokens[i] = "".join(out)
    return "".join(tokens)


def render_article_body(post):
    html_parts, toc = [], []
    n = 0
    last_idx = len(post["sections"]) - 1
    for idx, (h2, lines) in enumerate(post["sections"]):
        parts = render_block(lines)
        if h2:
            n += 1
            sid = f"s{n}"
            toc.append((sid, h2))
            html_parts.append(f'<h2 id="{sid}">{esc(h2)}</h2>')
        if idx == last_idx and parts and idx > 0:
            # closing section: last paragraph is the call-to-action question
            cta = parts.pop()
            html_parts.extend(parts)
            cta_text = re.sub(r"</?p>", "", cta)
            html_parts.append(f'<aside class="cta"><p>{cta_text}</p><a class="btn" href="{FB}" rel="noopener">เล่าให้ฟังที่เพจ Facebook</a></aside>')
        else:
            html_parts.extend(parts)
    return add_glossary("\n".join(html_parts)), toc


def intro_text(post):
    for h2, lines in post["sections"][:1]:
        parts = render_block(lines)
        return re.sub(r"<[^>]+>", "", " ".join(parts))
    return ""


def layout(title, body, *, root, canonical, description, og_image=None, jsonld="", nav_active="", ext=""):
    nav = [("articles/" + ext, "บทความ", "articles"), ("about/" + ext, "เกี่ยวกับ", "about")]
    nav_html = "".join(
        f'<a href="{root}{h}"{" aria-current=\"page\"" if k == nav_active else ""}>{t}</a>' for h, t, k in nav)
    og = f'<meta property="og:image" content="{esc(og_image)}">' if og_image else ""
    full_title = title if title == NAME else f"{title} · {NAME}"
    return f"""<!doctype html>
<html lang="th">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{esc(canonical)}">
<meta property="og:type" content="{'article' if og_image else 'website'}">
<meta property="og:site_name" content="{NAME}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:locale" content="th_TH">
{og}
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{root}assets/favicon.svg" type="image/svg+xml">
<link rel="preload" href="{root}assets/fonts/ibm-plex-sans-thai-thai-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{root}assets/style.css?v={CSS_VER}">
{jsonld}
</head>
<body>
<a class="skip" href="#main">ข้ามไปที่เนื้อหา</a>
<header class="site-header">
  <div class="wrap bar">
    <a class="brand" href="{root}{'index.html' if ext else ''}">Dough<span>cumentary</span></a>
    <nav aria-label="เมนูหลัก">{nav_html}<a href="{FB}" rel="noopener">Facebook</a></nav>
  </div>
</header>
<main id="main">
{body}
</main>
<footer class="site-footer">
  <div class="wrap foot">
    <p>© {datetime.date.today().year} Doughcumentary<br><span>{TAGLINE}</span></p>
    <p class="foot-links"><a href="{root}articles/{ext}">บทความทั้งหมด</a><a href="{root}about/{ext}">เกี่ยวกับเพจ</a><a href="mailto:contact@doughcumentary.com">ติดต่อ</a><a href="{FB}" rel="noopener">Facebook</a></p>
  </div>
</footer>
</body>
</html>
"""


def tag_html(p):
    lv, tp = p['meta'].get('level', ''), p['meta'].get('topic', '')
    if not (lv or tp):
        return ""
    return f'<span class="tag">{esc(lv)}</span> {esc(tp)}' if lv else esc(tp)


def card(p, root, ext, big=False):
    href = f"{root}articles/{p['slug']}/{ext}"
    return f"""<li class="entry">
  <a href="{href}">
    <span class="entry-text">
      <span class="entry-meta">{tag_html(p)}<time datetime="{p['date']}">{thai_date(p['date'])}</time></span>
      <span class="entry-title">{esc(p['title'])}</span>
      <span class="entry-desc">{esc(p['meta'].get('description',''))}</span>
    </span>
    <img src="{esc(p['image'])}" alt="" loading="lazy" width="240" height="160">
  </a>
</li>"""


def build(preview, include_future, out_dir):
    ext = "index.html" if preview else ""
    today = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=9)).strftime("%Y-%m-%d")
    posts = []
    cdir = os.path.join(ROOT, "content")
    for fn in sorted(os.listdir(cdir)):
        if not fn.endswith(".txt"):
            continue
        p = parse_post(os.path.join(cdir, fn))
        p["slug"] = p["meta"]["slug"]
        p["date"] = p["meta"]["date"]
        p["image"] = p["meta"]["image"]
        p["file"] = fn
        if not include_future and p["date"] > today:
            continue
        posts.append(p)
    posts.sort(key=lambda p: (p["date"], p["file"]), reverse=True)

    if os.path.exists(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir)
    shutil.copytree(os.path.join(ROOT, "assets"), os.path.join(out_dir, "assets"))

    def write(rel, content):
        full = os.path.join(out_dir, rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        open(full, "w", encoding="utf-8").write(content)

    # articles
    for i, p in enumerate(posts):
        body_html, toc = render_article_body(p)
        root = "../../"
        toc_html = ""
        if len(toc) >= 3:
            toc_html = '<nav class="toc" aria-label="ในบทความนี้"><p class="toc-title">ในบทความนี้</p><ol>' + "".join(
                f'<li><a href="#{sid}">{esc(t)}</a></li>' for sid, t in toc) + "</ol></nav>"
        credit = ""
        if p["credit"]:
            name = p["credit"].split("/")[0].strip()
            pid = p["meta"].get("image_id", "")
            link = f"https://www.pexels.com/photo/{pid}/" if pid else "https://www.pexels.com/"
            credit = f'<figcaption>ภาพประกอบ: {esc(name)} / <a href="{link}" rel="noopener">Pexels</a></figcaption>'
        src = f'<p class="sources"><strong>ที่มา:</strong> {esc(p["sources"])}</p>' if p["sources"] else ""
        lvl = f"{p['meta'].get('level','')} · {p['meta'].get('topic','')}".strip(" ·")
        newer = posts[i - 1] if i > 0 else None
        older = posts[i + 1] if i + 1 < len(posts) else None
        pn = '<nav class="pn">'
        pn += f'<a class="prev" href="{root}articles/{older["slug"]}/{ext}"><small>บทความก่อนหน้า</small>{esc(older["title"])}</a>' if older else "<span></span>"
        pn += f'<a class="next" href="{root}articles/{newer["slug"]}/{ext}"><small>บทความถัดไป</small>{esc(newer["title"])}</a>' if newer else "<span></span>"
        pn += "</nav>"
        body = f"""<article class="wrap narrow article">
  <p class="entry-meta"><a href="{root}articles/{ext}">Dough School</a>{tag_html(p)}<time datetime="{p['date']}">{thai_date(p['date'])}</time></p>
  <h1>{esc(p['title'])}</h1>
  <figure class="hero"><img src="{esc(p['image'])}" alt="" width="1280" height="853">{credit}</figure>
  {toc_html}
  <div class="prose">
{body_html}
  </div>
  {src}
  {pn}
</article>"""
        url = f"{SITE}/articles/{p['slug']}/"
        ld = ('<script type="application/ld+json">{"@context":"https://schema.org","@type":"Article",'
              f'"headline":"{p["title"].replace(chr(34), "")}","datePublished":"{p["date"]}",'
              f'"image":"{p["image"]}","inLanguage":"th",'
              f'"author":{{"@type":"Organization","name":"{NAME}"}},'
              f'"publisher":{{"@type":"Organization","name":"{NAME}"}},'
              f'"mainEntityOfPage":"{url}"}}</script>')
        write(f"articles/{p['slug']}/index.html",
              layout(p["title"], body, root=root, canonical=url,
                     description=p["meta"].get("description", DESC), og_image=p["image"],
                     jsonld=ld, nav_active="articles", ext=ext))

    # articles index
    root = "../"
    cards = "\n".join(card(p, root, ext) for p in posts)
    body = f"""<section class="wrap narrow page">
  <h1 class="page-title">บทความทั้งหมด</h1>
  <p class="lede">เล่าทีละเรื่อง เรียงตามลำดับที่เรียนรู้ ตั้งแต่ส่วนผสมไปจนถึงการอบ</p>
  <ul class="entries">{cards}</ul>
</section>"""
    write("articles/index.html", layout("บทความทั้งหมด", body, root=root, canonical=f"{SITE}/articles/",
                                        description=DESC, nav_active="articles", ext=ext))

    # home
    root = ""
    latest = "\n".join(card(p, root, ext) for p in posts[:5])
    steps = "".join(
        f'<li><span class="dot" aria-hidden="true"></span><span class="lv">{lv}</span>'
        f'<strong>{esc(t)}</strong><small>{esc(sub)}</small></li>'
        for lv, t, sub in CURRICULUM)
    body = f"""<section class="wrap narrow intro">
  <h1 class="motto"><span>Flour, water, salt, yeast.</span> <span class="later">And time.</span></h1>
  <p class="lede">ส่วนผสมมีแค่สี่อย่าง ที่เหลือคือเวลา และความเข้าใจ</p>
</section>
<section class="wrap narrow block" aria-labelledby="latest">
  <div class="block-head"><h2 id="latest">บทความล่าสุด</h2><a href="{root}articles/{ext}">ดูทั้งหมด</a></div>
  <ul class="entries">{latest}</ul>
</section>
<section class="wrap narrow block" aria-labelledby="school">
  <h2 id="school">Dough School</h2>
  <p class="lede small">เนื้อหาเรียงเป็นลำดับ เรื่องหนึ่งต่อยอดจากเรื่องก่อนหน้า ถ้าเพิ่งเริ่ม แนะนำให้อ่านจาก L0</p>
  <ol class="path">{steps}</ol>
</section>"""
    write("index.html", layout(NAME, body, root=root, canonical=f"{SITE}/", description=DESC, ext=ext))

    # about
    root = "../"
    body = f"""<section class="wrap narrow article">
  <h1>เกี่ยวกับเพจ</h1>
  <div class="prose">
    <p>เราเป็นคนทำพิซซ่าที่บ้านและเรียนรู้ด้วยตัวเอง ไม่ใช่เชฟมืออาชีพ เพจนี้เลยเป็นบันทึกของคนที่หมกมุ่นกับเรื่องโดพิซซ่า และอยากอธิบายสิ่งที่เรียนรู้ให้เข้าใจง่าย</p>
    <p>ความตั้งใจระยะยาวคืออยากมีร้านพิซซ่านาโปลีสไตล์ญี่ปุ่นที่ทำอย่างพิถีพิถัน ส่วนระยะสั้นคือทดลองทำพิซซ่าส่งในไทยแบบเล็ก ๆ ระหว่างทางเราจะเล่าทั้งสิ่งที่ได้ผลและสิ่งที่พลาด</p>
    <h2>เรามีกติกาในการเขียนอย่างไร</h2>
    <ul>
      <li>ตัวเลขทุกตัวมีที่มา และเราบอกที่มาไว้ท้ายบทความ</li>
      <li>เราแยกให้ชัดว่าอะไรคือข้อกำหนดตามประเพณี (เช่น AVPN) อะไรคือวิธีสมัยใหม่ และอะไรคือความชอบส่วนตัว</li>
      <li>ตัวเลขทางเทคนิคมักอิงสภาพอากาศเย็นกว่าบ้านเรา เราจึงเตือนไว้เสมอว่าต้องทดสอบและปรับให้เข้ากับครัวของเรา</li>
      <li>ถ้าเรื่องไหนยังไม่แน่ใจ เราจะบอกตรง ๆ ว่ายังไม่แน่ใจ</li>
    </ul>
    <h2>เรื่องภาพประกอบ</h2>
    <p>ภาพในบทความส่วนใหญ่เป็นภาพสต็อกที่ใช้ได้โดยไม่ต้องขออนุญาตจาก Pexels และ Unsplash ซึ่งไม่ใช่พิซซ่าที่เราทำเอง เราจะไม่เอาภาพสต็อกมาเล่าว่าเป็นพิซซ่าของเรา เมื่อมีภาพจากการอบจริง เราจะบอกไว้ชัดเจน</p>
    <h2>ติดต่อและพูดคุย</h2>
    <p>ถ้าเจอข้อมูลที่ผิด อยากให้เล่าเรื่องไหน หรืออยากติดต่อเรื่องอื่น ส่งอีเมลมาได้ที่ <a href="mailto:contact@doughcumentary.com">contact@doughcumentary.com</a> หรือทักมาที่<a href="{FB}" rel="noopener">เพจ Facebook</a></p>
  </div>
</section>"""
    write("about/index.html", layout("เกี่ยวกับเพจ", body, root=root, canonical=f"{SITE}/about/",
                                     description="เพจเรียนรู้เรื่องโดพิซซ่านาโปลีโดยคนทำพิซซ่าที่บ้าน ไม่ใช่เชฟมืออาชีพ", nav_active="about", ext=ext))

    # 404
    write("404.html", layout("ไม่พบหน้านี้", """<section class="wrap narrow article"><h1>ไม่พบหน้านี้</h1>
<p class="lede">หน้าที่ค้นหาอาจย้ายหรือยังไม่เผยแพร่</p><p><a class="btn" href="/">กลับหน้าแรก</a></p></section>""",
                             root="/", canonical=f"{SITE}/404.html", description=DESC, ext=""))

    if not preview:
        urls = [f"{SITE}/", f"{SITE}/articles/", f"{SITE}/about/"] + [f"{SITE}/articles/{p['slug']}/" for p in posts]
        write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
              "".join(f"<url><loc>{u}</loc></url>\n" for u in urls) + "</urlset>\n")
        write("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
        write("_headers", "/assets/*\n  Cache-Control: public, max-age=31536000, immutable\n\n/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n")
    print(f"built {len(posts)} posts -> {out_dir} (today KST {today})")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    a = ap.parse_args()
    if a.preview:
        build(True, True, os.path.join(ROOT, "preview"))
    else:
        build(False, False, os.path.join(ROOT, "dist"))
