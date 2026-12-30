#!/usr/bin/env python3
"""PsychLogic site builder.

Turns every file in content/blog/ (.md or .html) into its own page at
/blog/<file-name>/, and rebuilds the homepage, the topic library, the
category pages, the search index and the sitemap.

    python tools/build.py            # build into the repo root
    python tools/build.py --preview  # links end in index.html (for previews)

Needs: pip install markdown
"""
import html, json, os, re, sys, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = ROOT
PREVIEW = "--preview" in sys.argv
if "--out" in sys.argv:
    OUT = os.path.abspath(sys.argv[sys.argv.index("--out") + 1])

SITE = "https://psychlogic.in"
YT = "https://www.youtube.com/@PsychLogic"
EMAIL = "team@psychlogic.in"
FORMS = "https://forms.psychlogic.in"
NOTES = "https://notes.psychlogic.in"
PHONE = "+91 79876 23467"
PHONE_TEL = "+917987623467"
FOUNDER = "Aman Gupta"

try:
    import markdown
except ImportError:
    sys.exit("Install the markdown package first:  pip install markdown")

# ---------------------------------------------------------------- categories
CATEGORIES = [
    # slug, name, one line, pastel tint, picture idea
    ("clinical", "Disorders & clinical", "Conditions, diagnosis and therapy, explained without jargon.", "blush", "a calm therapy room in daylight"),
    ("theories", "Theories & thinkers", "The big ideas and the people behind them.", "lilac", "old books in warm sunlight"),
    ("learning-cognition", "Learning & the mind", "Memory, learning, perception and thinking.", "sky", "a desk lamp over an open notebook"),
    ("development", "Child & lifespan", "How we grow, from first steps to old age.", "butter", "a child stacking wooden blocks"),
    ("social", "Social psychology", "Why we conform, help, love and judge.", "sage", "friends talking in a park"),
    ("relationships", "Love & relationships", "Attachment, connection and how we bond.", "blush", "two hands held gently"),
    ("research", "Research & statistics", "Methods, designs and the numbers behind studies.", "sky", "sticky notes and a laptop on a desk"),
    ("exam-guides", "Exam guides", "Study plans and exam strategy for psychology students anywhere.", "butter", "a student studying at a sunlit desk"),
]
CAT = {c[0]: c for c in CATEGORIES}

# ---------------------------------------------------------------- helpers
def esc(s): return html.escape(str(s), quote=True)

def link(depth, path):
    """Relative link from a page `depth` folders deep to a site path like '', 'blogs/', '#x'."""
    pre = "../" * depth
    if path.startswith("#"):
        return (pre + ("index.html" if PREVIEW else "")) + path if depth else path
    if PREVIEW and (path == "" or path.endswith("/")):
        path += "index.html"
    return (pre + path) or "./"

def asset(depth, path):  # path like /assets/img/x.jpg
    return "../" * depth + path.lstrip("/")

def has_file(site_path):
    return os.path.exists(os.path.join(ROOT, site_path.lstrip("/")))

def img_or_slot(depth, path, hint, cls="ph", ratio=None, alt="", eager=False):
    """A real <img> when the file exists, otherwise a pastel slot that names the picture it wants."""
    style = f' style="aspect-ratio:{ratio}"' if ratio else ""
    if path and has_file(path):
        loading = 'fetchpriority="high"' if eager else 'loading="lazy"'
        return f'<img class="{cls}" src="{asset(depth, path)}" alt="{esc(alt)}" {loading} decoding="async"{style}>'
    # Not uploaded yet: show the pastel slot, with the picture laid on top. Once the file is uploaded it
    # appears on its own, without rebuilding; until then the picture removes itself and the slot shows.
    over = (f'<img src="{asset(depth, path)}" alt="{esc(alt)}" loading="lazy" decoding="async" onerror="this.remove()" '
            'style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;z-index:1">') if path else ""
    return f'<div class="{cls} slot" data-image="{esc(path or "")}"{style} role="img" aria-label="{esc(alt or hint)}">{over}<span>Image: {esc(hint)}</span></div>'

