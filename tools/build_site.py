#!/usr/bin/env python3
"""Build the GitHub Pages site from guide/*.md.

Needs Python-Markdown and PyYAML (pip install markdown pyyaml).

  python tools/build_site.py            # writes _site/
  python tools/build_site.py --check    # also fails on broken internal links
"""
import argparse
import datetime
import html
import json
import os
import re
import shutil
import subprocess
import sys
from urllib.parse import urlparse

import markdown
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GUIDE = os.path.join(ROOT, "guide")
SITE = os.path.join(ROOT, "site")
OUT = os.path.join(ROOT, "_site")

CONF = json.load(open(os.path.join(SITE, "site.json"), encoding="utf-8"))
BASE = CONF["base_url"].rstrip("/")
PREFIX = urlparse(BASE).path.rstrip("/")
REPO = CONF["repo"]
FM = re.compile(r"\A---\n(.*?)\n---\n", re.S)


def url_for(slug):
    return f"{PREFIX}/" if slug == "index" else f"{PREFIX}/{slug}/"


def abs_url(slug):
    return f"{BASE}/" if slug == "index" else f"{BASE}/{slug}/"


def load_pages():
    pages = {}
    for dirpath, _, files in os.walk(GUIDE):
        for f in sorted(files):
            if not f.endswith(".md"):
                continue
            path = os.path.join(dirpath, f)
            rel = os.path.relpath(path, GUIDE)[:-3].replace(os.sep, "/")
            text = open(path, encoding="utf-8").read()
            m = FM.match(text)
            if not m:
                raise SystemExit(f"{path}: missing front matter")
            meta = yaml.safe_load(m.group(1)) or {}
            meta["slug"] = rel
            meta["path"] = path
            meta["body"] = text[m.end():]
            pages[rel] = meta
    return pages


def git_date(path):
    try:
        out = subprocess.run(["git", "-C", ROOT, "log", "-1", "--format=%cs", "--", path],
                             capture_output=True, text=True, timeout=20).stdout.strip()
        return out or None
    except (OSError, subprocess.SubprocessError):
        return None


def rewrite_links(html_text, page, pages, problems):
    page_dir = os.path.dirname(page["path"])

    def fix(m):
        attr, target = m.group(1), m.group(2)
        if re.match(r"^(https?:|mailto:|#|data:)", target) or target.startswith(PREFIX + "/"):
            return m.group(0)
        path, _, frag = target.partition("#")
        frag = "#" + frag if frag else ""
        full = os.path.normpath(os.path.join(page_dir, path))
        rel = os.path.relpath(full, GUIDE).replace(os.sep, "/")
        if path.endswith(".md") and not rel.startswith(".."):
            slug = rel[:-3]
            if slug not in pages:
                problems.append(f"{page['slug']}: link to missing page {target}")
            return f'{attr}="{url_for(slug)}{frag}"'
        repo_rel = os.path.relpath(full, ROOT).replace(os.sep, "/")
        if repo_rel.startswith(".."):
            problems.append(f"{page['slug']}: link outside the repo {target}")
            return m.group(0)
        if not os.path.exists(full) and not repo_rel.startswith("results/"):
            # results/ is written by the benchmark workflow, so it may not exist yet in a fresh clone
            problems.append(f"{page['slug']}: link to missing file {target}")
        if repo_rel.startswith(("data/", "results/")):
            return f'{attr}="{PREFIX}/{repo_rel}{frag}"'
        kind = "tree" if os.path.isdir(full) else "blob"
        return f'{attr}="{REPO}/{kind}/main/{repo_rel}{frag}"'

    return re.sub(r'(href|src)="([^"]+)"', fix, html_text)


def inline_svgs(html_text):
    """Replace <img src=".../x.svg"> charts with the SVG itself, so tooltips work."""
    def repl(m):
        src = m.group(1)
        rel = src[len(PREFIX) + 1:] if src.startswith(PREFIX + "/") else None
        if not rel or not rel.startswith("results/"):
            return m.group(0)
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            return m.group(0)
        svg = open(path, encoding="utf-8").read()
        svg = re.sub(r"<\?xml[^>]*>\s*", "", svg)
        return f'<figure class="chart">{svg}</figure>'
    return re.sub(r'<p>\s*<img[^>]*src="([^"]+\.svg)"[^>]*>\s*</p>', repl, html_text)


def toc_html(tokens):
    items = []
    for t in tokens:
        for child in t.get("children", []):
            items.append(f'<li><a href="#{child["id"]}">{child["name"]}</a></li>')
    if len(items) < 2:
        return ""
    return '<nav class="toc" aria-label="On this page"><p class="toc-title">On this page</p><ul>' + "".join(items) + "</ul></nav>"


