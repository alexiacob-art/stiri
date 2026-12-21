"""
Generator de site static pentru Marketing News powered by Refresh (stiri.refreshxit.ro).

Citește articolele din content/*.json și generează fișiere HTML statice în dist/.

Rulare:
    python3 build_site.py
"""

import json
import re
import shutil
import unicodedata
from datetime import datetime
from pathlib import Path
from string import Template
from email.utils import format_datetime

ROOT = Path(__file__).parent
CONTENT_DIR = ROOT / "content"
TEMPLATES_DIR = ROOT / "templates"
DIST_DIR = ROOT / "dist"
SITE_URL = "https://stiri.refreshxit.ro"
SITE_NAME = "Marketing News powered by Refresh"
SITE_DESCRIPTION = "Comentariu original despre cele mai noi știri din marketing, publicitate și AI, de la echipa refreshxit.ro."


def load_articles():
    articles = []
    for path in sorted(CONTENT_DIR.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        data["_path"] = path
        data.setdefault("tags", [])
        articles.append(data)
    articles.sort(key=lambda a: a["published"], reverse=True)
    return articles


def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^\w\s-]", "", text).strip().lower()
    return re.sub(r"[\s_]+", "-", text)


def all_tags(articles: list) -> list:
    seen = {}
    for a in articles:
        for tag in a.get("tags", []):
            seen.setdefault(tag, slugify(tag))
    return sorted(seen.items())


def render_page(template_name: str, **kwargs) -> str:
    tpl = Template((TEMPLATES_DIR / template_name).read_text(encoding="utf-8"))
    return tpl.safe_substitute(**kwargs)


def og_image_tag(cover_image: str | None) -> str:
    if not cover_image:
        return ""
    return f'<meta property="og:image" content="{SITE_URL}/images/{cover_image}">'


def article_schema(article: dict) -> str:
    schema = {
        "@context": "https://schema.org",
        "@type": "NewsArticle",
        "headline": article["title"],
        "description": article["lede"],
        "datePublished": article["published"],
        "keywords": article.get("tags", []),
        "author": {"@type": "Organization", "name": "Marketing News powered by Refresh"},
        "publisher": {"@type": "Organization", "name": "Marketing News powered by Refresh"},
        "mainEntityOfPage": f"{SITE_URL}/articole/{article['slug']}/",
    }
    if article.get("cover_image"):
        schema["image"] = f"{SITE_URL}/images/{article['cover_image']}"
    return f'<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>'


def format_date_ro(iso_date: str) -> str:
    dt = datetime.fromisoformat(iso_date)
    luni = ["ianuarie", "februarie", "martie", "aprilie", "mai", "iunie",
            "iulie", "august", "septembrie", "octombrie", "noiembrie", "decembrie"]
    return f"{dt.day} {luni[dt.month - 1]} {dt.year}"


def reading_time_minutes(body_html: str) -> int:
    words = len(body_html.split())
    return max(1, round(words / 200))


def nav_tags_html(tags: list, active_slug: str | None = None) -> str:
    links = []
    for label, slug in tags:
        cls = "nav-link active" if slug == active_slug else "nav-link"
        links.append(f'<a href="/tag/{slug}/" class="{cls}">{label}</a>')
    return "\n".join(links)


def tag_chips_html(article_tags: list) -> str:
    chips = "".join(f'<a href="/tag/{slugify(t)}/" class="tag-chip">{t}</a>' for t in article_tags)
    return f'<div class="tag-chips">{chips}</div>' if chips else ""


def build_article_page(article: dict, tags: list):
    out_dir = DIST_DIR / "articole" / article["slug"]
    out_dir.mkdir(parents=True, exist_ok=True)

    cover_html = ""
    if article.get("cover_image"):
        cover_html = f'<img class="cover" src="/images/{article["cover_image"]}" alt="{article["title"]}">'

    minutes = reading_time_minutes(article["body_html"])

    content = f"""
<a class="back-link" href="/">&larr; Toate știrile</a>
<article class="article-full">
  {eyebrow_html(article, tags)}
  <h1>{article['title']}</h1>
  <div class="meta">
    <span class="meta-date">{article['source_name']} · {format_date_ro(article['published'])} · {minutes} min citire</span>
  </div>
  {tag_chips_html(article.get('tags', []))}
  {cover_html}
  <div class="lede-block">{article['lede']}</div>
  {article['body_html']}
</article>
""".strip()

    html = render_page(
        "base.html",
        page_title=f"{article['title']} | {SITE_NAME}",
        page_description=article["lede"],
        canonical_url=f"{SITE_URL}/articole/{article['slug']}/",
        og_type="article",
        og_image_tag=og_image_tag(article.get("cover_image")),
        head_extra=article_schema(article),
        content=content,
        nav_tags=nav_tags_html(tags),
    )
    (out_dir / "index.html").write_text(html, encoding="utf-8")