# ---------------------------------------------------------------- content
def parse(path):
    raw = open(path, encoding="utf-8").read()
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", raw, re.S)
    if not m:
        sys.exit(f"{path}: missing the --- front matter block")
    meta, body = {"faq": [], "takeaways": [], "references": []}, m.group(2)
    key = None
    for line in m.group(1).splitlines():
        if not line.strip():
            continue
        if line.startswith((" ", "\t")) and key:
            s = line.strip()
            if key == "faq":
                if s.startswith("Q:"): meta["faq"].append([s[2:].strip(), ""])
                elif s.startswith("A:") and meta["faq"]: meta["faq"][-1][1] = s[2:].strip()
            elif s.startswith("- "):
                meta[key].append(s[2:].strip())
            continue
        k, _, v = line.partition(":")
        key = k.strip()
        if v.strip():
            meta[key] = v.strip()
    slug = os.path.splitext(os.path.basename(path))[0]
    meta["slug"] = slug
    if path.endswith(".md"):
        body = markdown.markdown(body, extensions=["tables", "sane_lists"])
        # wrap tables for phones
        body = body.replace("<table>", '<div class="tbl"><table>').replace("</table>", "</table></div>")
    # give every h2 an id for the table of contents
    def add_id(mm):
        text = re.sub(r"<[^>]+>", "", mm.group(1))
        hid = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:48]
        return f'<h2 id="{hid}">{mm.group(1)}</h2>'
    body = re.sub(r"<h2>(.*?)</h2>", add_id, body)
    meta["body"] = body
    for need in ("title", "description", "category"):
        if need not in meta:
            sys.exit(f"{path}: front matter needs '{need}'")
    if meta["category"] not in CAT:
        sys.exit(f"{path}: unknown category '{meta['category']}'. Use one of: {', '.join(CAT)}")
    meta.setdefault("short", meta["title"])
    meta.setdefault("date", datetime.date.today().isoformat())
    meta.setdefault("updated", meta["date"])
    meta.setdefault("image", f"/assets/img/blog/{slug}.jpg")
    meta.setdefault("image_hint", meta["short"])
    words = len(re.sub(r"<[^>]+>", " ", body).split())
    meta["mins"] = max(3, round(words / 200))
    return meta

def load_posts():
    d = os.path.join(ROOT, "content", "blog")
    posts = [parse(os.path.join(d, f)) for f in sorted(os.listdir(d)) if f.endswith((".md", ".html")) and not f.startswith("_")]
    posts.sort(key=lambda p: (p["date"], p["title"]), reverse=True)
    return posts

def nice_date(iso):
    try:
        return datetime.date.fromisoformat(iso).strftime("%-d %B %Y")
    except ValueError:
        return iso

# ---------------------------------------------------------------- chrome
ICON = {
 "search": '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>',
 "menu": '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>',
 "play": '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path d="M8 5v14l11-7z" fill="currentColor"/></svg>',
 "yt": '<svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor" aria-hidden="true"><path d="M23.5 6.2a3 3 0 0 0-2.1-2.1C19.5 3.6 12 3.6 12 3.6s-7.5 0-9.4.5A3 3 0 0 0 .5 6.2 31 31 0 0 0 0 12a31 31 0 0 0 .5 5.8 3 3 0 0 0 2.1 2.1c1.9.5 9.4.5 9.4.5s7.5 0 9.4-.5a3 3 0 0 0 2.1-2.1A31 31 0 0 0 24 12a31 31 0 0 0-.5-5.8zM9.6 15.6V8.4l6.3 3.6z"/></svg>',
}
LOGO_IMG = "/assets/img/logo.png"

def head(depth, title, desc, path, jsonld=(), ogtype="website", image=None, noindex=False):
    canon = SITE + "/" + path
    og = SITE + (image if image and has_file(image) else "/assets/img/og-image.png")
    ld = "".join(f'<script type="application/ld+json">{json.dumps(j, ensure_ascii=False)}</script>\n' for j in jsonld)
    robots = "noindex" if noindex else "index, follow, max-image-preview:large, max-snippet:-1"
    return f"""<!DOCTYPE html>
<html lang="en-IN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{canon}">
<meta name="robots" content="{robots}">
<meta name="theme-color" content="#E4EEE7">
<meta property="og:type" content="{ogtype}"><meta property="og:site_name" content="PsychLogic">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canon}"><meta property="og:image" content="{og}"><meta property="og:locale" content="en_IN">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{asset(depth, '/assets/img/icon-192.png')}" type="image/png">
<link rel="apple-touch-icon" href="{asset(depth, '/assets/img/apple-touch-icon.png')}">
<link rel="manifest" href="{asset(depth, '/site.webmanifest')}">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600&family=Figtree:wght@400;500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{asset(depth, '/assets/css/site.css')}">
{ld}</head>
<body data-root="{'../' * depth}" data-preview="{1 if PREVIEW else 0}">
<a class="skip" href="#main">Skip to content</a>
"""

