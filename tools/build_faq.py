#!/usr/bin/env python3
"""Turns the GoStream FAQ Google Doc into Markdown files and a small website.

  faq/    one clean Markdown file per question. Stored in Git, so every edit of
          the doc shows up as a change in exactly the questions it touched.
  site/   the published website: a page and a Markdown copy of every question,
          llms.txt, llms-full.txt and sitemap.xml. Rebuilt every time.

Run:  python tools/build_faq.py            downloads the doc
      python tools/build_faq.py --from f   reads a saved Markdown export instead
"""
import argparse
import base64
import datetime
import difflib
import hashlib
import html
import io
import json
import pathlib
import re
import shutil
import sys
import unicodedata
import urllib.request
from html.parser import HTMLParser

from markdown_it import MarkdownIt
from PIL import Image, ImageChops

DOC_ID = "1pD_XA1s-hmBTWJNvuJbtYXO3kA4RqFOdjyqE76dGR5Q"
DOC_URL = f"https://docs.google.com/document/d/{DOC_ID}"
SITE_URL = "https://ignatsolovey.github.io/gostreamfaq"
AUTHOR = "Ignat Solovey"
TITLE = f"Osee GoStream Video Switchers FAQ by {AUTHOR}"

# Topics in llms.txt. A question that is in none of them goes to "Other questions".
TOPICS = {
    "Models, inputs and outputs": "1 9 43 49 60 65 65a 66 80 82 83 84 85 87",
    "Connecting cameras, computers and monitors": "2 3 4 8 28 30 34 35 36 37 50 56 64 70 78 81",
    "Picture, Multiview and video formats": "16 25 31 32 33 38 58 71 74 75 77",
    "Still images, logos and overlays": "17 21 44 44a 55",
    "Recording, playback and storage": "18 19 20 42 45 47 48 53 67 67a 72 86 88",
    "Streaming and network": "22 22a 23 24 46 54 61",
    "NDI and SRT": "15 29 39 84a 90",
    "Audio": "2a 10 59 62 62a 63 73",
    "Firmware, software, macros and control": "11 12 13 14 25a 26 27 40 41 51 52 69 76 89",
    "Power, repair and accessories": "5 6 6a 7 57 68 79",
}

ROOT = pathlib.Path(__file__).resolve().parent.parent
FAQ = ROOT / "faq"
SITE = ROOT / "site"

HEAD = re.compile(r"^#+\s+\*\*Q(\d+)([a-z]?)\.\s*(.*?)\*\*\s*(?:\{#.*\})?\s*$")
LINK_START = re.compile(r"\]\(")


class Problem(Exception):
    """Something is wrong with the doc. Nothing is saved when this happens."""


# ---------- reading the doc ----------

def download(fmt, expected):
    url = f"{DOC_URL}/export?format={fmt}"
    with urllib.request.urlopen(url, timeout=90) as r:
        kind = r.headers.get("Content-Type", "")
        data = r.read().decode("utf-8")
    if expected not in kind:
        raise Problem(f"Google sent {kind!r} instead of {expected}. Is the doc still shared by link?")
    return data


def split(text):
    """Returns the title page, the questions and the version history."""
    intro, history, questions, current = [], [], {}, None
    for line in text.split("\n"):
        m = HEAD.match(line)
        if m:
            current = f"Q{int(m[1]):02d}{m[2]}"
            if current in questions:
                raise Problem(f"{current} is in the doc twice.")
            questions[current] = {"title": plain(m[3]), "lines": []}
        elif re.match(r"^#+\s+\*\*Table of contents\*\*", line):
            break
        elif line.startswith("**Version history:"):
            current = "history"
            history.append(line)
        elif current == "history":
            history.append(line)
        elif current:
            questions[current]["lines"].append(line)
        else:
            intro.append(line)
    return "\n".join(intro), questions, "\n".join(history)


# ---------- pictures ----------

