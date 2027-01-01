#!/usr/bin/env python3
"""Build the blog from blog/_src/*.html.

Run from the repo root after editing a post:  python3 tools/blog_build.py

Each source file starts with an HTML comment holding a JSON header, then the
post body:

    <!--{
      "slug": "garmin-setup-first-hyrox",
      "title": "How to set up your Garmin for your first HYROX",
      "seo_title": "...",          (optional, the <title>; " | ROXZONE" is added)
      "description": "...",
      "card": "...",               (optional, the line on cards; defaults to description)
      "date": "2026-11-20",
      "updated": "2026-11-20",     (optional)
      "category": "Setup",         (one of CATEGORIES; the label on cards and the index filter)
      "order": 1,                  (ties on the same date: lower first)
      "image": "assets/guide/06-run.webp",
      "hero": ["garmin-setup-first-hyrox", "alt text"],   (optional photo under the title: assets/blog/<name>-1440.webp,
                                                           -720.webp, -1440.jpg, and <name>-share.jpg for link previews)
      "share": "best-hyrox-apps-for-garmin",   (optional, when there is no hero: assets/blog/<name>-share.jpg, 1200x630,
                                                 for link previews only)
      "guide": [["race-plan", "Race Plan in the guide"]],
      "related": ["first-hyrox-pacing"]
    }-->
    <p class="post__lede">...</p>
    ...

Shorthand in the body (kept out of Google Translate, with the space inside so
the translated text keeps its gaps):
    {{*LAP}}        a button name, bold
    {{Sled Push}}   a station or watch term

A post written in another language lives in blog/_src/<lang>/ and names the
English post it belongs to ("translates": "<english slug>"). It is built to
/<lang>/blog/<slug>/ with its own menu, dates and labels (LANGS below), and the
two pages point at each other with hreflang links. i18n.js sends a reader who
chose that language to it, and leaves Google Translate off there. Links in its
body are relative to /<lang>/blog/<slug>/, so the site root is "../../../".
Such posts stay out of the English index, the feed and the home page strip.

Writes blog/<slug>/index.html, blog/index.html, blog/feed.xml and the blog
block of sitemap.xml. Standard library only. Output is committed: GitHub
Pages serves it as it is, and the leading underscore keeps _src off the site.
"""
import datetime, html, json, math, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "blog", "_src")
SITE = "https://roxzone.app"
STORE = "https://apps.garmin.com/apps/95ff2e3b-7417-4bcf-8ced-7e4b70113616"
V = {"styles": "87", "blog": "16", "pixel": "5", "i18n": "9", "headroom": "2", "favicon": "2"}
OG_IMAGE = SITE + "/og-v2.jpg"
# The index filter shows these in this order, only the ones in use.
CATEGORIES = ["Setup", "Race day", "Pacing", "Training", "Stations", "Compare", "Updates"]

