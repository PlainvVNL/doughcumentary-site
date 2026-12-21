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
TAGLINE = "Flour, water, salt, yeast, and time."
DESC = "วิทยาศาสตร์ของโดพิซซานาโปลี อธิบายให้เข้าใจง่าย เรียนรู้ไปพร้อมกันทีละเรื่อง"
ROOT = os.path.dirname(os.path.abspath(__file__))
CSS_VER = hashlib.sha1(open(os.path.join(ROOT, "assets", "style.css"), "rb").read()).hexdigest()[:10]
TH_MONTHS = ["มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน", "พฤษภาคม", "มิถุนายน",
             "กรกฎาคม", "สิงหาคม", "กันยายน", "ตุลาคม", "พฤศจิกายน", "ธันวาคม"]

CURRICULUM = [
    ("L0", "สไตล์ของพิซซา", "Pizza styles"),
    ("L1", "วัตถุดิบ", "แป้ง น้ำ เกลือ ยีสต์"),
    ("L2", "สูตรโดและเบเกอร์เปอร์เซ็นเทจ", "Baker's percentage"),
    ("L3", "ขั้นตอนการเตรียมโด", "ผสม นวด พับ"),
    ("L4", "การหมักและการบ่มแป้งโด", "Fermentation & maturation"),
    ("L5", "พรีเฟอร์เมนต์", "Poolish และ biga"),
    ("L6", "ขึ้นรูปและอบ", "ยืดโด เตา อุณหภูมิ"),
    ("L7", "หน้าพิซซา", "Toppings"),
    ("L8", "ปัญหาต่าง ๆ", "Troubleshooting"),
]
CURRENT_LEVEL = "L1"

CURRICULUM_EN = [
    ("L0", "Pizza styles", "Neapolitan, contemporary, NY, Roman"),
    ("L1", "Ingredients", "Flour, water, salt, yeast"),
    ("L2", "Dough formulas and baker's percentage", "Reading and writing a recipe"),
    ("L3", "Preparing the dough", "Mixing, kneading, folding"),
    ("L4", "Fermentation and maturation", "Time and temperature"),
    ("L5", "Preferments", "Poolish and biga"),
    ("L6", "Shaping and baking", "Stretching, ovens, temperatures"),
    ("L7", "Toppings", "Tomatoes, cheese, moisture"),
    ("L8", "Troubleshooting", "When the dough misbehaves"),
]
TOPIC_EN = {"แป้ง": "Flour", "ยีสต์": "Yeast", "เกลือ": "Salt", "น้ำ": "Water"}
DESC_EN = "The science of Neapolitan pizza dough, explained clearly. Learn one topic at a time."

STR = {
    "th": dict(lang="th", locale="th_TH", nav_articles="บทความ", nav_about="เกี่ยวกับ", skip="ข้ามไปที่เนื้อหา",
               menu="เมนูหลัก", all_articles="บทความทั้งหมด", about_page="เกี่ยวกับเพจ", contact="ติดต่อ", privacy="นโยบายความเป็นส่วนตัว",
               toc="ในบทความนี้", sources="References:", photo="Image Credit:", prev="บทความก่อนหน้า", next="บทความถัดไป",
               cta_btn="เล่าให้ฟังที่เพจ Facebook", discuss="อยากคุยต่อหรือถามเพิ่ม?", discuss_btn="คุยกันที่โพสต์นี้บน Facebook", discuss_page="คุยกันที่เพจ Facebook", articles_lede="Notes from the bench.",
               latest="บทความล่าสุด", see_all="ดูทั้งหมด", lv_all="ทั้งหมด", lv_n="{n} เรื่อง", lv_n1="{n} เรื่อง", lv_none="ยังไม่มีบทความ", lv_label="เลือกตามหมวด", lv_empty="หมวดนี้ยังไม่มีบทความ เราจะเพิ่มเมื่อเรียนรู้ถึงเรื่องนี้", lv_title="หมวด",
               school_lede="เนื้อหาเรียงเป็นลำดับ เรื่องหนึ่งต่อยอดจากเรื่องก่อนหน้า ถ้าเพิ่งเริ่ม แนะนำให้อ่านจาก L0",
               tagline_lede="ส่วนผสมมีแค่สี่อย่าง ที่เหลือคือเวลา และความเข้าใจ", desc=DESC, toggle="EN",
               nf="ไม่พบหน้านี้", nf_lede="หน้าที่ค้นหาอาจย้ายหรือยังไม่เผยแพร่", home="กลับหน้าแรก",
               about_desc="เพจเรียนรู้เรื่องโดพิซซานาโปลีโดยคนทำพิซซาที่บ้าน ไม่ใช่เชฟมืออาชีพ"),
    "en": dict(lang="en", locale="en_US", nav_articles="Articles", nav_about="About", skip="Skip to content",
               menu="Main menu", all_articles="All articles", about_page="About", contact="Contact", privacy="Privacy policy",
               toc="In this article", sources="References:", photo="Image Credit:", prev="Previous article", next="Next article",
               cta_btn="Tell us on our Facebook page", discuss="Want to talk it through or ask something?", discuss_btn="Join the conversation on this post on Facebook", discuss_page="Join the conversation on our Facebook page", articles_lede="Notes from the bench.",
               latest="Latest articles", see_all="See all", lv_all="All", lv_n="{n} articles", lv_n1="{n} article", lv_none="No articles yet", lv_label="Browse by level", lv_empty="No articles in this level yet. We will add them as we get to it.", lv_title="Level",
               school_lede="The lessons are in order and each builds on the last. If you are new, start from L0.",
               tagline_lede="Only four ingredients. The rest is time, and understanding.", desc=DESC_EN, toggle="ไทย",
               nf="Page not found", nf_lede="The page may have moved or may not be published yet.", home="Back to home",
               about_desc="A page about Neapolitan pizza dough, by a home pizza maker, not a professional chef."),
}