class Pictures(HTMLParser):
    """Finds the pictures in the web page export and the text next to each one."""

    def __init__(self):
        super().__init__()
        self.where, self.text, self.waiting, self.before, self.found = "intro", "", [], "", []

    def handle_starttag(self, tag, attrs):
        if re.fullmatch(r"p|li|h[1-6]", tag):
            self.close_block("")
        elif tag == "img":
            a = dict(attrs)
            m = re.match(r"data:image/(png|jpeg|gif|webp);base64,(.+)", a.get("src") or "", re.S)
            if m:
                self.waiting.append((m[1], base64.b64decode(m[2]), re.sub(r"\s+", " ", a.get("alt") or "").strip()))

    def handle_endtag(self, tag):
        if re.fullmatch(r"p|li|h[1-6]", tag):
            self.close_block(tag)

    def handle_data(self, data):
        self.text += data

    def close_block(self, tag):
        text = self.text.strip()
        m = re.match(r"Q(\d+)([a-z]?)\.\s", text.replace("\u00a0", " ")) if tag.startswith("h") else None
        if m:
            self.where, self.before, text = f"Q{int(m[1]):02d}{m[2]}", "", ""
        elif text.startswith("Version history:"):
            self.where = "history"
        for kind, data, alt in self.waiting:
            self.found.append((self.where, kind, data, alt, squeeze(text or self.before)))
        self.before, self.text, self.waiting = text or self.before, "", []


def squeeze(s):
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFC", s))


def keep_known(where, name, data):
    """Google sends some pictures in slightly different files. One that looks the same keeps its saved file."""
    new = Image.open(io.BytesIO(data)).convert("RGBA")
    for old in sorted((FAQ / "img").glob(f"{where}-*")):
        saved = Image.open(old).convert("RGBA")
        if saved.size == new.size and max(hi for _, hi in ImageChops.difference(saved, new).getextrema()) <= 8:
            return old.name, old.read_bytes()
    return name, data


def add_pictures(bodies, page_html):
    """Puts every picture after the paragraph it belongs to. Returns the picture files."""
    finder, files = Pictures(), {}
    finder.feed(page_html)
    # Google sends pictures that stand side by side in random order, so they get a fixed one
    groups, order = {}, []
    for where, kind, data, alt, near in finder.found:
        name = f"{where}-{hashlib.sha256(data).hexdigest()[:8]}.{kind.replace('jpeg', 'jpg')}"
        name, data = keep_known(where, name, data)
        if (where, near) not in groups:
            order.append((where, near))
        groups.setdefault((where, near), []).append((name, data, alt))
    ordered = [(w, n, *pic) for w, n in order for pic in sorted(groups[w, n], reverse=True)]
    for where, near, name, data, alt in ordered:
        if where not in bodies:
            continue
        files[name] = data
        label = re.sub(r"[\[\]\\]", "", alt) or f"Picture for {where[0]}{where[1:].lstrip('0')}"
        lines = bodies[where].rstrip("\n").split("\n")
        at = next((n + 1 for n, l in enumerate(lines) if near and squeeze(re.sub(r"\]\([^)\s]*\)", "", l))
                   and near.endswith(squeeze(re.sub(r"\]\([^)\s]*\)", "", l)))
                   and len(squeeze(l)) > 8), 0 if not near else len(lines))
        block = [f"![{label}](img/{name})"] + (["", f"*In the picture: {label}*"] if alt else [])
        bodies[where] = re.sub(r"\n{3,}", "\n\n", "\n".join(lines[:at] + [""] + block + [""] + lines[at:])).strip() + "\n"
    return files


# ---------- cleaning ----------

def plain(s):
    """Text without Markdown escapes."""
    return re.sub(r"\\([^\w\s]|_)", r"\1", s).strip()


def link_end(s, i):
    depth = 1
    while i < len(s) and depth:
        if s[i] == "\\":
            i += 2
            continue
        depth += (s[i] == "(") - (s[i] == ")")
        i += 1
    return i


def fix_links(s):
    """Links between questions point to the pages of this site."""
    out, i = [], 0
    while True:
        m = LINK_START.search(s, i)
        if not m:
            return "".join(out) + s[i:]
        end = link_end(s, m.end())
        url = plain(s[m.end():end - 1])
        q = re.match(r"#q0*(\d+)([a-z]?)\.", url)
        if q:
            url = f"{SITE_URL}/Q{int(q[1]):02d}{q[2]}.html"
        elif url.startswith("#"):
            url = f"{SITE_URL}/"
        out.append(f"{s[i:m.start()]}]({url})")
        i = end