# Everything on a post page that is not the post itself, per language. A new
# language needs an entry here, a folder in blog/_src and nothing else.
LANGS = {
    "en": {
        "locale": "en_US", "months": None, "menu": "Menu", "guide": "Guide", "blog": "Blog", "home": "Home",
        "badge": "Available on the Connect IQ Store", "switch": "Store or account", "my": "My",
        "f_guide": "User Guide", "f_featured": "Get featured", "f_privacy": "Privacy Policy",
        "f_refund": "Refund Policy", "f_support": "Support",
        "legal": "ROXZONE is an independent training tool and is not affiliated with or endorsed by HYROX.",
        "rights": "All rights reserved.", "min": "min read", "updated": "Updated", "faq": "Common questions",
        "next": "Read next", "end_eyebrow": "ROXZONE for Garmin", "end_title": "Race your next HYROX with a plan",
        "end_text": "Choose your category and start. Every run and station named, the Roxzone timed, and your goal split into a target for every leg, with ahead or behind on your wrist the whole way. One-time purchase, no subscription.",
        "end_store": "Get it on Connect IQ", "end_plan": "Build your race plan",
        "more_eyebrow": "More from Chan Digital", "more_cta": "See Katana",
        "more_text": "A Garmin watch face in digital, analog or hybrid style. You pick the data it shows and one of twelve colour themes.",
        "categories": {},
    },
    "de": {
        "locale": "de_DE",
        "months": ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober",
                   "November", "Dezember"],
        "menu": "Menü", "guide": "Anleitung", "blog": "Blog", "home": "Startseite",
        "badge": "Im Connect IQ Store verfügbar", "switch": "Store oder Konto", "my": "Mein",
        "f_guide": "Anleitung", "f_featured": "Featured werden", "f_privacy": "Datenschutz",
        "f_refund": "Rückerstattung", "f_support": "Support",
        "legal": "ROXZONE ist ein unabhängiges Trainingstool und steht in keiner Verbindung zu HYROX.",
        "rights": "Alle Rechte vorbehalten.", "min": "Min. Lesezeit", "updated": "Aktualisiert am",
        "faq": "Häufige Fragen", "next": "Weiterlesen", "end_eyebrow": "ROXZONE für Garmin",
        "end_title": "Dein nächstes HYROX mit Plan",
        "end_text": "Kategorie wählen und starten. Jeder Lauf und jede Station hat einen Namen, die Roxzone wird gestoppt, und aus deiner Zielzeit wird eine Vorgabe für jeden Abschnitt. Ob du vorn oder hinten liegst, siehst du die ganze Zeit am Handgelenk. Einmal kaufen, kein Abo.",
        "end_store": "Im Connect IQ Store laden", "end_plan": "Rennplan erstellen",
        "more_eyebrow": "Auch von Chan Digital", "more_cta": "Katana ansehen",
        "more_text": "Ein Watchface für Garmin: digital, analog oder hybrid. Du wählst, welche Daten es zeigt, und eines von zwölf Farbthemen.",
        "categories": {"Setup": "Einrichtung", "Race day": "Wettkampftag", "Pacing": "Pacing", "Compare": "Vergleich",
                       "Training": "Training", "Stations": "Stationen", "Updates": "Neuigkeiten"},
    },
    "fr": {
        "locale": "fr_FR",
        "months": ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
                   "novembre", "décembre"],
        "menu": "Menu", "guide": "Guide", "blog": "Blog", "home": "Accueil",
        "badge": "Disponible sur le Connect IQ Store", "switch": "Boutique ou compte", "my": "Mon",
        "f_guide": "Guide d'utilisation", "f_featured": "Être mis en avant", "f_privacy": "Confidentialité",
        "f_refund": "Remboursement", "f_support": "Assistance",
        "legal": "ROXZONE est un outil d'entraînement indépendant, sans lien avec HYROX ni approbation de sa part.",
        "rights": "Tous droits réservés.", "min": "min de lecture", "updated": "Mis à jour le",
        "faq": "Questions fréquentes", "next": "À lire ensuite", "end_eyebrow": "ROXZONE pour Garmin",
        "end_title": "Courez votre prochain HYROX avec un plan",
        "end_text": "Choisissez votre catégorie et partez. Chaque run et chaque station a son nom, la Roxzone est chronométrée, et votre objectif devient un temps cible pour chaque segment. Votre avance ou votre retard reste affiché à votre poignet pendant toute la course. Un seul achat, sans abonnement.",
        "end_store": "Télécharger sur Connect IQ", "end_plan": "Créer votre plan de course",
        "more_eyebrow": "Également par Chan Digital", "more_cta": "Découvrir Katana",
        "more_text": "Un cadran pour Garmin, numérique, analogique ou hybride. Vous choisissez les données affichées et l'un des douze thèmes de couleurs.",
        "categories": {"Setup": "Réglages", "Race day": "Jour de course", "Pacing": "Allure", "Compare": "Comparatif",
                       "Training": "Entraînement", "Stations": "Stations", "Updates": "Nouveautés"},
    },
}


def esc(s):
    return html.escape(s, quote=True)