def nav(depth, current=""):
    def a(label, path, key):
        cur = ' aria-current="page"' if key == current else ""
        return f'<a href="{link(depth, path)}"{cur}>{label}</a>'
    return f"""<header class="nav"><div class="wrap nav-in">
<a class="brand" href="{link(depth, '')}" aria-label="PsychLogic home"><img src="{asset(depth, LOGO_IMG)}" alt="" width="36" height="36"><span>PsychLogic</span></a>
<nav class="links" id="links" aria-label="Main">
{a("Lectures", "#lectures", "lectures")}{a("How we teach", "#simpler", "how")}{a("Blog", "blogs/", "blog")}{a("Founder", "#founder", "founder")}{a("Contact", "#contact", "contact")}
</nav>
<div class="nav-act">
<a class="btn btn-dark nav-cta" href="{link(depth, '#courses')}">Courses</a>
<button class="icon-btn menu-btn" type="button" aria-label="Menu" aria-expanded="false" aria-controls="links">{ICON['menu']}</button>
</div>
</div></header>
"""

def footer(depth, posts):
    cats = "".join(f'<li><a href="{link(depth, "blog/category/" + c[0] + "/")}">{esc(c[1])}</a></li>' for c in CATEGORIES)
    latest = "".join(f'<li><a href="{link(depth, "blog/" + p["slug"] + "/")}">{esc(p["short"])}</a></li>' for p in posts[:6])
    return f"""<footer class="foot"><div class="wrap">
<div class="foot-top"><p class="foot-line">Taking psychology to the next level.</p>
<a class="btn btn-dark" href="{YT}" rel="noopener">{ICON['yt']}<span>Watch free lectures</span></a></div>
<div class="foot-cols">
<div><h2>Topics</h2><ul>{cats}</ul></div>
<div><h2>Popular</h2><ul>{latest}</ul></div>
<div><h2>PsychLogic</h2><ul>
<li><a href="{FORMS}" rel="noopener">Courses &amp; mock tests</a></li>
<li><a href="{NOTES}" rel="noopener">Notes</a></li>
<li><a href="{FORMS}/support-group" rel="noopener">Support group</a></li>
<li><a href="tel:{PHONE_TEL}">{PHONE}</a></li>
<li><a href="mailto:{EMAIL}">{EMAIL}</a></li></ul></div>
</div>
<p class="legal">© {datetime.date.today().year} PsychLogic. Founded by {FOUNDER}. Educational content, not a substitute for professional diagnosis or treatment.</p>
</div></footer>
"""

def scripts(depth, videos=False):
    v = f'<script src="{asset(depth, "/assets/js/videos.js")}" defer></script>\n' if videos else ""
    return f'{v}<script src="{asset(depth, "/assets/js/site.js")}" defer></script>\n</body>\n</html>\n'

ORG = {"@context": "https://schema.org", "@type": "EducationalOrganization", "@id": SITE + "/#org", "name": "PsychLogic",
       "url": SITE + "/", "logo": SITE + LOGO_IMG, "email": EMAIL, "slogan": "Where Psychology Meets Strategy",
       "telephone": PHONE_TEL, "founder": {"@type": "Person", "name": FOUNDER, "jobTitle": "Founder"},
       "sameAs": [YT]}

def card(depth, p, size=""):
    c = CAT[p["category"]]
    return (f'<a class="card {size} reveal" href="{link(depth, "blog/" + p["slug"] + "/")}">'
            f'{img_or_slot(depth, p["image"], p["image_hint"], "card-img tint-" + c[3], alt="")}'
            f'<span class="card-cat">{esc(c[1])}</span><span class="card-title">{esc(p["short"])}</span>'
            f'<span class="card-meta">{p["mins"]} min read</span></a>')

def search_box(idn="q", label="Search psychology topics", ph="Attachment styles, DSM-5-TR, Piaget…"):
    return (f'<div class="search" role="search"><label for="{idn}" class="search-label">{label}</label>'
            f'<div class="search-field">{ICON["search"]}<input id="{idn}" type="search" autocomplete="off" placeholder="{ph}" data-search></div>'
            f'<ul class="search-results" hidden></ul></div>')

# ---------------------------------------------------------------- pages
EXAMS = [
    ("GATE Psychology", "XH-C5 preparation with core concepts, research methods and timed practice.", "course-4", "lilac", "Research methods", "PLavKJEbHNt8M"),
    ("UGC NET / JRF Psychology", "Prepare for Paper 2 across all ten units, from foundations to emerging areas.", "course-1", "sage", "Research methods", "PLchM5mvB9Rsw"),
    ("CUET PG Psychology Mock Tests", "Practice for postgraduate entrance exams with timed sections and review.", "course-2", "sky", "Psychology 101", "PLarQaSs8rpY8"),
    ("RCI M.Phil / M.Psy Clinical Psychology", "Clinical modules and entrance practice for institutes such as NIMHANS, IHBAS and CIP.", "course-3", "blush", "Clinical modules", "PLHLzLg6iMgV4"),
    ("Clinical Psychology Mock Test Series", "Work through clinical concepts with sectional and full-length practice.", "course-5", "butter", "DSM-5-TR series", "PL-eFly0JFqpU6XpYhlg2yk4Kpd6XkI_Wv"),
    ("SET / SLET Psychology Mock Tests", "Review core topics and practice for state eligibility exams in psychology.", "course-6", "sky", "Psychological testing", "PL-eFly0JFqpUmMASuUy_gGCAawhcef7z9"),
]

