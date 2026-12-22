"""Builds the static site in docs/ from the templates in src/.

One page per language: English at the root, Japanese in /ja/, French in /fr/.
Every element with data-i18n="key" gets its text from src/i18n.json, so each
language is real HTML that search engines can index (no client-side swap).

Usage: python3 src/build.py
"""
import hashlib
import html
import json
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
OUT = ROOT / "docs"
SITE = "https://www.sabri-mohamadi.fr"
LANGS = {"en": "", "ja": "ja/", "fr": "fr/"}
LABELS = {"en": "EN", "ja": "日本語", "fr": "FR"}
PAGES = {"index.html": "", "contact.html": "contact.html", "project-management.html": "project-management.html", "game-design.html": "game-design.html"}
# which title/description pair of i18n.json "meta" each page uses
META = {"index.html": "", "contact.html": "c", "project-management.html": "p", "game-design.html": "g"}

data = json.loads((SRC / "i18n.json").read_text(encoding="utf-8"))


def page_url(lang, page):
    return f"{SITE}/{LANGS[lang]}{PAGES[page]}"


def relink(s, prefix):
    """Point local src/href attributes at the site root from a language subfolder."""
    if not prefix:
        return s

    def fix(m):
        attr, url = m.group(1), m.group(2)
        if re.match(r"(https?:|mailto:|#|/|data:)", url):
            return m.group(0)
        if url.startswith(tuple(PAGES)):
            return m.group(0)
        return f'{attr}="{prefix}{url}"'

    def fix_srcset(m):
        parts = [p.strip() for p in m.group(1).split(",")]
        return 'srcset="' + ", ".join(p if re.match(r"(https?:|/|data:)", p) else prefix + p for p in parts) + '"'

    s = re.sub(r'\bsrcset="([^"]*)"', fix_srcset, s)
    return re.sub(r'\b(src|href)="([^"]*)"', fix, s)


SAME_AS = [
    "https://www.linkedin.com/in/sabri-mohamadi-4910741a1/",
    "https://hikalight.itch.io/",
    "https://www.youtube.com/@IamHika",
]

OG = {"index.html": "home", "contact.html": "home", "project-management.html": "pm", "game-design.html": "gd"}


def jsonld(page, lang):
    """Structured data for search engines. Only public facts already on the page."""
    meta, kind, url = data["meta"][lang], META[page], page_url(lang, page)
    person = {
        "@type": "Person",
        "@id": SITE + "/#sabri",
        "name": "Sabri Mohamadi",
        "alternateName": ["サブリ・モハマディ", "Hikali"],
        "jobTitle": ["Producer", "Project Manager", "Game Designer"],
        "url": SITE + "/",
        "email": "mailto:sabri.mohamadi@outlook.fr",
        "address": {"@type": "PostalAddress", "addressLocality": "Tokyo", "addressCountry": "JP"},
        "knowsLanguage": ["fr", "en", "ja"],
        "knowsAbout": ["Video game production", "Project management", "Game design", "Game accessibility",
                       "Playtesting", "Jira", "Confluence", "Unity", "Unreal Engine", "Little Nightmares"],
        "alumniOf": [
            {"@type": "CollegeOrUniversity", "name": "Ynov Campus Lyon"},
            {"@type": "CollegeOrUniversity", "name": "Université Clermont Auvergne"},
        ],
        "sameAs": SAME_AS,
    }
    node = {
        "@context": "https://schema.org",
        "@type": {"index.html": "ProfilePage", "contact.html": "ContactPage"}.get(page, "ProfilePage"),
        "url": url,
        "name": meta[kind + "title"],
        "description": meta[kind + "desc"],
        "inLanguage": lang,
        "mainEntity": person,
    }
    return '<script type="application/ld+json">' + json.dumps(node, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + "</script>"


def render(page, lang):
    s = (SRC / page).read_text(encoding="utf-8")
    t, meta = data[lang], data["meta"][lang]

    s = re.sub(
        r'(<(\w+)[^>]*\sdata-i18n="([^"]+)"[^>]*>)(.*?)(</\2>)',
        lambda m: m.group(1) + t[m.group(3)] + m.group(5),
        s,
        flags=re.S,
    )
    s = re.sub(r"\{\{t:([\w.]+)\}\}", lambda m: html.escape(t[m.group(1)], quote=True), s)

    kind = META[page]
    hreflang = "\n".join(
        f'<link rel="alternate" hreflang="{l}" href="{page_url(l, page)}">' for l in LANGS
    ) + f'\n<link rel="alternate" hreflang="x-default" href="{page_url("en", page)}">'
    langlinks = "".join(
        f'<a href="/{LANGS[l]}{PAGES[page]}" hreflang="{l}" lang="{l}"'
        + (' aria-current="true"' if l == lang else "")
        + f">{LABELS[l]}</a>"
        for l in LANGS
    )
    s = (
        s.replace("{{TITLE}}", html.escape(meta[kind + "title"], quote=True))
        .replace("{{DESC}}", html.escape(meta[kind + "desc"], quote=True))
        .replace("{{URL}}", page_url(lang, page))
        .replace("{{LOCALE}}", meta["locale"])
        .replace("{{HREFLANG}}", hreflang)
        .replace("{{LANGLINKS}}", langlinks)
        .replace("{{OG}}", f"{SITE}/assets/og/{OG[page]}-{lang}.jpg")
        .replace("{{JSONLD}}", jsonld(page, lang))
    )
    # version in the URL, so a new style sheet is never served from an old cache
    css = hashlib.md5((OUT / "style.css").read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:8]
    s = s.replace('style.css"', f'style.css?v={css}"')
    js = hashlib.md5((OUT / "site.js").read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:8]
    s = s.replace('site.js"', f'site.js?v={js}"')
    s = s.replace('<html lang="en">', f'<html lang="{lang}">', 1)
    s = relink(s, "../" if LANGS[lang] else "")
    assert "{{" not in s, f"unfilled placeholder in {lang}/{page}"
    return s


for lang, sub in LANGS.items():
    for page in PAGES:
        dest = OUT / sub / page
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(render(page, lang), encoding="utf-8")
        print("wrote", dest.relative_to(ROOT))

urls = []
for page in PAGES:
    alts = "".join(
        f'\n    <xhtml:link rel="alternate" hreflang="{l}" href="{page_url(l, page)}"/>' for l in LANGS
    )
    for lang in LANGS:
        urls.append(f"  <url>\n    <loc>{page_url(lang, page)}</loc>\n    <lastmod>{date.today()}</lastmod>{alts}\n  </url>")
(OUT / "sitemap.xml").write_text(
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
    + "\n".join(urls)
    + "\n</urlset>\n",
    encoding="utf-8",
)
print("wrote docs/sitemap.xml")