def shorthand(body, lang="en"):
    # The gap next to a shielded word goes inside it as &nbsp; (Google drops a
    # plain space there). A side gets one when the source had a space or a
    # letter right against the braces: "press{{*LAP}}at" and "press {{*LAP}} at"
    # both come out as "press<strong>&nbsp;LAP&nbsp;</strong>at".
    def one(m):
        start, end = m.start(), m.end()
        before = body[start - 1] if start else ""
        after = body[end] if end < len(body) else ""
        star, word = m.group(2), m.group(3)
        if lang != "en":
            # Written in its own language: Google never touches the page, so
            # plain spaces do, and lines can break beside the word.
            tag = "strong" if star else "span"
            return '%s<%s class="notranslate" translate="no">%s</%s>%s' % (m.group(1), tag, word, tag, m.group(4))
        lead = m.group(1) or before.isalnum()
        tail = m.group(4) or after.isalnum()
        inner = ("&nbsp;" if lead else "") + word + ("&nbsp;" if tail else "")
        # A shielded word that ends a sentence with another one after it:
        # Google drops the full stop and glues the next sentence on
        # ("LAPDas ist..."). Inside the shield, with the gap, it survives.
        if m.group(4) == ". ":
            inner = ("&nbsp;" if lead else "") + word + ".&nbsp;"
        tag = "strong" if star else "span"
        return '<%s class="notranslate" translate="no">%s</%s>' % (tag, inner, tag)
    return re.sub(r"( ?)\{\{(\*?)([^{}]+?)\}\}(\. (?=[^<\s])| ?)", one, body)


def read_posts():
    posts = []
    for lang in LANGS:
        folder = SRC if lang == "en" else os.path.join(SRC, lang)
        if os.path.isdir(folder):
            posts += [read_post(folder, name, lang) for name in sorted(os.listdir(folder)) if name.endswith(".html")]
    posts.sort(key=lambda p: (p["date"], -p.get("order", 0)), reverse=True)
    # Pages that are the same article in another language, English first.
    english = {p["slug"]: p for p in posts if p["lang"] == "en"}
    for p in posts:
        base = p["slug"] if p["lang"] == "en" else p.get("translates")
        if base not in english:
            sys.exit("%s: \"translates\" must name an English post" % p["slug"])
        p["versions"] = [english[base]] + [q for q in posts if q["lang"] != "en" and q.get("translates") == base]
    return posts


def read_post(folder, name, lang):
    raw = open(os.path.join(folder, name), encoding="utf-8").read()
    m = re.match(r"\s*<!--(.*?)-->\s*", raw, re.S)
    if not m:
        sys.exit("%s: no JSON header" % name)
    meta = json.loads(m.group(1))
    meta["lang"] = lang
    meta["body"] = shorthand(raw[m.end():].strip(), lang)
    if meta["slug"] + ".html" != name:
        sys.exit("%s: slug does not match the file name" % name)
    meta.setdefault("updated", meta["date"])
    meta.setdefault("card", meta["description"])
    meta.setdefault("related", [])
    meta.setdefault("guide", [])
    meta.setdefault("faq", [])
    meta.setdefault("keywords", [])
    # Search results cut a title at about 60 characters and a description
    # at about 155; say so here instead of finding out in the results.
    full_title = (meta.get("seo_title") or meta["title"]) + " | ROXZONE"
    if len(full_title) > 60:
        print("note: %s title is %d characters (60 is the cut)" % (name, len(full_title)))
    if len(meta["description"]) > 158:
        print("note: %s description is %d characters (155 is the cut)" % (name, len(meta["description"])))
    if meta.get("category") not in CATEGORIES:
        sys.exit("%s: category must be one of %s" % (name, ", ".join(CATEGORIES)))
    words = len(re.sub(r"<[^>]+>", " ", meta["body"]).split())
    meta["words"] = words
    meta["minutes"] = max(1, int(math.ceil(words / 220.0)))
    meta["path"] = ("" if lang == "en" else lang + "/") + "blog/%s/" % meta["slug"]
    meta["url"] = SITE + "/" + meta["path"]
    return meta


def nice_date(iso, lang="en"):
    d = datetime.date.fromisoformat(iso)
    if LANGS[lang]["months"]:
        day = "%d." % d.day if lang == "de" else "1er" if lang == "fr" and d.day == 1 else str(d.day)
        return "%s %s %d" % (day, LANGS[lang]["months"][d.month - 1], d.year)
    return "%d %s %d" % (d.day, d.strftime("%B"), d.year)