def nav_html(pages, current):
    out = []
    for group in CONF["nav"]:
        links = []
        for slug in group["items"]:
            p = pages.get(slug)
            if not p:
                continue
            label = html.escape(p.get("nav", p.get("h1", p["title"])))
            cur = ' aria-current="page"' if slug == current else ""
            links.append(f'<li><a href="{url_for(slug)}"{cur}>{label}</a></li>')
        out.append(f'<div class="nav-group"><p class="nav-title">{html.escape(group["title"])}</p><ul>{"".join(links)}</ul></div>')
    return "".join(out)


def prev_next(pages, current):
    order = [s for g in CONF["nav"] for s in g["items"] if s in pages]
    if current not in order:
        return ""
    i = order.index(current)
    parts = []
    if i > 0:
        p = pages[order[i - 1]]
        parts.append(f'<a class="pn prev" href="{url_for(p["slug"])}"><span>Previous</span>{html.escape(p.get("nav", p["title"]))}</a>')
    if i + 1 < len(order):
        p = pages[order[i + 1]]
        parts.append(f'<a class="pn next" href="{url_for(p["slug"])}"><span>Next</span>{html.escape(p.get("nav", p["title"]))}</a>')
    return '<nav class="prevnext" aria-label="More pages">' + "".join(parts) + "</nav>"


def faq_html(faq):
    if not faq:
        return ""
    out = ['<section class="faq" aria-labelledby="faq"><h2 id="faq">Questions people ask</h2>']
    for item in faq:
        answer = markdown.markdown(item["a"], extensions=["extra"])
        out.append(f'<details><summary>{html.escape(item["q"])}</summary>{answer}</details>')
    out.append("</section>")
    return "".join(out)


def json_ld(page, modified):
    slug = page["slug"]
    author = {"@type": "Person", "name": "Claniel", "url": "https://github.com/Claniel"}
    graph = []
    kind = page.get("schema", "TechArticle")
    if kind == "WebApplication":
        graph.append({
            "@type": "WebApplication", "name": page["h1"], "url": abs_url(slug), "description": page["description"],
            "applicationCategory": "DeveloperApplication", "operatingSystem": "Any (runs in the browser)",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}, "author": author,
        })
    else:
        graph.append({
            "@type": "TechArticle", "headline": page["title"][:110], "description": page["description"],
            "url": abs_url(slug), "mainEntityOfPage": abs_url(slug), "inLanguage": "en",
            "datePublished": page.get("published", "2026-12-21"), "dateModified": modified,
            "author": author, "publisher": author,
            "image": f"{BASE}/social-preview.png",
            "about": page.get("about", ["Minecraft server", "PaperMC"]),
            "proficiencyLevel": page.get("level", "Beginner"),
        })
    if slug == "index":
        graph.append({"@type": "WebSite", "name": CONF["name"], "url": f"{BASE}/", "description": CONF["description"]})
    else:
        graph.append({"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": CONF["short"], "item": f"{BASE}/"},
            {"@type": "ListItem", "position": 2, "name": page.get("nav", page["title"]), "item": abs_url(slug)},
        ]})
    if page.get("faq"):
        graph.append({"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", f["a"])}}
            for f in page["faq"]]})
    return json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, indent=1).replace("</", "<\\/")


TEMPLATE = open(os.path.join(SITE, "template.html"), encoding="utf-8").read()


def hero_html():
    """The home page hero from tools/render_results.py, or "" when it has not been rendered yet."""
    path = os.path.join(SITE, "generated", "hero.html")
    if not os.path.exists(path):
        return ""
    with open(path, encoding="utf-8") as f:
        return f.read().replace("PREFIX/", PREFIX + "/")