EYEBROW_COLORS = ["teal", "green", "gold"]


def eyebrow_color(tag_label: str, tags: list) -> str:
    labels = [t for t, _ in tags]
    idx = labels.index(tag_label) if tag_label in labels else 0
    return EYEBROW_COLORS[idx % len(EYEBROW_COLORS)]


def eyebrow_html(a: dict, tags: list) -> str:
    primary = a.get("tags", [None])[0] or a["source_name"]
    color = eyebrow_color(primary, tags) if a.get("tags") else "teal"
    slug = slugify(primary)
    href = f"/tag/{slug}/" if a.get("tags") else "/"
    return f'<a href="{href}" class="eyebrow eyebrow-{color}">{primary}</a>'


def list_item_html(a: dict, tags: list) -> str:
    return f"""
<div class="list-item">
  {eyebrow_html(a, tags)}
  <h3><a href="/articole/{a['slug']}/">{a['title']}</a></h3>
  <p class="dek">{a['lede']}</p>
  <div class="list-item-meta">{a['source_name']} · {format_date_ro(a['published'])}</div>
</div>
""".strip()


def hero_html(a: dict, tags: list) -> str:
    return f"""
<div class="hero-story">
  {eyebrow_html(a, tags)}
  <h2><a href="/articole/{a['slug']}/">{a['title']}</a></h2>
  <p class="dek">{a['lede']}</p>
  <div class="list-item-meta">{a['source_name']} · {format_date_ro(a['published'])}</div>
  <a class="read-more" href="/articole/{a['slug']}/">Citește articolul &rarr;</a>
</div>
""".strip()


def section_html(title: str, items_html: str, view_all_href: str | None = None) -> str:
    view_all = f'<a class="view-all" href="{view_all_href}">Vezi tot &rarr;</a>' if view_all_href else ""
    return f"""
<section class="section">
  <div class="section-head">
    <h2 class="section-title">{title}</h2>
    {view_all}
  </div>
  <div class="list">{items_html}</div>
</section>
""".strip()


def build_index_page(articles: list, tags: list):
    masthead = f"""
<div class="hero">
  <span class="badge-live">Actualizat zilnic</span>
  <p>{SITE_DESCRIPTION}</p>
</div>
""".strip()

    if not articles:
        html = render_page(
            "base.html",
            page_title=f"{SITE_NAME} | {SITE_DESCRIPTION}",
            page_description=SITE_DESCRIPTION,
            canonical_url=f"{SITE_URL}/",
            og_type="website", og_image_tag="", head_extra="",
            content=masthead + '\n<p class="empty-state">Niciun articol publicat încă.</p>',
            nav_tags=nav_tags_html(tags),
        )
        (DIST_DIR / "index.html").write_text(html, encoding="utf-8")
        return

    top_story, rest = articles[0], articles[1:]

    sections = [hero_html(top_story, tags)]

    latest_items = "\n".join(list_item_html(a, tags) for a in rest[:8])
    if latest_items:
        sections.append(section_html("Ultimele știri", latest_items))

    featured_slugs = {top_story["slug"]} | {a["slug"] for a in rest[:8]}
    for label, slug in tags:
        matching = [a for a in articles if label in a.get("tags", []) and a["slug"] not in featured_slugs]
        if len(matching) >= 2:
            items = "\n".join(list_item_html(a, tags) for a in matching[:4])
            sections.append(section_html(label, items, view_all_href=f"/tag/{slug}/"))

    content = masthead + "\n" + "\n".join(sections)

    html = render_page(
        "base.html",
        page_title=f"{SITE_NAME} | {SITE_DESCRIPTION}",
        page_description=SITE_DESCRIPTION,
        canonical_url=f"{SITE_URL}/",
        og_type="website",
        og_image_tag="",
        head_extra="",
        content=content,
        nav_tags=nav_tags_html(tags),
    )
    (DIST_DIR / "index.html").write_text(html, encoding="utf-8")