PAGES = {
 "th": {
  "privacy": ("นโยบายความเป็นส่วนตัว", "นโยบายความเป็นส่วนตัวของเว็บไซต์ Doughcumentary", """<p>ปรับปรุงล่าสุด: 18 ธันวาคม 2026</p>
    <p>เว็บไซต์นี้เป็นเว็บอ่านบทความเรื่องโดพิซซา เราเก็บข้อมูลของผู้อ่านให้น้อยที่สุด หน้านี้อธิบายว่าอะไรเกิดขึ้นบ้างเมื่อคุณเปิดเว็บ</p>
    <h2>ข้อมูลที่เว็บเก็บ</h2>
    <p>ตัวเว็บไม่มีระบบสมัครสมาชิก ไม่มีช่องคอมเมนต์ และไม่ตั้งคุกกี้ของตัวเอง เราไม่ขอชื่อหรืออีเมลจากผู้อ่านเพื่ออ่านบทความ</p>
    <h2>บริการของบุคคลที่สามที่เกี่ยวข้อง</h2>
    <ul>
      <li><strong>Cloudflare</strong> เป็นผู้ให้บริการโฮสต์และส่งเว็บให้ผู้อ่าน Cloudflare จึงรับที่อยู่ IP และข้อมูลเบราว์เซอร์ของผู้ที่เปิดเว็บตามปกติของระบบ และให้เราดูสถิติรวมแบบไม่ระบุตัวบุคคล เช่น จำนวนการเข้าชมและประเทศ</li>
      <li><strong>Pexels และ Unsplash</strong> ภาพประกอบในบทความโหลดมาจากเซิร์ฟเวอร์ของ Pexels ผู้ให้บริการนั้นจึงอาจเห็นที่อยู่ IP ของผู้อ่านตอนโหลดภาพ ตามนโยบายของเขาเอง</li>
      <li><strong>Facebook</strong> ลิงก์ไปเพจ Facebook ของเราเป็นเพียงลิงก์ เมื่อคุณกดเข้าไป การใช้ข้อมูลอยู่ภายใต้นโยบายของ Facebook</li>
    </ul>
    <h2>โฆษณาและการวัดผลในอนาคต</h2>
    <p>ตอนนี้เว็บไม่มีโฆษณา หากในอนาคตเราเพิ่มโฆษณา (เช่น Google AdSense) หรือเครื่องมือวัดผลที่ใช้คุกกี้ เราจะแก้หน้านี้ให้บอกว่าใช้อะไร เก็บข้อมูลอะไร และจะมีช่องให้คุณเลือกยอมรับหรือปฏิเสธก่อนเริ่มใช้งาน</p>
    <h2>อีเมลที่ส่งมาหาเรา</h2>
    <p>ถ้าคุณส่งอีเมลมาที่ contact@doughcumentary.com เราจะใช้อีเมลและข้อความของคุณเพื่อตอบกลับเท่านั้น และไม่นำไปขายหรือแบ่งให้ผู้อื่น</p>
    <h2>ติดต่อเรื่องข้อมูลส่วนบุคคล</h2>
    <p>ถ้ามีคำถามเรื่องหน้านี้ หรืออยากขอให้ลบอีเมลที่เคยส่งมา ติดต่อได้ที่ <a href="mailto:contact@doughcumentary.com">contact@doughcumentary.com</a></p>"""),
  "contact": ("ติดต่อ", "ช่องทางติดต่อ Doughcumentary", """<p>ถ้าเจอข้อมูลที่ผิด อยากให้เล่าเรื่องไหน หรืออยากคุยเรื่องอื่น ติดต่อเราได้ตามนี้</p>
    <ul>
      <li>อีเมล: <a href="mailto:contact@doughcumentary.com">contact@doughcumentary.com</a></li>
      <li>ข้อความหาเรา: <a href="{FB}" rel="noopener">เพจ Facebook Doughcumentary</a></li>
    </ul>
    <p>เราอ่านทุกข้อความ แต่ตอบไม่ทันทุกวัน เพราะเราทำเพจนี้ควบคู่กับงานประจำ ถ้าพบข้อมูลทางเทคนิคที่ผิด บอกที่มาของข้อมูลมาด้วยจะช่วยให้เราตรวจสอบได้เร็วขึ้น</p>"""),
 },
 "en": {
  "privacy": ("Privacy policy", "Privacy policy of the Doughcumentary website", """<p>Last updated: 18 December 2026</p>
    <p>This website is a place to read articles about pizza dough. We collect as little information about readers as we can. This page explains what happens when you open the site.</p>
    <h2>What the site collects</h2>
    <p>The site has no accounts, no comments and does not set cookies of its own. We do not ask for your name or email address to read an article.</p>
    <h2>Third-party services involved</h2>
    <ul>
      <li><strong>Cloudflare</strong> hosts the site and delivers it to readers. In the normal course of its service, Cloudflare receives the IP address and browser details of people who open the site, and gives us aggregate statistics that do not identify individuals, such as visit counts and countries.</li>
      <li><strong>Pexels and Unsplash:</strong> the photos in articles are loaded from Pexels' servers, so that provider may see a reader's IP address when the photos load, under its own policy.</li>
      <li><strong>Facebook:</strong> the link to our Facebook page is only a link. If you follow it, Facebook's own policy applies.</li>
    </ul>
    <h2>Future advertising and measurement</h2>
    <p>The site currently shows no ads. If we later add advertising (such as Google AdSense) or measurement tools that use cookies, we will update this page to say what is used and what data is collected, and offer a choice to accept or decline before anything starts.</p>
    <h2>Email you send us</h2>
    <p>If you email contact@doughcumentary.com, we use your address and message only to reply to you. We do not sell it or share it with others.</p>
    <h2>Questions about your data</h2>
    <p>If you have a question about this page, or want an email you sent us deleted, write to <a href="mailto:contact@doughcumentary.com">contact@doughcumentary.com</a>.</p>"""),
  "contact": ("Contact", "How to contact Doughcumentary", """<p>If you spot a mistake, want us to cover a topic, or want to talk about anything else, you can reach us here.</p>
    <ul>
      <li>Email: <a href="mailto:contact@doughcumentary.com">contact@doughcumentary.com</a></li>
      <li>Message us: <a href="{FB}" rel="noopener">Doughcumentary on Facebook</a></li>
    </ul>
    <p>We read every message but cannot always reply the same day, because we run this page alongside a full-time job. If you think a technical fact is wrong, telling us where it comes from helps us check it faster.</p>"""),
 },
}