def head(r, title, desc, canonical, og_type, extra="", og_image=None, og_size=(1440, 720), lang="en", versions=()):
    og_image = og_image or OG_IMAGE
    # data-native-lang tells i18n.js and pixel.js the page is written in this
    # language, not translated by Google.
    native = "" if lang == "en" else ' data-native-lang="%s"' % lang
    alts = ""
    if len(versions) > 1:
        alts = "".join('  <link rel="alternate" hreflang="%s" href="%s">\n' % (v["lang"], v["url"]) for v in versions)
        alts += '  <link rel="alternate" hreflang="x-default" href="%s">\n' % versions[0]["url"]
    return """<!doctype html>
<html lang="{lang}"{native}>

<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <meta name="description" content="{desc}">
  <meta name="robots" content="index, follow, max-image-preview:large">
  <meta name="theme-color" content="#0b0b0c">
  <link rel="canonical" href="{canonical}">
{alts}  <link rel="alternate" type="application/atom+xml" title="ROXZONE blog" href="{site}/blog/feed.xml">

  <meta property="og:type" content="{og_type}">
  <meta property="og:site_name" content="ROXZONE">
  <meta property="og:title" content="{title}">
  <meta property="og:description" content="{desc}">
  <meta property="og:url" content="{canonical}">
  <meta property="og:image" content="{og_image}">
  <meta property="og:image:width" content="{ogw}">
  <meta property="og:image:height" content="{ogh}">
  <meta property="og:locale" content="{locale}">
{extra}
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{title}">
  <meta name="twitter:description" content="{desc}">
  <meta name="twitter:image" content="{og_image}">

  <link rel="icon" type="image/png" href="{r}favicon.png?v={vf}">
  <link rel="apple-touch-icon" href="{r}favicon.png?v={vf}">

  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap"
    rel="stylesheet">
  <link rel="stylesheet" href="{r}styles.css?v={vs}">
  <link rel="stylesheet" href="{r}blog.css?v={vb}">
""".format(title=esc(title), desc=esc(desc), canonical=canonical, og_type=og_type, site=SITE,
           og_image=og_image, ogw=og_size[0], ogh=og_size[1], extra=extra, r=r,
           lang=lang, native=native, alts=alts, locale=LANGS[lang]["locale"], vf=V["favicon"], vs=V["styles"], vb=V["blog"])


def topbar(r, lang="en"):
    return """<body>
  <header class="topbar" data-headroom>
    <a href="{r}" class="topbar__brand notranslate" translate="no">ROXZONE</a>
    <button type="button" class="topbar__burger" aria-label="{menu}" aria-expanded="false" aria-controls="topnav"><i></i><i></i><i></i></button>
    <nav class="topbar__nav" id="topnav">
      <a href="{r}userguide/" class="topbar__tab topbar__tab--dim">{guide}</a>
      <a href="{r}faq/" class="topbar__tab topbar__tab--dim notranslate" translate="no">FAQ</a>
      <a href="{r}blog/" class="topbar__tab topbar__tab--active">{blog}</a>
      <a class="topbar__store" href="{store}" target="_blank" rel="noopener"><img src="{r}assets/connect-iq-badge-black.svg" width="278" height="95" alt="{badge}" loading="lazy" decoding="async"></a>
    </nav>
    <nav class="modeswitch" aria-label="{switch}">
      <a href="{r}" class="modeswitch__opt modeswitch__opt--on notranslate" translate="no">Store</a>
      <a href="/me" class="modeswitch__opt">{my}<span class="notranslate" translate="no">&nbsp;ROXZONE</span></a>
    </nav>
    <div class="topbar__lang" data-lang-picker></div>
  </header>
""".format(r=r, store=STORE, **LANGS[lang])


def footer(r, lang="en"):
    return """
  <footer class="site-footer">
    <nav class="site-footer__links">
      <a href="{r}">{home}</a>
      <a href="{r}userguide/">{f_guide}</a>
      <a href="{r}faq/">FAQ</a>
      <a href="https://www.instagram.com/roxzone.app" target="_blank" rel="noopener">Instagram</a>
      <a href="{r}featured/?from=footer">{f_featured}</a>
      <a href="https://www.reddit.com/r/roxzone_app/" target="_blank" rel="noopener">Reddit</a>
      <a href="{r}privacy/">{f_privacy}</a>
      <a href="{r}refund/">{f_refund}</a>
      <a href="mailto:hello@roxzone.app">{f_support}</a>
    </nav>
    <p class="site-footer__legal">{legal}</p>
    <p class="site-footer__copy">© 2026 Chan Digital. {rights}</p>
  </footer>

  <script src="{r}i18n.js?v={vi}"></script>
  <script src="{r}headroom.js?v={vh}"></script>
</body>

</html>
""".format(r=r, vi=V["i18n"], vh=V["headroom"], **LANGS[lang])