def unescape(line):
    """Removes the backslashes Google adds, but only where the text looks the same without them."""
    start = re.match(r"[\s>*]*(?:\d+)?(?:\\.)?", line).end()      # could turn into a list or a heading
    head, rest = line[:start], line[start:]
    rest = re.sub(r"&\\#|\\&(?=#?\w+;)", lambda m: m[0].replace("\\", "\0"), rest)   # &amp; and the like
    rest = re.sub(r"\\([.\-+=>)(&#]|!(?!\[)|:(?=//))", r"\1", rest)
    for c in "~$":                                                # a pair of these means something on GitHub
        if line.count(c) == 1:
            rest = rest.replace("\\" + c, c)
    if not line.lstrip().startswith("|"):                          # not in a table
        rest = rest.replace("\\|", "|")
    rest = re.sub(r"(?<=\w)\\_(?=\w)", "_", rest)
    return head + rest.replace("\0", "\\")


def clean(s):
    s = unicodedata.normalize("NFC", s).replace("\u00a0", " ").replace("\u200b", "")
    s = re.sub(r"^#+[ \t]*(\{#[^\n]*\})?[ \t]*$", "", s, flags=re.M)   # empty headings
    s = re.sub(r"[ \t]*\{#[^\n{}]*\}[ \t]*$", "", s, flags=re.M)       # heading anchors
    out, code = [], []

    def flush():
        if code:
            pad = min(len(c) - len(c.lstrip()) for c in code)
            out.extend(["", "```xml", *(c[pad:] for c in code), "```", ""])
            code.clear()

    for line in s.split("\n"):
        if re.match(r"\s*\\<(\?xml|/?[A-Z])", line):   # XML of a macro
            code.append(plain(line.rstrip() + "|")[:-1] if line.strip() else "")
            code[-1] = " " * (len(line) - len(line.lstrip())) + code[-1].lstrip()
            continue
        flush()
        line = fix_links(line)
        line = unescape(line)
        body = line.rstrip()
        out.append(body + ("  " if len(line) - len(body) >= 2 and body else ""))
    flush()
    s = "\n".join(out)
    s = re.sub(r"  \n(?=\n|\Z)", "\n", s)
    return re.sub(r"\n{3,}", "\n\n", s).strip() + "\n"


# ---------- facts from the title page ----------

def facts(intro):
    flat = plain(re.sub(r"\s+", " ", intro.replace("**", "")))
    version = re.search(r"Version (\d{4}\.\d{2}\.\d{2})", flat)
    part = re.search(r"Firmware versions covered:\s*(.+?)\.\s+(?=[A-Z])", flat)
    firmware = re.findall(r"(\d+(?:\.\d+)+) for ([^,]+)", part[1]) if part else []
    if not version or not firmware:
        raise Problem("The FAQ version or the firmware list is missing from the title page.")
    return version[1], {model.strip(): number for number, model in firmware}


# ---------- change tracking ----------

def digest(title, body):
    return hashlib.sha256(f"{title}\n{body}".encode()).hexdigest()[:16]


def word_changes(old, new, limit=6):
    pic = lambda t: re.sub(r"!\[[^\]]*\]\(img/[^)]*-(\w+)\.\w+\)", r"(picture:\1)", t)
    a, b, rows = pic(old).split(), pic(new).split(), []
    for tag, i, j, x, y in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        was, now = " ".join(a[i:j]), " ".join(b[x:y])
        ctx = " ".join(a[max(0, i - 4):i])
        cut = lambda t: t if len(t) <= 240 else t[:240].rsplit(" ", 1)[0] + " …"
        ctx = f"After “{ctx}”: " if ctx else ""
        text = lambda t: re.sub(r"\]\([^)\s]*\)", "]", t)
        if was and now and text(was) == text(now):
            to = re.findall(r"\]\(([^)\s]*)\)", now)
            rows.append(f"{ctx}link on “{cut(text(now))}” now goes to {', '.join(to)}" if to else f"{ctx}link removed from “{cut(text(now))}”")
        elif was and now:
            rows.append(f"{ctx}was “{cut(was)}”, now “{cut(now)}”")
        elif now:
            rows.append(f"{ctx}added “{cut(now)}”")
        else:
            rows.append(f"{ctx}removed “{cut(was)}”")
    rows = [re.sub(r"\(picture:\w+\)", "(picture)", r) for r in rows]
    if len(rows) > limit:
        rows = rows[:limit] + [f"and {len(rows) - limit} more changes"]
    return [re.sub(r"[\[\]*`<>]|\((?:https?:)[^)\s]*\)", "", r) for r in rows]