EXAM_ART = {
    "course-4": ("GATE", "Psychology · XH-C5", "gate-logo.svg", "GATE 2027 logo"),
    "course-1": ("UGC NET / JRF", "Psychology · Paper 2", "ugc-logo.jpg", "University Grants Commission logo"),
    "course-2": ("CUET PG", "Psychology mock tests", "nta-logo.png", "National Testing Agency logo"),
}


def exam_card(i, title, description, image, tint, lesson_label, playlist):
    picture = img_or_slot(0, f"/assets/img/home/{image}.jpg", title, f"exam-img tint-{tint}")
    if image in EXAM_ART:
        exam_name, exam_detail, logo, logo_alt = EXAM_ART[image]
        picture = f"""<div class="exam-art exam-art-{image} tint-{tint}">
{img_or_slot(0, f"/assets/img/home/{image}-art.jpg", title, "exam-img exam-backdrop")}
<div class="exam-art-label"><img class="exam-mark" src="assets/img/home/{logo}" alt="{logo_alt}" loading="lazy" decoding="async">
<b>{exam_name}</b><span>{exam_detail}</span></div></div>"""
    return f"""<article class="exam" data-anim="up" style="--d:{(i % 3) * .09}s">
{picture}<div class="exam-body"><h3>{esc(title)}</h3><p>{esc(description)}</p>
<div class="exam-actions"><button class="btn registration-btn" type="button" data-registration="{esc(title)}">Registration closed</button>
<a class="text-link" href="https://www.youtube.com/playlist?list={playlist}">{esc(lesson_label)} ↗</a></div></div>
</article>"""