def pixel(r):
    return '  <script src="%spixel.js?v=%s" defer></script>\n' % (r, V["pixel"])


def ld(obj):
    return '  <script type="application/ld+json">\n%s\n  </script>\n' % json.dumps(obj, indent=2, ensure_ascii=False)


ORG = {"@type": "Organization", "name": "ROXZONE", "url": SITE + "/", "logo": SITE + "/app-icon.png"}


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def card(p, r, heading="h3", feature=False):
    # Text only. The index lays these out as rows (the newest as a lead),
    # the home page and "Read next" as columns; blog.css does both.
    return """      <a class="blog-card{feat}" href="{r}{path}" data-cat="{cat_id}">
        <span class="blog-card__meta"><span class="blog-card__cat blog-card__cat--{cat_id}">{cat}</span><span aria-hidden="true"> · </span>{date}</span>
        <{h} class="blog-card__title">{title}</{h}>
        <span class="blog-card__text">{card}</span>
        <span class="blog-card__more">{mins} {min}<span aria-hidden="true"> &rarr;</span></span>
      </a>
""".format(feat=" blog-card--feature" if feature else "", r=r, path=p["path"], min=LANGS[p["lang"]]["min"], mins=p["minutes"], h=heading,
           title=esc(p["title"]), card=esc(p["card"]), cat=esc(LANGS[p["lang"]]["categories"].get(p["category"], p["category"])), cat_id=slugify(p["category"]),
           date=nice_date(p["date"], p["lang"]))


def row(p, r):
    """A post on the blog index: category and date, title, summary, and the
    reading time set like a split time on the right."""
    return """      <a class="blog-row" href="{r}blog/{slug}/" data-cat="{cat_id}">
        <span class="blog-row__main">
          <span class="blog-row__meta"><span class="blog-row__cat blog-row__cat--{cat_id}">{cat}</span><span class="blog-row__date">{date}</span></span>
          <h2 class="blog-row__title">{title}</h2>
          <span class="blog-row__text">{card}</span>
        </span>
        <span class="blog-row__time"><span class="blog-row__num notranslate" translate="no">{mins}</span><span class="blog-row__unit">min read</span></span>
        <span class="blog-row__arrow" aria-hidden="true">&rarr;</span>
      </a>
""".format(r=r, slug=p["slug"], mins=p["minutes"], title=esc(p["title"]), card=esc(p["card"]),
           cat=esc(p["category"]), cat_id=slugify(p["category"]), date=nice_date(p["date"]))


def closing(p, r, lang="en"):
    guide = p["guide"] if p else []
    links = ""
    if guide:
        links = ('        <ul class="post-end__links">%s\n        </ul>\n'
                 % "".join('\n          <li><a href="%suserguide/#%s">%s</a></li>' % (r, a, esc(t)) for a, t in guide))
    return """
      <aside class="post-end" aria-labelledby="post-end-title">
        <p class="post-end__eyebrow">{end_eyebrow}</p>
        <h2 id="post-end-title" class="post-end__title">{end_title}</h2>
        <p class="post-end__text">{end_text}</p>
        <div class="post-end__ctas">
          <a class="post-btn" href="{store}" target="_blank" rel="noopener">{end_store}</a>
          <a class="post-btn post-btn--ghost" href="/me/plan">{end_plan}</a>
        </div>
{links}      </aside>
""".format(store=STORE, links=links, **LANGS[lang])