ABOUT_EN = """<p>We make pizza at home and teach ourselves. We are not professional chefs. This page is the notebook of people who are obsessed with pizza dough and want to explain what they learn in a way that is easy to follow.</p>
    <p>Our long-term goal is a carefully crafted Japanese-style Neapolitan pizzeria. In the short term, we want to run a small pizza delivery trial in Thailand. Along the way we will tell you what worked and what went wrong.</p>
    <h2>How we write</h2>
    <ul>
      <li>Every number has a source, and we list the sources at the end of each article.</li>
      <li>We separate what is traditional rule (such as AVPN), what is modern practice, and what is personal preference.</li>
      <li>Technical numbers often assume a cooler climate than ours, so we always remind you to test and adjust for your own kitchen.</li>
      <li>If we are not sure about something, we say so plainly.</li>
    </ul>
    <h2>About the pictures</h2>
    <p>Most pictures in the articles are stock photos from Pexels and Unsplash that are free to use. They are not pizzas we made ourselves. We will not pass off a stock photo as our own pizza. When we have photos of our own bakes, we will say so clearly.</p>
    <h2>Contact and conversation</h2>
    <p>If you spot a mistake, want us to cover a topic, or want to get in touch about anything else, email <a href="mailto:contact@doughcumentary.com">contact@doughcumentary.com</a> or message us on our <a href="{FB}" rel="noopener">Facebook page</a>.</p>"""