def render(page, pages, problems, today):
    md = markdown.Markdown(extensions=["extra", "toc", "sane_lists", "md_in_html"],
                           extension_configs={"toc": {"toc_depth": "2-3", "permalink": False}})
    body = md.convert(page["body"])
    body = rewrite_links(body, page, pages, problems)
    body = inline_svgs(body)
    h1s = len(re.findall(r"<h1[\s>]", body))
    if h1s:
        problems.append(f"{page['slug']}: page body has its own <h1>; use the front matter h1")
    modified = page.get("modified") or git_date(page["path"]) or today
    scripts = "".join(f'<script src="{PREFIX}/assets/{s}" defer></script>' for s in page.get("scripts", []))
    lead = f'<p class="lead">{html.escape(page["lead"])}</p>' if page.get("lead") else ""
    edit = f'{REPO}/edit/main/guide/{page["slug"]}.md'
    hero = hero_html() if page.get("hero") else ""
    values = {
        "title": html.escape(page["title"]),
        "description": html.escape(page["description"]),
        "canonical": abs_url(page["slug"]),
        "prefix": PREFIX,
        "jsonld": json_ld(page, modified),
        "nav": nav_html(pages, page["slug"]),
        # The hero carries the page's h1; without a rendered hero the normal page head is used.
        "pagehead": "" if hero else f'<header class="page-head"><h1>{html.escape(page["h1"])}</h1>{lead}</header>',
        "hero": hero,
        "body": body,
        "toc": toc_html(md.toc_tokens) if page.get("toc", True) else "",
        "faq": faq_html(page.get("faq")),
        "prevnext": prev_next(pages, page["slug"]),
        "modified": modified,
        "edit": edit,
        "repo": REPO,
        "scripts": scripts,
        "page_class": "home" if page["slug"] == "index" else "doc",
        "og_type": "website" if page["slug"] == "index" else "article",
    }
    out = TEMPLATE
    for k, v in values.items():
        out = out.replace("{{" + k + "}}", v)
    if len(re.findall(r"<h1[\s>]", out)) != 1:
        problems.append(f"{page['slug']}: needs exactly one <h1>")
    if "{{" in out:
        problems.append(f"{page['slug']}: unfilled template field {re.search(r'{{[^}]+}}', out).group(0)}")
    search = {"t": page.get("nav", page["title"]), "u": url_for(page["slug"]),
              "h": [t["name"] for t in md.toc_tokens for t in [t] + t.get("children", [])][:40],
              "d": page["description"]}
    return out, search, modified


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    today = datetime.date.today().isoformat()
    pages = load_pages()
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    shutil.copytree(os.path.join(SITE, "assets"), os.path.join(OUT, "assets"))
    for d in ("data", "results"):
        if os.path.isdir(os.path.join(ROOT, d)):
            shutil.copytree(os.path.join(ROOT, d), os.path.join(OUT, d))
    for f in ("social-preview.png",):
        src = os.path.join(ROOT, "docs", f)
        if os.path.exists(src):
            shutil.copy(src, os.path.join(OUT, f))
    problems = []
    index = []
    sitemap = []
    for slug, page in sorted(pages.items()):
        for key in ("title", "h1", "description"):
            if not page.get(key):
                problems.append(f"{slug}: front matter needs {key}")
        if not 50 <= len(page.get("description", "")) <= 170:
            problems.append(f"{slug}: description should be 50 to 170 characters ({len(page.get('description', ''))})")
        out, search, modified = render(page, pages, problems, today)
        dest = os.path.join(OUT, "index.html" if slug == "index" else os.path.join(slug, "index.html"))
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        open(dest, "w", encoding="utf-8").write(out)
        index.append(search)
        sitemap.append(f"<url><loc>{abs_url(slug)}</loc><lastmod>{modified}</lastmod></url>")
    json.dump(index, open(os.path.join(OUT, "assets", "search.json"), "w", encoding="utf-8"), ensure_ascii=False)
    open(os.path.join(OUT, "sitemap.xml"), "w", encoding="utf-8").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(sitemap) + "\n</urlset>\n")
    open(os.path.join(OUT, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n")
    nf = TEMPLATE
    for k, v in {"title": "Page not found", "description": "This page does not exist.", "canonical": f"{BASE}/",
                 "prefix": PREFIX, "jsonld": "{}", "nav": nav_html(pages, ""),
                 "pagehead": '<header class="page-head"><h1>Page not found</h1><p class="lead">This address does not exist. Use the menu or the search box.</p></header>',
                 "hero": "", "body": "", "toc": "", "faq": "", "prevnext": "", "modified": today,
                 "edit": REPO, "repo": REPO, "scripts": "", "page_class": "doc", "og_type": "website"}.items():
        nf = nf.replace("{{" + k + "}}", v)
    nf = nf.replace('<meta name="robots" content="index,follow">', '<meta name="robots" content="noindex">')
    open(os.path.join(OUT, "404.html"), "w", encoding="utf-8").write(nf)
    open(os.path.join(OUT, ".nojekyll"), "w").write("")
    print(f"built {len(pages)} pages into {os.path.relpath(OUT, ROOT)}/")
    if problems:
        print("\n".join("problem: " + p for p in problems))
        if a.check:
            sys.exit(1)


if __name__ == "__main__":
    main()