def more(r, lang="en"):
    """The last thing on every post: one other Chan Digital app. Katana is free
    while in beta; its price is left out because these pages would outlive it."""
    return """
      <a class="post-more" href="https://chandigital.in/katana/" target="_blank" rel="noopener">
        <img class="post-more__img" src="{r}assets/fleet/katana.webp" width="480" height="480" loading="lazy" decoding="async" alt="">
        <span class="post-more__body">
          <span class="post-more__eyebrow">{more_eyebrow}</span>
          <span class="post-more__name notranslate" translate="no">Katana</span>
          <span class="post-more__text">{more_text}</span>
          <span class="post-more__cta">{more_cta}<span aria-hidden="true"> &rarr;</span></span>
        </span>
      </a>
""".format(r=r, **LANGS[lang])


def plain(text):
    """Shorthand out, for places that take plain text (structured data)."""
    return re.sub(r"\{\{\*?([^{}]+?)\}\}", r"\1", text)


def faq_section(p):
    # The questions people type into a search box, answered in two or three
    # sentences from what the post already says. The same list feeds the
    # FAQPage data, so the page and its data cannot drift apart.
    if not p["faq"]:
        return ""
    rows = "".join('        <h3>%s</h3>\n        <p>%s</p>\n' % (esc(q), shorthand(a, p["lang"])) for q, a in p["faq"])
    return ('\n        <section class="post-faq" aria-labelledby="post-faq-title">\n'
            '        <h2 id="post-faq-title">%s</h2>\n%s        </section>\n') % (LANGS[p["lang"]]["faq"], rows)


def post_page(p, posts):
    lang = p["lang"]
    words = LANGS[lang]
    r = "../" * p["path"].count("/")
    title = (p.get("seo_title") or p["title"]) + " | ROXZONE"
    extra = ('  <meta property="article:published_time" content="%sT08:00:00Z">\n'
             '  <meta property="article:modified_time" content="%sT08:00:00Z">\n') % (p["date"], p["updated"])
    image = SITE + "/" + p["image"]
    hero, share, share_size = "", None, (1440, 720)
    if p.get("hero"):
        name, alt = p["hero"]
        base = "assets/blog/" + name
        share, share_size = SITE + "/" + base + "-share.jpg", (1200, 630)
        image = share
        # Phones get a tighter 3:2 crop when one exists, so the watch stays readable.
        phone = ""
        if os.path.exists(os.path.join(ROOT, base + "-phone.webp")):
            phone = '          <source media="(max-width: 640px)" type="image/webp" srcset="%s%s-phone.webp" width="1080" height="720">\n' % (r, base)
        hero = """      <figure class="post__hero">
        <picture>
{phone}          <source type="image/webp" srcset="{r}{b}-720.webp 720w, {r}{b}-1440.webp 1440w" sizes="(max-width: 760px) 100vw, 720px">
          <img src="{r}{b}-1440.jpg" width="1440" height="810" fetchpriority="high" decoding="async" alt="{alt}">
        </picture>
      </figure>
""".format(r=r, b=base, alt=esc(alt), phone=phone)
    elif p.get("share"):
        # A link-preview image with no photo under the title.
        share, share_size = SITE + "/assets/blog/" + p["share"] + "-share.jpg", (1200, 630)
        image = share
    posting = {"@type": "BlogPosting", "@id": p["url"] + "#post", "headline": p["title"],
               "description": p["description"], "image": [image, OG_IMAGE],
               "datePublished": p["date"], "dateModified": p["updated"],
               "inLanguage": lang, "mainEntityOfPage": p["url"],
               "articleSection": p["category"], "wordCount": p["words"],
               "isPartOf": {"@type": "Blog", "name": "ROXZONE blog", "url": SITE + "/blog/"},
               "author": ORG, "publisher": ORG}
    if p["keywords"]:
        posting["keywords"] = ", ".join(p["keywords"])
    graph = [
        posting,
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": words["home"], "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Blog", "item": SITE + "/blog/"},
            {"@type": "ListItem", "position": 3, "name": p["title"], "item": p["url"]}]},
    ]
    if p["faq"]:
        graph.append({"@type": "FAQPage", "@id": p["url"] + "#faq", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": plain(a)}}
            for q, a in p["faq"]]})
    data = ld({"@context": "https://schema.org", "@graph": graph})
    rel = [q for s in p["related"] for q in posts if q["slug"] == s and q["lang"] == lang]
    read_next = ""
    if rel:
        read_next = ('\n      <section class="post-next" aria-labelledby="post-next-title">\n'
                     '        <h2 id="post-next-title" class="post-next__title">%s</h2>\n'
                     '        <div class="blog-grid blog-grid--two">\n%s        </div>\n      </section>\n'
                     ) % (words["next"], "".join(card(q, r) for q in rel))
    updated = ""
    if p["updated"] != p["date"]:
        updated = ' · %s <time datetime="%s">%s</time>' % (words["updated"], p["updated"], nice_date(p["updated"], lang))
    return (head(r, title, p["description"], p["url"], "article", extra, share, share_size, lang, p["versions"]) + data + pixel(r) + "</head>\n\n"
            + topbar(r, lang) + """
  <main class="page-shell">
    <article class="post">
      <h1 class="post__title">{title}</h1>
      <p class="post__meta"><time datetime="{date}">{nice}</time>{updated} · {mins} {min}</p>
{hero}
      <div class="post__body">
{body}
{faq}      </div>
{closing}{read_next}{more}    </article>
  </main>
""".format(title=esc(p["title"]), hero=hero, cat=esc(p["category"]), date=p["date"], nice=nice_date(p["date"], lang), updated=updated,
           min=words["min"], mins=p["minutes"], body=p["body"], faq=faq_section(p), closing=closing(p, r, lang), read_next=read_next, more=more(r, lang))
            + footer(r, lang))