def read_saved():
    saved = {}
    for f in FAQ.glob("Q*.md"):
        head, _, body = f.read_text("utf-8").partition("\n\n")
        saved[f.stem] = (head.split(". ", 1)[1], body)
    return saved


# ---------- website ----------

CSS = """
:root{--bg:#fbfbf9;--fg:#1c2024;--mut:#5d666f;--line:#d9dcd8;--acc:#0b63b5;--code:#f0f1ed}
@media(prefers-color-scheme:dark){:root{--bg:#15181b;--fg:#e6e8ea;--mut:#9aa4ad;--line:#333a40;--acc:#7db8f0;--code:#20262b}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:17px/1.6 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main,header,footer{max-width:46rem;margin:0 auto;padding:0 1.1rem}
header{padding-top:1.1rem;font-size:.92rem}
h1{font-size:1.55rem;line-height:1.3;margin:1.2rem 0 .6rem;text-wrap:balance}
h2{font-size:1.2rem;margin:2rem 0 .5rem}
a{color:var(--acc)}
.meta{color:var(--mut);font-size:.9rem;border-block:1px solid var(--line);padding:.6rem 0;margin:0 0 1.2rem}
pre{background:var(--code);padding:.8rem;overflow-x:auto;font-size:.85rem;line-height:1.45}
code{font-family:ui-monospace,Consolas,monospace}
main{overflow-wrap:break-word}
img{max-width:100%;height:auto}
ul.q{list-style:none;padding:0}
ul.q li{border-bottom:1px solid var(--line);padding:.5rem 0}
input{font:inherit;width:100%;padding:.55rem .7rem;border:1px solid var(--line);background:var(--bg);color:var(--fg)}
nav.pn{display:flex;justify-content:space-between;gap:1rem;margin:2.5rem 0 1rem}
footer{color:var(--mut);font-size:.88rem;border-top:1px solid var(--line);padding-block:1rem 2rem;margin-top:2rem}
"""

MD = MarkdownIt("commonmark", {"html": False, "linkify": False}).enable("table")


def to_html(text):
    """Links between the pages are short, so they also work in a copy on a computer."""
    return MD.render(text).replace(f'href="{SITE_URL}/"', 'href="index.html"').replace(f'href="{SITE_URL}/', 'href="')


def page(title, body, path, md=None, desc="", data=None):
    e = html.escape
    alt = f'<link rel="alternate" type="text/markdown" href="{SITE_URL}/{md}">' if md else ""
    ld = ('<script type="application/ld+json">'
          + json.dumps(data, ensure_ascii=False).replace("<", "\\u003c") + "</script>") if data else ""
    raw = f' · <a href="{md}">This page as Markdown</a>' if md else ""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta property="og:site_name" content="{e(TITLE)}"><meta name="description" content="{e(desc)}">