def home(posts):
    def split_words(text):
        return " ".join(f'<span class="w"><span style="--i:{i}">{esc(w)}</span></span>' for i, w in enumerate(text.split()))

    topics = ["DSM-5-TR", "Piaget", "Attachment styles", "Memory", "Conditioning", "Personality", "Research methods", "Social psychology", "Emotion", "Freud", "Erikson", "Maslow"]
    exams_row = ["UGC NET", "JRF", "CUET PG", "RCI M.Phil", "M.Psy", "NIMHANS", "IHBAS", "CIP Ranchi", "GATE XH", "PhD entrances"]
    tints = ["blush", "lilac", "butter", "sky", "sage"]
    def pills(items):
        one = "".join(f'<span class="pill tint-{tints[i % 5]}">{esc(t)}</span>' for i, t in enumerate(items))
        return one + one  # doubled for a seamless loop

    steps = [
        ("Watch it come alive", "Animated lectures turn dense theory into short, visual stories.", "/assets/img/home/step-1.jpg", "an animated lecture playing on a phone, pastel colours", "blush"),
        ("Remember it easily", "Notes, tables and memory hooks cut every unit down to what matters.", "/assets/img/home/step-2.jpg", "neat handwritten notes with pastel highlighters", "butter"),
        ("Prove it in a mock", "Real-pattern tests with a simple explanation for every option.", "/assets/img/home/step-3.jpg", "a student smiling at a laptop after a test", "sky"),
    ]
    step_media = "".join(
        f'<div class="story-frame{" on" if i == 0 else ""}" data-frame="{i}">{img_or_slot(0, s[2], s[3], "story-img tint-" + s[4])}</div>'
        for i, s in enumerate(steps))
    step_text = "".join(
        f'<li class="story-step" data-step="{i}"><div class="story-mob">{img_or_slot(0, s[2], s[3], "story-img tint-" + s[4])}</div>'
        f'<span class="story-n">{i + 1}</span><h3>{esc(s[0])}</h3><p>{esc(s[1])}</p></li>'
        for i, s in enumerate(steps))

    exam_cards = "".join(exam_card(i, *exam) for i, exam in enumerate(EXAMS))
    reads = "".join(card(0, p) for p in posts[:6])

    jsonld = [ORG, {"@context": "https://schema.org", "@type": "WebSite", "url": SITE + "/", "name": "PsychLogic"}]
    out = head(0, "PsychLogic | Psychology Explained, Animated",
               "Animated psychology lectures, illustrated notes and exam preparation for GATE, UGC NET/JRF, CUET PG and clinical entrances.", "", jsonld)
    out += nav(0)
    out += f"""<main id="main">
<section class="hero hero-anim">
<div class="blobs" aria-hidden="true"><i class="b1"></i><i class="b2"></i><i class="b3"></i><i class="b4"></i></div>
<div class="wrap hero-in">
<div class="hero-text">
<h1 class="split">{split_words("See psychology")} <em>{split_words("differently.")}</em></h1>
<p class="lead" data-anim="up" style="--d:.7s">Learn with free animated lessons, illustrated notes and practice for India’s psychology exams.</p>
<div class="hero-cta" data-anim="up" style="--d:.85s">
<a class="btn btn-dark" href="#lectures">{ICON['play']}<span>Watch free lectures</span></a>
<a class="btn btn-light" href="#courses">Explore exam prep</a>
</div>
</div>
<div class="hero-visual" data-anim="zoom" style="--d:.3s">
<div class="parallax" data-speed="-0.06">{img_or_slot(0, "/assets/img/home/hero.jpg", "PsychLogic artwork", "hero-img", eager=True)}</div>
<span class="float f1">Animated lectures</span>
<span class="float f2">Notes made simple</span>
<span class="float f3">Mock tests that teach</span>
<svg class="spin" viewBox="0 0 200 200" aria-hidden="true"><defs><path id="circ" d="M100,100 m-78,0 a78,78 0 1,1 156,0 a78,78 0 1,1 -156,0"/></defs>
<text><textPath href="#circ">WHERE PSYCHOLOGY MEETS STRATEGY ·</textPath></text></svg>
</div>
</div>
<a class="scroll-cue" href="#marquee" aria-label="Scroll down"><span></span></a>
</section>

<section class="marquee" id="marquee" aria-label="What we teach">
<div class="mq"><div class="mq-track">{pills(topics)}</div></div>
<div class="mq mq-rev"><div class="mq-track">{pills(exams_row)}</div></div>
</section>

<section class="statement"><div class="wrap">
<p class="scrub">We take the heaviest theories in psychology and turn them into simple, visual stories you remember in the exam hall.</p>
</div></section>

<section class="sec story" id="simpler"><div class="wrap">
<div class="sec-head" data-anim="up"><h2>How we make psychology simpler</h2></div>
<div class="story-grid">
<div class="story-media" aria-hidden="true">{step_media}</div>
<ol class="story-steps">{step_text}</ol>
</div>
</div></section>

<section class="sec sec-tint" id="lectures"><div class="wrap">
<div class="sec-head" data-anim="up"><h2>Watch psychology come to life</h2><a class="text-link" href="{YT}/playlists" rel="noopener">All YouTube playlists ↗</a></div>
<p class="section-intro">Free animated lessons and full-length classes from PsychLogic.</p>
<div class="tabs" id="vtabs" role="tablist" aria-label="Playlists" data-anim="up"></div>
<div class="playlist-meta" id="playlist-meta" hidden><p></p><a class="text-link" rel="noopener">Full playlist ↗</a></div>
<div class="rail" id="vrail" role="tabpanel" tabindex="0" aria-label="Lectures"></div>
<noscript><p><a href="{YT}/playlists">Browse free lectures on YouTube</a></p></noscript>
</div></section>

<section class="sec" id="courses"><div class="wrap">
<div class="sec-head" data-anim="up"><h2>Find your exam prep</h2><a class="text-link" href="{FORMS}">Registration hub ↗</a></div>
<div class="exams">{exam_cards}</div>
<div class="open-resources">
<a href="{NOTES}/"><strong>Psychology Notes</strong><span>Browse sample pages and get the notes ↗</span></a>
<a href="{FORMS}/support-group/"><strong>Support Group</strong><span>See group details and join ↗</span></a>
</div>
</div></section>

<section class="sec sec-tint"><div class="wrap">
<div class="sec-head" data-anim="up"><h2>Read &amp; learn</h2><a class="text-link" href="{link(0, 'blogs/')}">All guides</a></div>
<div class="cards">{reads}</div>
</div></section>

<section class="sec founder" id="founder"><div class="wrap founder-in">
<div class="founder-pic" data-anim="zoom"><div class="parallax" data-speed="0.05">{img_or_slot(0, "/assets/img/home/about.jpg", "PsychLogic study materials", "founder-img tint-lilac")}</div></div>
<div class="founder-text">
<h2 data-anim="up">Meet the founder</h2>
<p class="founder-name" data-anim="up" style="--d:.1s">{FOUNDER}</p>
<p class="founder-role" data-anim="up" style="--d:.15s">Founder, PsychLogic</p>
<p data-anim="up" style="--d:.2s">{FOUNDER} started PsychLogic with one belief: psychology should feel simple, never scary. That is why every topic here is taught through animation, plain words and practice that feels like the real exam.</p>
</div>
</div></section>

<section class="contact" id="contact"><div class="blobs" aria-hidden="true"><i class="b2"></i><i class="b4"></i></div><div class="wrap contact-in">
<h2 data-anim="up">Let's take your psychology to the next level</h2>
<p class="lead" data-anim="up" style="--d:.1s">Questions about courses, mock tests or notes? Call or write to us.</p>
<div class="contact-actions" data-anim="up" style="--d:.2s">
<a class="btn btn-dark btn-big" href="tel:{PHONE_TEL}">Call {PHONE}</a>
<a class="btn btn-light btn-big" href="mailto:{EMAIL}">{EMAIL}</a>
</div>
</div></section>
</main>
<dialog class="vmodal" id="vmodal" aria-labelledby="video-title"><div class="vbox">
<div class="vbar"><b id="video-title"></b><form method="dialog"><button type="submit" autofocus aria-label="Close video">×</button></form></div>
<div class="vframe"></div><a class="video-youtube" href="{YT}" target="_blank" rel="noopener">Watch on YouTube ↗</a></div></dialog>
<dialog class="registration-dialog" id="registration-dialog" aria-labelledby="registration-title" aria-describedby="registration-message">
<form method="dialog"><button type="submit" class="icon-btn dialog-close" autofocus aria-label="Close registration message">×</button></form>
<h2 id="registration-title">Registration closed</h2>
<p id="registration-message"></p>
<a class="btn btn-dark" href="#lectures" data-close-registration>Browse free lectures</a>
</dialog>
"""
    out += footer(0, posts) + scripts(0, videos=True)
    return out