def index_page(posts):
    r = "../"
    title = "Blog: HYROX on your Garmin | ROXZONE"
    desc = ("Articles for HYROX athletes with a Garmin watch: setting up your watch, race day, "
            "and pacing your first race with a plan.")
    data = ld({
        "@context": "https://schema.org", "@type": "Blog", "@id": SITE + "/blog/#blog",
        "name": "ROXZONE blog", "url": SITE + "/blog/", "description": desc, "publisher": ORG,
        "blogPost": [{"@type": "BlogPosting", "headline": p["title"], "url": p["url"],
                      "datePublished": p["date"]} for p in posts]})
    used = [c for c in CATEGORIES if any(p["category"] == c for p in posts)]
    chips = "".join('\n        <button type="button" class="blog-tab" data-cat="%s" aria-pressed="false">%s</button>' % (slugify(c), esc(c)) for c in used)
    cards = "".join(row(p, r) for p in posts)
    # Filters only once there is something to filter: six posts and at least
    # two categories. Three posts behind three tabs reads as an empty blog.
    tabs = ""
    if len(posts) >= 6 and len(used) >= 2:
        tabs = ('    <div class="blog-tabs" role="group" aria-label="Filter posts">\n'
                '      <button type="button" class="blog-tab" data-cat="" aria-pressed="true">All</button>%s\n'
                '    </div>\n') % chips
    return (head(r, title, desc, SITE + "/blog/", "website") + data + pixel(r) + "</head>\n\n" + topbar(r) + """
  <main class="page-shell blog-index">
    <header class="blog-mast">
      <picture class="blog-mast__photo">
        <source type="image/webp" srcset="../assets/gym-720.webp 720w, ../assets/gym-960.webp 960w, ../assets/gym-1440.webp 1440w" sizes="(max-width: 700px) 100vw, 760px">
        <img src="../assets/gym-960.jpg" srcset="../assets/gym-720.jpg 720w, ../assets/gym-960.jpg 960w, ../assets/gym-1440.jpg 1440w" sizes="(max-width: 700px) 100vw, 760px"
             width="1440" height="720" fetchpriority="high" decoding="async"
             alt="A Garmin watch running ROXZONE on an athlete's wrist at a HYROX event: Run 2, 1000 m, Sled Push next">
      </picture>
      <div class="blog-mast__text">
        <h1 class="blog-mast__title">Blog</h1>
        <p class="blog-mast__lede">Setting up your Garmin, racing to a plan and pacing your first HYROX race.</p>
      </div>
    </header>
    <div class="blog-body">
      <h2 class="blog-body__label">Latest articles</h2>
{tabs}      <div class="blog-list">
{cards}      </div>
{cta}    </div>
  </main>
  <script>
    // Category filter: no reload, nothing stored.
    (function () {{
      var chips = document.querySelectorAll(".blog-tab");
      var cards = document.querySelectorAll(".blog-list .blog-row");
      chips.forEach(function (chip) {{
        chip.addEventListener("click", function () {{
          var cat = chip.getAttribute("data-cat");
          chips.forEach(function (c) {{ c.setAttribute("aria-pressed", c === chip ? "true" : "false"); }});
          cards.forEach(function (card) {{ card.hidden = !!cat && card.getAttribute("data-cat") !== cat; }});
        }});
      }});
    }})();
  </script>
""".format(tabs=tabs, cards=cards, cta=closing(None, r)) + footer(r))