GLOSSARY_EN = [
    (r"\bhydration\b", "The amount of water relative to the weight of flour. For example, 1,000 g of flour with 700 g of water is 70%."),
    (r"\bW (?:value|rating)\b|\bW rating\b", "A number for the strength of the flour, measured with an alveograph. The higher it is, the longer the dough can ferment."),
    (r"\bglutenin\b", "A wheat protein that gives dough its strength and elasticity."),
    (r"\bgliadin\b", "A wheat protein that gives dough its stretch and viscosity."),
    (r"\bgluten\b", "A protein network that lets dough stretch and trap gas. It forms when gliadin and glutenin meet water and force."),
    (r"\bpreferment\b", "A mix of flour, water and yeast fermented ahead of time and then added to the main dough, such as biga and poolish."),
    (r"\bbiga\b", "A low-hydration preferment that is crumbly and fairly stiff."),
    (r"\bpoolish\b", "A liquid preferment made with equal weights of water and flour."),
    (r"\bType 00\b|\b00 flour\b", "An Italian flour grade that is the most finely milled. The 00 describes milling (ash content), not protein."),
    (r"\bAVPN\b", "Associazione Verace Pizza Napoletana, the association that sets the standard for traditional Neapolitan pizza."),
    (r"\bplasmolysis\b", "Cells shrinking because water leaves them for a more concentrated solution, such as brine."),
    (r"baker&#x27;s percentage|baker's percentage", "A way of writing recipes where every ingredient is a percentage of the flour weight, with flour as 100%."),
    (r"\bcornicione\b", "The raised rim of the pizza that puffs up in the oven."),
]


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
        if re.match(r"(ที่มา|Sources|Reference|References):", s):
            s = s.split(":", 1)[1].strip()
            for mark in ("ภาพประกอบ:", "Photo:"):
                if mark in s:
                    s, credit = s.split(mark, 1)
                    s = s.strip(" ·")
                    credit = credit.strip()
                    break
            sources = s
            continue
        if s.startswith("Image Credit:"):
            credit = s.split(":", 1)[1].strip()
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
    # a quoted subheading in the middle of a section starts a new section (no divider needed)
    split = []
    for sec in sections:
        cur = []
        for l in sec:
            t = l.strip()
            if t.startswith("“") and t.endswith("”") and any(x.strip() for x in cur):
                split.append(cur)
                cur = [l]
            else:
                cur.append(l)
        split.append(cur)
    sections = split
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

        kind = []

        def flush_l():
            if items:
                tag = kind[0] if kind else "ul"
                parts.append(f"<{tag}>" + "".join(f"<li>{esc(x)}</li>" for x in items) + f"</{tag}>")
                items.clear()
                kind.clear()

        for l in b:
            m_ol = re.match(r"\d+\.\s+(.*)", l)
            if l.startswith("- ") or m_ol:
                tag = "ol" if m_ol else "ul"
                flush_p()
                if kind and kind[0] != tag:
                    flush_l()
                if not kind:
                    kind.append(tag)
                items.append(m_ol.group(1).strip() if m_ol else l[2:].strip())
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
    (r"\bAVPN\b", "Associazione Verace Pizza Napoletana สมาคมที่กำหนดมาตรฐานพิซซานาโปลีแบบดั้งเดิม"),
    (r"\bplasmolysis\b", "การที่เซลล์หดตัวเพราะเสียน้ำออกไปสู่สารละลายที่เข้มข้นกว่า เช่น น้ำเกลือ"),
    (r"baker&#x27;s percentage|baker's percentage", "วิธีเขียนสูตรที่คิดทุกส่วนผสมเป็นเปอร์เซ็นต์ของน้ำหนักแป้ง โดยให้แป้งเป็น 100%"),
    (r"\bcornicione\b", "ขอบพิซซาที่พองขึ้นระหว่างอบ"),
]


def add_glossary(body_html, glossary=None):
    """Wrap the first mention of each glossary term in paragraphs/lists (not headings or the CTA)."""
    tokens = re.split(r"(<h2[^>]*>.*?</h2>|<aside.*?</aside>|<[^>]+>)", body_html, flags=re.S)
    used, n = set(), 0
    for i, tok in enumerate(tokens):
        if not tok or tok.startswith("<"):
            continue
        hits = []  # (start, end, definition) on the original text only
        for gi, (pat, definition) in enumerate(glossary or GLOSSARY):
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


def render_article_body(post, S=None, glossary=None):
    S = S or STR["th"]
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
            html_parts.append(f'<aside class="cta"><p>{cta_text}</p><a class="btn" href="{FB}" rel="noopener">{S["cta_btn"]}</a></aside>')
        else:
            html_parts.extend(parts)
    return add_glossary("\n".join(html_parts), glossary), toc


def intro_text(post):
    for h2, lines in post["sections"][:1]:
        parts = render_block(lines)
        return re.sub(r"<[^>]+>", "", " ".join(parts))
    return ""