def library(posts):
    theories = [p for p in posts if p.get("series") == "theory"]
    other_guides = [p for p in posts if p not in theories]
    groups = {}
    for p in sorted(posts, key=lambda p: p["short"].lower()):
        k = re.sub(r"[^A-Z]", "", p["short"][:1].upper()) or "#"
        groups.setdefault(k, []).append(p)
    az = "".join(f'<div class="az-group"><h3>{k}</h3><ul>' + "".join(
        f'<li><a href="{link(1, "blog/" + p["slug"] + "/")}">{esc(p["short"])}</a></li>' for p in v) + "</ul></div>" for k, v in sorted(groups.items()))
    cat_rows = "".join(
        f'<a class="cat-row tint-{c[3]}" href="{link(1, "blog/category/" + c[0] + "/")}"><b>{esc(c[1])}</b><span>{esc(c[2])}</span>'
        f'<span class="count">{sum(1 for p in posts if p["category"] == c[0])} guides</span></a>' for c in CATEGORIES)
    jsonld = [ORG, {"@context": "https://schema.org", "@type": "CollectionPage", "name": "Psychology topics A to Z", "url": SITE + "/blogs/"},
              {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                  {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
                  {"@type": "ListItem", "position": 2, "name": "Topics", "item": SITE + "/blogs/"}]}]
    out = head(1, "Psychology Topics A to Z: Simple Guides | PsychLogic",
               "Browse original guides to disorders, theory, development, learning, social psychology, research and exam preparation.", "blogs/", jsonld)
    out += nav(1, "blog")
    out += f"""<main id="main">
<section class="hero hero-small blog-hero" id="search"><div class="wrap cat-hero">
<div><h1>The Psychology Blog</h1>
<p class="lead">Explore {len(posts)} illustrated guides, from the science of memory to the way groups shape our decisions.</p>
{search_box()}</div>
{img_or_slot(1, "/assets/img/home/about.jpg", "books in afternoon light", "cat-hero-img", eager=True)}
</div></section>
<section class="sec"><div class="wrap">
<div class="sec-head"><h2>Psychology theories explained in simple words</h2></div>
<div class="cards theory-cards">{''.join(card(1, p) for p in theories)}</div>
</div></section>
<section class="sec sec-tint"><div class="wrap">
<div class="sec-head"><h2>Browse by theme</h2></div>
<div class="cat-rows">{cat_rows}</div>
</div></section>
<section class="sec"><div class="wrap">
<div class="sec-head"><h2>More psychology guides</h2></div>
<div class="cards">{''.join(card(1, p) for p in other_guides[:6])}</div>
</div></section>
<section class="sec sec-tint"><div class="wrap">
<div class="sec-head"><h2>A to Z</h2></div>
<div class="az">{az}</div>
</div></section>
</main>
"""
    out += footer(1, posts) + scripts(1)
    return out