def feed(posts):
    newest = max(p["updated"] for p in posts)
    entries = "".join("""  <entry>
    <title>{t}</title>
    <link href="{u}"/>
    <id>{u}</id>
    <published>{d}T08:00:00Z</published>
    <updated>{m}T08:00:00Z</updated>
    <summary>{s}</summary>
  </entry>
""".format(t=esc(p["title"]), u=p["url"], d=p["date"], m=p["updated"], s=esc(p["description"])) for p in posts)
    return """<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>ROXZONE blog</title>
  <subtitle>HYROX on your Garmin</subtitle>
  <link href="{site}/blog/feed.xml" rel="self"/>
  <link href="{site}/blog/"/>
  <id>{site}/blog/</id>
  <updated>{n}T08:00:00Z</updated>
  <author><name>ROXZONE</name></author>
{e}</feed>
""".format(site=SITE, n=newest, e=entries)


def sitemap(posts):
    path = os.path.join(ROOT, "sitemap.xml")
    s = open(path, encoding="utf-8").read()
    rows = ["  <!-- blog:start (tools/blog_build.py writes this block) -->",
            "  <url>\n    <loc>%s/blog/</loc>\n    <lastmod>%s</lastmod>\n  </url>" % (SITE, max(p["updated"] for p in posts))]
    for p in posts:
        rows.append("  <url>\n    <loc>%s</loc>\n    <lastmod>%s</lastmod>\n  </url>" % (p["url"], p["updated"]))
    rows.append("  <!-- blog:end -->")
    block = "\n".join(rows)
    if "<!-- blog:start" in s:
        s = re.sub(r"  <!-- blog:start.*?<!-- blog:end -->", lambda m: block, s, flags=re.S)
    else:
        s = s.replace("</urlset>", block + "\n</urlset>")
    open(path, "w", encoding="utf-8").write(s)


def home_strip(posts):
    path = os.path.join(ROOT, "index.html")
    s = open(path, encoding="utf-8").read()
    cards = "".join(card(p, "./") for p in posts[:3])
    block = """    <!-- blog-strip:start (tools/blog_build.py writes this block) -->
    <section class="home-blog" aria-labelledby="home-blog-title">
      <div class="home-blog__head">
        <h2 id="home-blog-title" class="home-blog__title">From the blog</h2>
        <a class="home-blog__all" href="./blog/">All articles<span aria-hidden="true"> &rarr;</span></a>
      </div>
      <div class="blog-grid">
%s      </div>
    </section>
    <!-- blog-strip:end -->""" % cards
    if "<!-- blog-strip:start" not in s:
        sys.exit("index.html: blog strip markers missing")
    s = re.sub(r"    <!-- blog-strip:start.*?<!-- blog-strip:end -->", lambda m: block, s, flags=re.S)
    open(path, "w", encoding="utf-8").write(s)


def write(rel, text):
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write(text)


def main():
    posts = read_posts()
    slugs = {(p["lang"], p["slug"]) for p in posts}
    english = [p for p in posts if p["lang"] == "en"]
    for p in posts:
        for s in p["related"]:
            if (p["lang"], s) not in slugs:
                print("warning: %s: related post %s does not exist yet, left out" % (p["slug"], s))
        write(p["path"] + "index.html", post_page(p, posts))
    write("blog/index.html", index_page(english))
    write("blog/feed.xml", feed(english))
    sitemap(posts)
    home_strip(english)
    print("built %d posts: %s" % (len(posts), ", ".join(p["path"] for p in posts)))


if __name__ == "__main__":
    main()