def layout(title, body, *, root, canonical, description, og_image=None, jsonld="", nav_active="", ext="",
           lang="th", alt=None, hl=None):
    S = STR[lang]
    base = root + ("en/" if lang == "en" else "")
    nav = [("articles/" + ext, S["nav_articles"], "articles"), ("about/" + ext, S["nav_about"], "about")]
    nav_html = "".join(
        f'<a href="{base}{h}"{" aria-current=\"page\"" if k == nav_active else ""}>{t}</a>' for h, t, k in nav)
    # language switch: link to the same page in the other language
    other = "th" if lang == "en" else "en"
    toggle_href = (alt or {}).get(other, f"{root}{'' if other == 'th' else 'en/'}{'index.html' if ext else ''}")
    toggle = f'<a class="lang" href="{toggle_href}" hreflang="{other}" lang="{other}">{S["toggle"]}</a>'
    alts = "".join(f'<link rel="alternate" hreflang="{k}" href="{esc(v)}">' for k, v in (hl or {}).items())
    og = f'<meta property="og:image" content="{esc(og_image)}">' if og_image else ""
    full_title = title if title == NAME else f"{title} · {NAME}"
    return f"""<!doctype html>
<html lang="{S['lang']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{esc(canonical)}">
{alts}
<meta property="og:type" content="{'article' if og_image else 'website'}">
<meta property="og:site_name" content="{NAME}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:locale" content="{S['locale']}">
{og}
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{root}assets/favicon.svg" type="image/svg+xml">
<link rel="preload" href="{root}assets/fonts/ibm-plex-sans-thai-thai-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{root}assets/style.css?v={CSS_VER}">
{jsonld}
</head>
<body>
<a class="skip" href="#main">{S['skip']}</a>
<header class="site-header">
  <div class="wrap bar">
    <a class="brand" href="{base}{'index.html' if ext else ''}">Dough<span>cumentary</span></a>
    <nav aria-label="{S['menu']}">{nav_html}<a href="{FB}" rel="noopener">Facebook</a>{toggle}</nav>
  </div>
</header>
<main id="main">
{body}
</main>
<footer class="site-footer">
  <div class="wrap foot">
    <p>© {datetime.date.today().year} Doughcumentary<br><span>{TAGLINE}</span></p>
    <p class="foot-links"><a href="{base}articles/{ext}">{S['all_articles']}</a><a href="{base}about/{ext}">{S['about_page']}</a><a href="{base}contact/{ext}">{S['contact']}</a><a href="{base}privacy/{ext}">{S['privacy']}</a><a href="{FB}" rel="noopener">Facebook</a></p>
  </div>
</footer>
</body>
</html>
"""


def tag_html(p, base=None, ext=""):
    lv, tp = p['meta'].get('level', ''), p['meta'].get('topic', '')
    if not (lv or tp):
        return ""
    if lv and base is not None:
        return f'<a class="tag" href="{base}levels/{lv}/{ext}">{esc(lv)}</a> {esc(tp)}'
    return f'<span class="tag">{esc(lv)}</span> {esc(tp)}' if lv else esc(tp)


def card(p, base, ext):
    href = f"{base}articles/{p['slug']}/{ext}"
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


def load_posts(include_future, today):
    cdir = os.path.join(ROOT, "content")
    posts = []
    for fn in sorted(os.listdir(cdir)):
        if not fn.endswith(".txt") or fn.endswith(".en.txt"):
            continue
        p = parse_post(os.path.join(cdir, fn))
        p["slug"] = p["meta"]["slug"]
        p["date"] = p["meta"]["date"]
        p["image"] = p["meta"]["image"]
        p["file"] = fn
        if not include_future and p["date"] > today:
            continue
        en_path = os.path.join(cdir, fn[:-4] + ".en.txt")
        p["en"] = None
        if os.path.exists(en_path):
            try:
                e = parse_post(en_path)
            except Exception:
                e = None
            body_ok = e and any((l or "").strip() for _, ls in e["sections"] for l in ls)
            if body_ok and e["title"]:
                m = dict(p["meta"])
                for k in ("description", "topic"):
                    if e["meta"].get(k):
                        m[k] = e["meta"][k]
                if not e["meta"].get("topic"):
                    m["topic"] = TOPIC_EN.get(p["meta"].get("topic", ""), p["meta"].get("topic", ""))
                if not e["meta"].get("description"):
                    m.pop("description", None)
                    intro = [l.strip() for l in (e["sections"][0][1] if e["sections"] else []) if l.strip()]
                    t = " ".join(intro[:3])
                    m["description"] = t[:140].rstrip() + ("…" if len(t) > 140 else "")
                e["meta"] = m
                e.update(slug=p["slug"], date=p["date"], image=p["image"], file=fn[:-4] + ".en.txt")
                p["en"] = e
        posts.append(p)
    posts.sort(key=lambda p: (p["date"], p["file"]), reverse=True)
    return posts