def category_page(c, posts):
    items = [p for p in posts if p["category"] == c[0]]
    body = "".join(card(3, p) for p in items) or '<p class="empty">New guides for this theme are on their way.</p>'
    jsonld = [{"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
        {"@type": "ListItem", "position": 2, "name": "Topics", "item": SITE + "/blogs/"},
        {"@type": "ListItem", "position": 3, "name": c[1], "item": f"{SITE}/blog/category/{c[0]}/"}]}]
    out = head(3, f"{c[1]}: Psychology Guides | PsychLogic", c[2] + " Simple, exam-friendly guides by PsychLogic.", f"blog/category/{c[0]}/", jsonld)
    out += nav(3, "blog")
    out += f"""<main id="main">
<section class="hero hero-small tint-{c[3]}"><div class="wrap cat-hero">
<div><nav class="crumbs" aria-label="Breadcrumb"><a href="{link(3, '')}">Home</a> / <a href="{link(3, 'blogs/')}">Topics</a></nav>
<h1>{esc(c[1])}</h1><p class="lead">{esc(c[2])}</p></div>
{img_or_slot(3, "/assets/img/categories/" + c[0] + ".jpg", c[4], "cat-hero-img")}
</div></section>
<section class="sec"><div class="wrap"><div class="cards">{body}</div></div></section>
</main>
"""
    out += footer(3, posts) + scripts(3)
    return out

def post_page(p, posts):
    c = CAT[p["category"]]
    url = f"{SITE}/blog/{p['slug']}/"
    toc = re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', p["body"])
    vid = ""
    intro = f'<p class="theory-hook">{esc(p["hook"])}</p>' if p.get("hook") else f'<p class="lead">{esc(p["description"])}</p>'
    illustration = img_or_slot(2, p["image"], p["image_hint"], "a-img tint-" + c[3],
                               alt=p.get("image_alt", ""), eager=bool(p.get("hook")))
    if p.get("series") == "theory":
        illustration = f'<figure class="theory-illustration">{illustration}</figure>'
    if p.get("video"):
        parts = [x.strip() for x in p["video"].split("|")]
        vid_id, vtitle, vdur = (parts + ["", "", ""])[:3]
        vid = f'<div class="vembed" data-yt="{esc(vid_id)}" data-title="{esc(vtitle)}" data-dur="{esc(vdur)}"><a href="https://www.youtube.com/watch?v={esc(vid_id)}">Watch: {esc(vtitle)}</a></div>'
    take = ""
    if p["takeaways"]:
        take = '<aside class="takeaways"><h2 class="takeaways-h">Key takeaways</h2><ul>' + "".join(f"<li>{esc(t)}</li>" for t in p["takeaways"]) + "</ul></aside>"
    faq = ""
    if p["faq"]:
        faq = '<h2 id="faq">Frequently asked questions</h2><div class="faq">' + "".join(
            f"<details><summary>{esc(q)}</summary><p>{a}</p></details>" for q, a in p["faq"]) + "</div>"
    refs = ""
    if p["references"]:
        refs = '<h2 id="sources">Sources</h2><ol class="refs">' + "".join(f"<li>{esc(r)}</li>" for r in p["references"]) + "</ol>"
    related = [q for q in posts if q["slug"] != p["slug"] and q["category"] == p["category"]]
    related += [q for q in posts if q["slug"] != p["slug"] and q not in related]
    jsonld = [
        {"@context": "https://schema.org", "@type": "Article", "headline": p["title"], "description": p["description"],
         "image": SITE + (p["image"] if has_file(p["image"]) else "/assets/img/og-image.png"),
         "datePublished": p["date"], "dateModified": p["updated"],
         "author": {"@type": "Organization", "name": "Team PsychLogic", "url": SITE + "/"},
         "publisher": {"@type": "Organization", "name": "PsychLogic", "logo": {"@type": "ImageObject", "url": SITE + LOGO_IMG}},
         "mainEntityOfPage": url, "articleSection": c[1], "keywords": p.get("keywords", ""), "inLanguage": "en-IN"},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": c[1], "item": f"{SITE}/blog/category/{c[0]}/"},
            {"@type": "ListItem", "position": 3, "name": p["short"], "item": url}]}]
    if p["faq"]:
        jsonld.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": html.unescape(re.sub(r"<[^>]+>", "", a))}} for q, a in p["faq"]]})
    out = head(2, f'{p["title"]} | PsychLogic', p["description"], f"blog/{p['slug']}/", jsonld, "article", p["image"])
    out += '<div class="progress" aria-hidden="true"></div>' + nav(2, "blog")
    toc_html = "".join(f'<li><a href="#{i}">{re.sub("<[^>]+>", "", t)}</a></li>' for i, t in toc)
    out += f"""<main id="main" class="article">
<div class="wrap">
<nav class="crumbs" aria-label="Breadcrumb"><a href="{link(2, '')}">Home</a> / <a href="{link(2, 'blog/category/' + c[0] + '/')}">{esc(c[1])}</a></nav>
<header class="a-head">
<h1>{esc(p["title"])}</h1>
{intro}
<p class="byline">By Team PsychLogic <span aria-hidden="true">|</span> Updated <time datetime="{p['updated']}">{nice_date(p['updated'])}</time> <span aria-hidden="true">|</span> {p['mins']} min read</p>
</header>
{illustration}
<div class="a-grid">
<article class="prose">
{take}
{p["body"]}
{vid}
{faq}
{refs}
<div class="a-cta"><h2 class="a-cta-h">Studying this for an exam?</h2><p>Free animated lectures, mock tests with explanations and notes for psychology students everywhere.</p>
<p><a class="btn btn-dark" href="{YT}" rel="noopener">{ICON['yt']}<span>Watch lectures</span></a> <a class="btn btn-light" href="{FORMS}" rel="noopener">See courses</a></p></div>
</article>
<aside class="toc" aria-label="On this page"><h2 class="toc-h">On this page</h2><ol>{toc_html}</ol></aside>
</div>
<section class="sec related"><div class="sec-head"><h2>Keep reading</h2></div>
<div class="cards">{''.join(card(2, q) for q in related[:3])}</div></section>
</div>
</main>
"""
    out += footer(2, posts) + scripts(2)
    return out