def build_tag_pages(articles: list, tags: list):
    for label, slug in tags:
        matching = [a for a in articles if label in a.get("tags", [])]
        header = f"""
<div class="hero">
  <span class="badge-live">Tag</span>
  <h1>{label}</h1>
  <p>{len(matching)} articol{'e' if len(matching) != 1 else ''} despre {label.lower()}.</p>
</div>
""".strip()
        items = "\n".join(list_item_html(a, tags) for a in matching)
        body = f'<div class="list">{items}</div>' if items else '<p class="empty-state">Niciun articol încă pe acest tag.</p>'

        html = render_page(
            "base.html",
            page_title=f"{label} | {SITE_NAME}",
            page_description=f"Articole despre {label} pe {SITE_NAME}.",
            canonical_url=f"{SITE_URL}/tag/{slug}/",
            og_type="website",
            og_image_tag="",
            head_extra="",
            content=header + "\n" + body,
            nav_tags=nav_tags_html(tags, active_slug=slug),
        )
        out_dir = DIST_DIR / "tag" / slug
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "index.html").write_text(html, encoding="utf-8")


def build_feed(articles: list):
    items = []
    for a in articles[:30]:
        dt = datetime.fromisoformat(a["published"])
        items.append(f"""
    <item>
      <title>{a['title']}</title>
      <link>{SITE_URL}/articole/{a['slug']}/</link>
      <guid>{SITE_URL}/articole/{a['slug']}/</guid>
      <pubDate>{format_datetime(dt)}</pubDate>
      <description><![CDATA[{a['lede']}]]></description>
    </item>""")

    feed = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>{SITE_NAME}</title>
    <link>{SITE_URL}/</link>
    <description>{SITE_DESCRIPTION}</description>
    <language>ro</language>
    {''.join(items)}
  </channel>
</rss>
"""
    (DIST_DIR / "feed.xml").write_text(feed, encoding="utf-8")


def build_sitemap(articles: list, tags: list):
    urls = [f"{SITE_URL}/"]
    urls += [f"{SITE_URL}/articole/{a['slug']}/" for a in articles]
    urls += [f"{SITE_URL}/tag/{slug}/" for _, slug in tags]
    body = "\n".join(f"  <url><loc>{u}</loc></url>" for u in urls)
    sitemap = f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{body}\n</urlset>\n'
    (DIST_DIR / "sitemap.xml").write_text(sitemap, encoding="utf-8")


def build_robots():
    robots = """User-agent: *
Allow: /

User-agent: GPTBot
Allow: /

User-agent: ClaudeBot
Allow: /

User-agent: PerplexityBot
Allow: /

User-agent: Google-Extended
Allow: /

Sitemap: https://stiri.refreshxit.ro/sitemap.xml
"""
    (DIST_DIR / "robots.txt").write_text(robots, encoding="utf-8")


def copy_assets():
    shutil.copy(TEMPLATES_DIR / "style.css", DIST_DIR / "style.css")
    shutil.copy(TEMPLATES_DIR / "favicon.svg", DIST_DIR / "favicon.svg")

    assets_dst = DIST_DIR / "assets"
    assets_dst.mkdir(exist_ok=True)
    for f in (TEMPLATES_DIR / "assets").glob("*"):
        shutil.copy(f, assets_dst / f.name)

    images_src = CONTENT_DIR / "images"
    if images_src.exists():
        images_dst = DIST_DIR / "images"
        images_dst.mkdir(exist_ok=True)
        for img in images_src.glob("*"):
            shutil.copy(img, images_dst / img.name)


def build():
    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    DIST_DIR.mkdir(parents=True)

    articles = load_articles()
    tags = all_tags(articles)

    for a in articles:
        build_article_page(a, tags)
    build_index_page(articles, tags)
    build_tag_pages(articles, tags)
    build_feed(articles)
    build_sitemap(articles, tags)
    build_robots()
    copy_assets()

    print(f"Generat {len(articles)} articole, {len(tags)} taguri, în {DIST_DIR}")


if __name__ == "__main__":
    build()