def build(preview, include_future, out_dir):
    ext = "index.html" if preview else ""
    today = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=9)).strftime("%Y-%m-%d")
    all_posts = load_posts(include_future, today)

    if os.path.exists(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir)
    shutil.copytree(os.path.join(ROOT, "assets"), os.path.join(out_dir, "assets"))

    def write(rel, content):
        full = os.path.join(out_dir, rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        open(full, "w", encoding="utf-8").write(content)

    def url(lang, path):
        return f"{SITE}/{'en/' if lang == 'en' else ''}{path}"

    for lang in ("th", "en"):
        S = STR[lang]
        pre = "en/" if lang == "en" else ""          # output folder prefix
        up = "../" if lang == "en" else ""           # extra levels from the language folder to site root
        gloss = GLOSSARY_EN if lang == "en" else GLOSSARY
        # posts available in this language (English only where a translation exists)
        posts = []
        for p in all_posts:
            if lang == "th":
                posts.append(p)
            elif p["en"]:
                posts.append(p["en"])

        # articles
        for i, p in enumerate(posts):
            body_html, toc = render_article_body(p, S, gloss)
            root = up + "../../"
            base = root + pre
            toc_html = ""
            if len(toc) >= 3 and lang == "en":
                toc_html = f'<nav class="toc" aria-label="{S["toc"]}"><p class="toc-title">{S["toc"]}</p><ol>' + "".join(
                    f'<li><a href="#{sid}">{esc(t)}</a></li>' for sid, t in toc) + "</ol></nav>"
            credit = ""
            if p["credit"]:
                name = p["credit"].split("/")[0].strip()
                pid = p["meta"].get("image_id", "")
                link = f"https://www.pexels.com/photo/{pid}/" if pid else "https://www.pexels.com/"
                credit = f'<figcaption>{S["photo"]} {esc(name)} / <a href="{link}" rel="noopener">Pexels</a></figcaption>'
            src = f'<p class="sources"><strong>{S["sources"]}</strong> {esc(p["sources"])}</p>' if p["sources"] else ""
            newer = posts[i - 1] if i > 0 else None
            older = posts[i + 1] if i + 1 < len(posts) else None
            pn = '<nav class="pn">'
            pn += f'<a class="prev" href="{base}articles/{older["slug"]}/{ext}"><small>{S["prev"]}</small>{esc(older["title"])}</a>' if older else "<span></span>"
            pn += f'<a class="next" href="{base}articles/{newer["slug"]}/{ext}"><small>{S["next"]}</small>{esc(newer["title"])}</a>' if newer else "<span></span>"
            pn += "</nav>"
            fbid = p["meta"].get("fb", "").strip()
            mm = re.fullmatch(r"(\d+)_(\d+)", fbid)
            if mm:
                fb_link, fb_txt = f"https://www.facebook.com/{mm.group(1)}/posts/{mm.group(2)}", S["discuss_btn"]
            else:
                fb_link, fb_txt = FB, S["discuss_page"]
            discuss_html = f'<aside class="discuss"><p>{S["discuss"]}</p><a class="btn" href="{fb_link}" rel="noopener">{fb_txt}</a></aside>'
            body = f"""<article class="wrap narrow article">
  <p class="entry-meta"><a href="{base}articles/{ext}">Dough School</a>{tag_html(p, base, ext)}<time datetime="{p['date']}">{thai_date(p['date'])}</time></p>
  <h1>{esc(p['title'])}</h1>
  <figure class="hero"><img src="{esc(p['image'])}" alt="" width="1280" height="853">{credit}</figure>
  {toc_html}
  <div class="prose">
{body_html}
  </div>
  {discuss_html}
  {src}
  {pn}
</article>"""
            canon = url(lang, f"articles/{p['slug']}/")
            ld = ('<script type="application/ld+json">{"@context":"https://schema.org","@type":"Article",'
                  f'"headline":"{p["title"].replace(chr(34), "")}","datePublished":"{p["date"]}",'
                  f'"image":"{p["image"]}","inLanguage":"{lang}",'
                  f'"author":{{"@type":"Organization","name":"{NAME}"}},'
                  f'"publisher":{{"@type":"Organization","name":"{NAME}"}},'
                  f'"mainEntityOfPage":"{canon}"}}</script>')
            th_post = next((q for q in all_posts if q["slug"] == p["slug"]), None)
            has_en = bool(th_post and th_post["en"])
            alt = {"th": f"{SITE}/articles/{p['slug']}/", "en": f"{SITE}/en/articles/{p['slug']}/"} if has_en else {}
            if preview:
                alt_href = {"th": f"{root}articles/{p['slug']}/index.html"}
                if has_en:
                    alt_href["en"] = f"{root}en/articles/{p['slug']}/index.html"
            else:
                alt_href = {"th": f"/articles/{p['slug']}/", "en": f"/en/articles/{p['slug']}/"} if has_en else {}
            tg = dict(alt_href)
            if not has_en and lang == "th":
                tg["en"] = f"{root}en/index.html" if preview else "/en/"
            write(f"{pre}articles/{p['slug']}/index.html",
                  layout(p["title"], body, root=root, canonical=canon,
                         description=p["meta"].get("description", S["desc"]), og_image=p["image"],
                         jsonld=ld, nav_active="articles", ext=ext, lang=lang, alt=tg, hl=alt))

        # articles index
        root = up + "../"
        base = root + pre
        cards = "\n".join(card(p, base, ext) for p in posts)
        cur_lv = CURRICULUM_EN if lang == "en" else CURRICULUM

        def lvnav(active, base=base):
            items = [f'<a href="{base}articles/{ext}"' + (' aria-current="page"' if active == "" else "") + f'>{S["lv_all"]}</a>']
            for lv, t, _ in cur_lv:
                n = sum(1 for q in posts if q["meta"].get("level") == lv)
                items.append(f'<a href="{base}levels/{lv}/{ext}"' + (' aria-current="page"' if active == lv else "")
                             + f' title="{esc(t)}">{lv}<span>{esc(t)}</span></a>')
            return f'<nav class="lvnav" aria-label="{S["lv_label"]}">' + "".join(items) + "</nav>"

        body = f"""<section class="wrap narrow page">
  <h1 class="page-title">{S['all_articles']}</h1>
  <p class="lede">{S['articles_lede']}</p>
  {lvnav("")}
  <ul class="entries">{cards}</ul>
</section>"""
        write(f"{pre}articles/index.html", layout(S["all_articles"], body, root=root, canonical=url(lang, "articles/"),
                                                  description=S["desc"], nav_active="articles", ext=ext, lang=lang,
                                                  alt=_pair(root, "articles/", preview), hl=_hl("articles/")))

        # level pages (always built, even when empty)
        for lv, t, sub in cur_lv:
            lroot = root + "../"
            lbase = lroot + pre
            lp = [q for q in posts if q["meta"].get("level") == lv]
            lcards = "\n".join(card(q, lbase, ext) for q in lp) if lp else f'<p class="lede small">{S["lv_empty"]}</p>'
            lbody = f"""<section class="wrap narrow page">
  <p class="entry-meta"><a href="{lbase}articles/{ext}">{S['all_articles']}</a></p>
  <h1 class="page-title"><span class="tag">{lv}</span> {esc(t)}</h1>
  <p class="lede">{esc(sub)}</p>
  {lvnav(lv, lbase)}
  <ul class="entries">{lcards}</ul>
</section>"""
            write(f"{pre}levels/{lv}/index.html", layout(f"{lv} {t}", lbody, root=lroot, canonical=url(lang, f"levels/{lv}/"),
                                                         description=f"{lv} {t}: {sub}", nav_active="articles", ext=ext, lang=lang,
                                                         alt=_pair(lroot, f"levels/{lv}/", preview), hl=_hl(f"levels/{lv}/")))

        # home
        root = up
        base = root + pre
        latest = "\n".join(card(p, base, ext) for p in posts[:5])
        cur = CURRICULUM_EN if lang == "en" else CURRICULUM
        def _steps_li(lv, t, sub):
            n = sum(1 for q in posts if q["meta"].get("level") == lv)
            cnt = S["lv_none"] if n == 0 else (S["lv_n1"] if n == 1 else S["lv_n"]).format(n=n)
            cls = ' class="empty"' if n == 0 else ""
            return (f'<li{cls}><span class="dot" aria-hidden="true"></span><span class="lv">{lv}</span>'
                    f'<strong><a href="{base}levels/{lv}/{ext}">{esc(t)}</a><em> · {cnt}</em></strong><small>{esc(sub)}</small></li>')
        steps = "".join(_steps_li(lv, t, sub) for lv, t, sub in cur)
        body = f"""<section class="wrap narrow intro">
  <h1 class="motto"><span>Flour, water, salt, yeast.</span> <span class="later">And time.</span></h1>
  <p class="lede">{S['tagline_lede']}</p>
</section>
<section class="wrap narrow block" aria-labelledby="latest">
  <div class="block-head"><h2 id="latest">{S['latest']}</h2><a href="{base}articles/{ext}">{S['see_all']}</a></div>
  <ul class="entries">{latest}</ul>
</section>
<section class="wrap narrow block" aria-labelledby="school">
  <h2 id="school">Dough School</h2>
  <p class="lede small">{S['school_lede']}</p>
  <ol class="path">{steps}</ol>
</section>"""
        write(f"{pre}index.html", layout(NAME, body, root=root, canonical=url(lang, ""), description=S["desc"], ext=ext,
                                         lang=lang, alt=_pair(root, "", preview), hl=_hl("")))

        # about
        root = up + "../"
        about_th = f"""<p>เราเป็นคนทำพิซซาที่บ้านและเรียนรู้ด้วยตัวเอง ไม่ใช่เชฟมืออาชีพ เพจนี้เลยเป็นบันทึกของคนที่หมกมุ่นกับเรื่องโดพิซซา และอยากอธิบายสิ่งที่เรียนรู้ให้เข้าใจง่าย</p>
    <p>ความตั้งใจระยะยาวคืออยากมีร้านพิซซานาโปลีสไตล์ญี่ปุ่นที่ทำอย่างพิถีพิถัน ส่วนระยะสั้นคือทดลองทำพิซซาส่งในไทยแบบเล็ก ๆ ระหว่างทางเราจะเล่าทั้งสิ่งที่ได้ผลและสิ่งที่พลาด</p>
    <h2>เรามีกติกาในการเขียนอย่างไร</h2>
    <ul>
      <li>ตัวเลขทุกตัวมีที่มา และเราบอกที่มาไว้ท้ายบทความ</li>
      <li>เราแยกให้ชัดว่าอะไรคือข้อกำหนดตามประเพณี (เช่น AVPN) อะไรคือวิธีสมัยใหม่ และอะไรคือความชอบส่วนตัว</li>
      <li>ตัวเลขทางเทคนิคมักอิงสภาพอากาศเย็นกว่าบ้านเรา เราจึงเตือนไว้เสมอว่าต้องทดสอบและปรับให้เข้ากับครัวของเรา</li>
      <li>ถ้าเรื่องไหนยังไม่แน่ใจ เราจะบอกตรง ๆ ว่ายังไม่แน่ใจ</li>
    </ul>
    <h2>เรื่องภาพประกอบ</h2>
    <p>ภาพในบทความส่วนใหญ่เป็นภาพสต็อกที่ใช้ได้โดยไม่ต้องขออนุญาตจาก Pexels และ Unsplash ซึ่งไม่ใช่พิซซาที่เราทำเอง เราจะไม่เอาภาพสต็อกมาเล่าว่าเป็นพิซซาของเรา เมื่อมีภาพจากการอบจริง เราจะบอกไว้ชัดเจน</p>
    <h2>ติดต่อและพูดคุย</h2>
    <p>ถ้าเจอข้อมูลที่ผิด อยากให้เล่าเรื่องไหน หรืออยากติดต่อเรื่องอื่น ส่งอีเมลมาได้ที่ <a href="mailto:contact@doughcumentary.com">contact@doughcumentary.com</a> หรือทักมาที่<a href="{FB}" rel="noopener">เพจ Facebook</a></p>"""
        about_body = ABOUT_EN.replace("{FB}", FB) if lang == "en" else about_th
        body = f"""<section class="wrap narrow article">
  <h1>{S['about_page']}</h1>
  <div class="prose">
    {about_body}
  </div>
</section>"""
        write(f"{pre}about/index.html", layout(S["about_page"], body, root=root, canonical=url(lang, "about/"),
                                              description=S["about_desc"], nav_active="about", ext=ext, lang=lang,
                                              alt=_pair(root, "about/", preview), hl=_hl("about/")))

        for key in ("privacy", "contact"):
            ttl, desc, html_body = PAGES[lang][key]
            pbody = f"""<section class="wrap narrow article">
  <h1>{ttl}</h1>
  <div class="prose">
    {html_body.replace("{FB}", FB)}
  </div>
</section>"""
            write(f"{pre}{key}/index.html", layout(ttl, pbody, root=root, canonical=url(lang, f"{key}/"),
                                                  description=desc, nav_active="", ext=ext, lang=lang,
                                                  alt=_pair(root, f"{key}/", preview), hl=_hl(f"{key}/")))

    # 404 (Thai)
    S = STR["th"]
    write("404.html", layout(S["nf"], f"""<section class="wrap narrow article"><h1>{S['nf']}</h1>
<p class="lede">{S['nf_lede']}</p><p><a class="btn" href="/">{S['home']}</a></p></section>""",
                             root="/", canonical=f"{SITE}/404.html", description=DESC, ext="", lang="th"))

    if not preview:
        urls = [f"{SITE}/", f"{SITE}/articles/", f"{SITE}/about/", f"{SITE}/en/", f"{SITE}/en/articles/", f"{SITE}/en/about/", f"{SITE}/privacy/", f"{SITE}/contact/", f"{SITE}/en/privacy/", f"{SITE}/en/contact/"]
        urls += [f"{SITE}/articles/{p['slug']}/" for p in all_posts]
        urls += [f"{SITE}/en/articles/{p['slug']}/" for p in all_posts if p["en"]]
        for lv, _, _ in CURRICULUM:
            if any(p["meta"].get("level") == lv for p in all_posts):
                urls.append(f"{SITE}/levels/{lv}/")
            if any(p["en"] and p["meta"].get("level") == lv for p in all_posts):
                urls.append(f"{SITE}/en/levels/{lv}/")
        write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
              "".join(f"<url><loc>{u}</loc></url>\n" for u in urls) + "</urlset>\n")
        write("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
        write("_headers", "/assets/*\n  Cache-Control: public, max-age=31536000, immutable\n\n/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n")
    n_en = sum(1 for p in all_posts if p["en"])
    print(f"built {len(all_posts)} posts ({n_en} with English) -> {out_dir} (today KST {today})")


def _pair(root, path, preview):
    """Language-switch targets for a non-article page; root is the relative root of the page being written."""
    # root already includes the extra '../' for English pages, so the Thai/English counterpart is just root-based
    r = root
    if preview:
        return {"th": f"{r}{path}index.html" if path else f"{r}index.html",
                "en": f"{r}en/{path}index.html"}
    return {"th": f"/{path}", "en": f"/en/{path}"}


def _hl(path):
    return {"th": f"{SITE}/{path}", "en": f"{SITE}/en/{path}"}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    a = ap.parse_args()
    if a.preview:
        build(True, True, os.path.join(ROOT, "preview"))
    else:
        build(False, False, os.path.join(ROOT, "dist"))