def not_found(posts):
    out = head(0, "Page not found | PsychLogic", "This page could not be found.", "404.html", noindex=True)
    out = out.replace('href="assets/', 'href="/assets/').replace('href="site.webmanifest', 'href="/site.webmanifest').replace('data-root=""', 'data-root="/"')
    n = nav(0).replace('href="./"', 'href="/"').replace('href="blog/', 'href="/blog/').replace('href="#', 'href="/#').replace('src="assets/', 'src="/assets/')
    out += n + f"""<main id="main"><section class="hero hero-small"><div class="wrap">
<h1>We couldn't find that page</h1><p class="lead">It may have moved. Try searching for the topic instead.</p>
{search_box()}<p><a class="btn btn-dark" href="/">Go to the homepage</a></p></div></section></main>
"""
    out += footer(0, posts).replace('href="blog/', 'href="/blog/') + '<script src="/assets/js/site.js" defer></script>\n</body>\n</html>\n'
    return out

# ---------------------------------------------------------------- write
def write(rel, text):
    full = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(text)

def main():
    posts = load_posts()
    # The home page (index.html) is now hand-made (bee design) and is NOT rebuilt here.
    # To go back to the generated home page, remove the "#" from the next line.
    # write("index.html", home(posts))
    blog = library(posts)
    write("blogs/index.html", blog)
    write("blog/index.html", blog)
    for c in CATEGORIES:
        write(f"blog/category/{c[0]}/index.html", category_page(c, posts))
    for p in posts:
        write(f"blog/{p['slug']}/index.html", post_page(p, posts))
    write("404.html", not_found(posts))
    index = [{"t": p["short"], "d": p["description"], "c": CAT[p["category"]][1], "k": p.get("keywords", ""), "u": "blog/" + p["slug"] + "/"} for p in posts]
    write("blog/search-index.json", json.dumps(index, ensure_ascii=False))
    urls = [("", "1.0"), ("blogs/", "0.9"), ("practice/", "0.9"), ("ad/", "0.7")] + [(f"blog/category/{c[0]}/", "0.6") for c in CATEGORIES] + [(f"blog/{p['slug']}/", "0.8") for p in posts]
    upd = {f"blog/{p['slug']}/": p["updated"] for p in posts}
    today = datetime.date.today().isoformat()
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
          "".join(f"  <url><loc>{SITE}/{u}</loc><lastmod>{upd.get(u, today)}</lastmod><priority>{pr}</priority></url>\n" for u, pr in urls) + "</urlset>\n")
    missing = [p["image"] for p in posts if not has_file(p["image"])]
    print(f"Built {len(posts)} topic pages, {len(CATEGORIES)} categories, homepage, library, sitemap.")
    if missing:
        print(f"{len(missing)} topic images still to add (pastel placeholders shown): " + ", ".join(missing))

if __name__ == "__main__":
    main()