<link rel="canonical" href="{SITE_URL}/{path}">{alt}<link rel="describedby" href="{SITE_URL}/llms.txt">
<style>{CSS}</style>{ld}</head><body>
<header><a href="index.html">{e(TITLE)}</a></header>
<main>{body}</main>
<footer>By {AUTHOR}. Source: <a href="{DOC_URL}">Google Doc</a> · <a href="changes.html">Changes</a> · <a href="llms-full.txt">Whole FAQ in one file</a>{raw}</footer>
</body></html>
"""


def summary(body, n=180):
    text = re.sub(r"```.*?```", " ", body, flags=re.S)
    text = re.sub(r"!\[[^\]]*\]\([^)\s]*\)", " ", text)
    text = re.sub(r"\]\([^)\s]*\)", "", text)
    text = re.sub(r"\s+", " ", re.sub(r"[\[\]*`\\]", "", text)).strip()
    return text if len(text) <= n else text[:n].rsplit(" ", 1)[0] + "…"


def link_note(title, body):
    """Models and firmware versions that a question and its answer mention."""
    text = re.sub(r"\]\([^)\s]*\)", "]", f"{title}\n{body}").replace("*", "")
    models = [m for m, r in (("Deck", r"(?<!\bStream )\bDeck\b(?! 4K)|\bGSD\b"), ("Duet", r"\bDuet\b(?! 8)"),
                             ("Duet 8 ISO", r"\bDuet 8\b"), ("Omni 12 ISO", r"\bOmni\b"),
                             ("Deck 4K", r"\bDeck 4K\b"), ("M2", r"\bGoStream M2\b")) if re.search(r, text)]
    number = r"(\d+\.\d+\.\d+)"
    found = set(re.findall(rf"(?i)(?:firmware|f/w)(?: version)?s? {number}", text)
                + re.findall(rf"{number}(?: (?:and|or) (?:later|newer))? for (?:the )?(?:GoStream )?(?:Deck|Duet|Omni)", text))
    versions = sorted(found, key=lambda v: [int(n) for n in v.split(".")])
    return "; ".join(filter(None, ["mentions " + ", ".join(models) if models else "",
                                   "firmware " + ", ".join(versions) if versions else ""]))


def build_site(questions, intro, history, state, version, firmware):
    shutil.rmtree(SITE, ignore_errors=True)
    SITE.mkdir()
    if (FAQ / "img").exists():
        shutil.copytree(FAQ / "img", SITE / "img")
    def write(name, text):
        if name.endswith((".md", ".txt")):
            text = text.replace("\\$", "$")     # needed only on GitHub
            text = text.replace("](img/", f"]({SITE_URL}/img/")
        (SITE / name).write_text(text, "utf-8")

    fw = ", ".join(f"{m} {n}" for m, n in firmware.items())
    since = state["tracked_since"]
    keys = list(questions)
    when = {k: state["questions"][k]["changed"] or f"{since} or earlier" for k in keys}
    label = {k: f"{k[0]}{k[1:].lstrip('0')}" for k in keys}

    # one page and one Markdown copy per question
    for n, k in enumerate(keys):
        t, body = questions[k]
        front = "\n".join([
            "---", f"faq: {TITLE}", f"id: {label[k]}", f"question: {json.dumps(t, ensure_ascii=False)}",
            f'last_changed: "{when[k]}"', f'faq_version: "{version}"',
            "latest_firmware_covered_by_faq:",
            *(f'  {json.dumps(m)}: "{v}"' for m, v in firmware.items()),
            f"author: {AUTHOR}", f"page: {SITE_URL}/{k}.html", f"source: {DOC_URL}", "---"])
        write(f"{k}.md", f"{front}\n\n# {label[k]}. {t}\n\n{body}")
        nav = '<nav class="pn"><span>' + (f'<a href="{keys[n-1]}.html">← {label[keys[n-1]]}</a>' if n else "") \
            + "</span><span>" + (f'<a href="{keys[n+1]}.html">{label[keys[n+1]]} →</a>' if n + 1 < len(keys) else "") + "</span></nav>"
        inner = (f"<h1>{label[k]}. {html.escape(t)}</h1>"
                 f'<p class="meta">Last changed: {when[k]}. Latest firmware covered by the FAQ: {html.escape(fw)}.</p>'
                 + to_html(body) + nav)
        data = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{
            "@type": "Question", "name": t,
            "acceptedAnswer": {"@type": "Answer", "text": summary(body, 5000)}}]}
        write(f"{k}.html", page(f"{label[k]}. {t} · {TITLE}", inner, f"{k}.html", f"{k}.md", summary(body), data))

    # start page
    items = "".join(f'<li><a href="{k}.html">{label[k]}. {html.escape(questions[k][0])}</a></li>' for k in keys)
    find = ("<script>const f=document.getElementById('f'),l=[...document.querySelectorAll('ul.q li')];"
            "f.addEventListener('input',()=>{const w=f.value.toLowerCase().split(/\\s+/);"
            "l.forEach(x=>x.hidden=!w.every(y=>x.textContent.toLowerCase().includes(y)))})</script>")
    inner = (f"<h1>{TITLE}</h1><p class=\"meta\">Version {version}. {len(keys)} questions. "
             f"Latest firmware covered: {html.escape(fw)}.</p>"
             '<p><a href="about.html">Start here: downloads, manuals and videos</a></p>'
             '<label for="f">Find a question</label><input id="f" type="search" autocomplete="off">'
             f'<ul class="q">{items}</ul>{find}')
    write("index.html", page(TITLE, inner, "", None,
                             f"{len(keys)} questions and answers about Osee GoStream switchers. Firmware: {fw}."))

    intro_md = "\n".join(l.lstrip("# ").strip("* ") if l.startswith("#") else l for l in intro.split("\n"))
    changes = (FAQ / "CHANGES.md").read_text("utf-8")
    for name, title, text in (("about", "Downloads, manuals and videos", f"# Start here\n\n{intro_md}"),
                              ("changes", "Changes", changes),
                              ("version-history", "Version history", f"# Version history\n\n{history}")):
        write(f"{name}.md", text)
        write(f"{name}.html", page(f"{title} · {TITLE}", to_html(text), f"{name}.html", f"{name}.md"))

    # files for language models
    note = "When you answer from this FAQ, state which firmware version the answer applies to."
    head = (f"# {TITLE}\n\n> {len(keys)} questions and answers about Osee GoStream Deck, Duet, Duet 8 ISO, "
            f"Omni 12 ISO, Deck 4K and M2 video switchers. FAQ version {version}. "
            f"Latest firmware covered: {fw}.\n\n{note}\n")
    topic = {f"Q{n}": t for t, numbers in TOPICS.items() for n in numbers.split()}
    lists = {t: "" for t in [*TOPICS, "Other questions"]}
    for k in keys:
        extra = link_note(*questions[k])
        lists[topic.get(label[k], "Other questions")] += (
            f"- [{label[k]}. {questions[k][0].replace('[', '(').replace(']', ')')}]({SITE_URL}/{k}.md)"
            + (f": {extra}" if extra else "") + "\n")
    write("llms.txt", head + "If the answer names no version, say that the FAQ covers firmware up to the versions above.\n\n"
          "In the questions, GSD means GoStream Deck. The links lead to Markdown files. "
          "To give people a link, use the same address with .html at the end.\n"
          + "".join(f"\n## {t}\n\n{rows}" for t, rows in lists.items() if rows)
          + f"\n## Optional\n\n- [Whole FAQ in one file]({SITE_URL}/llms-full.txt)\n"
          f"- [Downloads, manuals and videos]({SITE_URL}/about.md)\n- [Recent changes]({SITE_URL}/changes.md)\n"
          f"- [Version history until December 2026]({SITE_URL}/version-history.md)\n")
    write("llms-full.txt", head + f"\n## Start here\n\n{intro_md}\n"
          + "".join(f"\n## {label[k]}. {questions[k][0]}\n\nLast changed: {when[k]}\n\n{questions[k][1]}" for k in keys))
    pages = ["", "about.html", "changes.html"] + [f"{k}.html" for k in keys]
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "".join(f"<url><loc>{SITE_URL}/{p}</loc>"
                    + (f"<lastmod>{when[p[:-5]]}</lastmod>" if len(when.get(p[:-5], "x")) == 10 else "")
                    + "</url>\n" for p in pages) + "</urlset>\n")
    write(".nojekyll", "")


# ---------- main ----------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="src", help="saved export to read instead of downloading (name.md, with name.html next to it)")
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    ap.add_argument("--allow-removal", action="store_true", help="accept that many questions are gone")
    a = ap.parse_args()

    if a.src:
        text = pathlib.Path(a.src).read_text("utf-8")
        page_html = pathlib.Path(a.src).with_suffix(".html").read_text("utf-8")
    else:
        text, page_html = download("md", "markdown"), download("html", "text/html")
    intro, found, history = split(text)
    version, firmware = facts(intro)
    intro, history = clean(intro), clean(history) if history else ""
    bodies = {}
    for k, q in found.items():
        body = re.sub(r"\AA0*\d+[a-z]?\.\s*", "", clean("\n".join(q["lines"])))
        if len(body.strip()) < 3:
            raise Problem(f"{k} has no answer.")
        bodies[k] = body
    if not found:
        raise Problem("No questions found in the doc.")
    files = add_pictures(bodies, page_html)
    questions = {k: (found[k]["title"], body) for k, body in bodies.items()}

    FAQ.mkdir(exist_ok=True)
    state_file = FAQ / "state.json"
    saved = read_saved()
    first = not state_file.exists()
    state = {"tracked_since": a.date, "questions": {}} if first else json.loads(state_file.read_text("utf-8"))
    gone = [k for k in saved if k not in questions]
    if len(gone) > 3 and not a.allow_removal:
        raise Problem(f"{len(gone)} questions disappeared from the doc: {', '.join(gone)}. Nothing was changed.")

    log = []
    for k, (t, body) in questions.items():
        h, was = digest(t, body), state["questions"].get(k)
        if was and was["hash"] == h:
            continue
        state["questions"][k] = {"hash": h, "changed": None if first else a.date}
        if first:
            continue
        name = f"Q{k[1:].lstrip('0')}"
        if k in saved:
            rows = word_changes(saved[k][1], body)
            if saved[k][0] != t:
                rows.insert(0, f"question was “{saved[k][0]}”, now “{t}”")
        else:
            rows = ["new question"]
        log.append(f"- **[{name}]({SITE_URL}/{k}.html)** {t}\n" + "".join(f"  - {r}\n" for r in rows))
    for k in gone:
        state["questions"].pop(k, None)
        (FAQ / f"{k}.md").unlink()
        log.append(f"- **Q{k[1:].lstrip('0')}** removed: {saved[k][0]}\n")

    # the title page and the version history
    parts = {"intro.md": ("Title page", "about", intro), "version-history.md": ("Version history", "version-history", history)}
    for file, (name, where, text) in parts.items():
        old = (FAQ / file).read_text("utf-8") if (FAQ / file).exists() else text
        if old != text:
            rows = word_changes(old, text) or ["only the layout changed"]
            log.append(f"- **[{name}]({SITE_URL}/{where}.html)**\n" + "".join(f"  - {r}\n" for r in rows))

    # everything is fine: save
    for k, (t, body) in questions.items():
        (FAQ / f"{k}.md").write_text(f"# Q{k[1:].lstrip('0')}. {t}\n\n{body}", "utf-8")
    shutil.rmtree(FAQ / "img", ignore_errors=True)
    (FAQ / "img").mkdir()
    for name, data in files.items():
        (FAQ / "img" / name).write_bytes(data)
    for file, (_, _, text) in parts.items():
        (FAQ / file).write_text(text, "utf-8")
    state["questions"] = {k: state["questions"][k] for k in questions}
    state["faq_version"], state["firmware"] = version, firmware
    state_file.write_text(json.dumps(state, ensure_ascii=False, indent=1) + "\n", "utf-8")
    ch = FAQ / "CHANGES.md"
    top = "# Changes\n\n"
    rest = ch.read_text("utf-8")[len(top):] if ch.exists() else ""
    if first:
        rest = f"## {a.date}\n\nTracking started with {len(questions)} questions, FAQ version {version}.\n"
    elif log:
        today = f"## {a.date}\n\n"
        earlier = rest.removeprefix(today)      # a second run on the same day goes under the same date
        rest = today + "".join(log) + ("" if earlier != rest or not rest else "\n") + earlier
    ch.write_text(top + rest, "utf-8")

    build_site(questions, intro, history, state, version, firmware)
    print(f"{len(questions)} questions, {len(files)} pictures, FAQ version {version}, firmware {firmware}")
    print("First run." if first else f"Changed: {len(log)}" + ("" if not log else "\n" + "".join(log)))


if __name__ == "__main__":
    try:
        main()
    except Problem as p:
        sys.exit(f"STOPPED: {p}")
