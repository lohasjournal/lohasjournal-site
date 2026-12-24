#!/usr/bin/env python3
"""Generate static SEO article pages + sitemap + robots for lohasjournal.com.
Run after adding/editing articles: PYTHONPATH=/tmp/pylibs python3 build_seo.py
"""
import html, json, pathlib, re, sys
sys.path.insert(0, "/tmp/pylibs")
import markdown, yaml

ROOT = pathlib.Path(__file__).parent
SITE = "https://lohasjournal.com"
ORG = {
    "@type": "TravelAgency",
    "name": "樂活旅遊（樂活旅行社股份有限公司）",
    "alternateName": ["樂活旅遊", "樂活旅行社", "Lohas Travel"],
    "url": "https://www.lohastravel.com.tw/",
    "telephone": "+886-2-2777-1997",
    "address": {"@type": "PostalAddress", "streetAddress": "南京東路3段346之3號9樓",
                "addressLocality": "臺北市松山區", "addressCountry": "TW"},
    "sameAs": ["https://www.facebook.com/lohastour/",
               "https://www.instagram.com/lohastravel/", SITE],
}

def parse(p):
    t = p.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", t, re.S)
    fm = yaml.safe_load(m.group(1)) if m else {}
    body = m.group(2) if m else t
    return fm or {}, body

# Mirror the homepage app's image rules (index.html dedupeBodyHtml /
# cleanCaption) so static SEO pages show the same thing visitors see:
# no photo repeated on one page (cover included), Hsu-supplied photos
# keep only their sight-description caption, Wikimedia credit stays.
# Sole exception, at Hsu's request: the Chiang Mai elephant photo is
# both cover and elephant-camp section image.
COVER_REPEAT_OK = {"chiangmai-elephants.jpg"}

def img_key(u):
    s = re.split(r"[?#]", u or "")[0]
    s = s.rsplit("/", 1)[-1].lower()
    return re.sub(r"^\d+px-", "", s)

def clean_caption(s):
    s = (s or "").strip()
    if not re.search(r"unsplash|付費素材|使用者提供|主理人提供", s, re.I):
        return s
    s = re.sub(r"[｜|]\s*(?:照片(?:來源)?|圖片來源|來源)?\s*[:：]?\s*[^｜|]*"
               r"(?:unsplash|付費素材|使用者提供|主理人提供)[^｜|]*$", "", s, flags=re.I)
    s = re.sub(r"\s*[（(][^（）()]*(?:unsplash|付費素材|使用者提供|主理人提供)"
               r"[^（）()]*[）)]\s*$", "", s, flags=re.I)
    s = re.sub(r"^(?:照片(?:來源)?|圖片來源|來源)\s*[:：]\s*.*$", "", s, flags=re.I)
    if re.match(r"^(?:unsplash|付費素材.*|使用者提供.*|主理人提供.*)$", s, re.I):
        s = ""
    return re.sub(r"[｜|：:，,、\s]+$", "", s).strip()

def clean_body(body_html, cover):
    # Drop standalone source lines (e.g. "> 圖片來源：…（Unsplash）").
    body_html = re.sub(
        r"<blockquote>\s*<p>(?:(?!</p>).)*?(?:unsplash|付費素材|使用者提供)"
        r"(?:(?!</p>).)*?</p>\s*</blockquote>", "", body_html,
        flags=re.I | re.S)
    # Clean italic captions (same paragraph as the image, or their
    # own paragraph); remove ones left empty.
    def cap_sub(m):
        inner = re.sub(r"<[^>]+>", "", m.group(1))
        cleaned = clean_caption(inner)
        if cleaned == inner.strip():
            return m.group(0)
        return f"<em>{html.escape(cleaned)}</em>" if cleaned else ""
    body_html = re.sub(
        r"<em>((?:(?!</em>).)*?(?:unsplash|付費素材|使用者提供|主理人提供)"
        r"(?:(?!</em>).)*?)</em>", cap_sub, body_html, flags=re.I | re.S)
    body_html = re.sub(r"<p>\s*</p>", "", body_html)
    # Dedupe body images against the cover and each other, taking the
    # caption paragraph that follows a removed image with it.
    cover_key = img_key(cover)
    seen = {cover_key} if cover_key else set()
    repeat_used = set()
    cover_caption = []
    def img_sub(m):
        key = img_key(m.group(1) or m.group(2))
        if not key:
            return ""
        if key in seen:
            if key == cover_key and key in COVER_REPEAT_OK \
                    and key not in repeat_used:
                repeat_used.add(key)
                return m.group(0)
            if key == cover_key and not cover_caption:
                # Keep the removed duplicate's caption (Wikimedia
                # credit included) as the hero image's caption.
                cap = re.search(r"<em>(.*?)</em>", m.group(0), re.S)
                if cap:
                    cover_caption.append(
                        re.sub(r"<[^>]+>", "", cap.group(1)).strip())
            return ""
        seen.add(key)
        return m.group(0)
    body_html = re.sub(
        r'<p><img[^>]*\ssrc="([^"]*)"[^>]*>'
        r'(?:\s*<em>.*?</em>)?\s*</p>'
        r'(?:\s*<p><em>.*?</em></p>)?'
        r'|<img[^>]*\ssrc="([^"]*)"[^>]*>',
        img_sub, body_html, flags=re.S)
    return body_html, (cover_caption[0] if cover_caption else "")

articles = []
index_articles = []
for p in sorted((ROOT / "content/articles").glob("*.md")):
    fm, body = parse(p)
    slug = p.stem
    title = fm.get("title", slug)
    summary = fm.get("summary", "")
    cover = fm.get("cover", "")
    if cover.startswith("/"):
        cover = SITE + cover
    date = str(fm.get("date", "2026-12-19"))
    tour_url = fm.get("tour_url") or (
        f"https://www.lohastravel.com.tw/travel_content.html?{fm['tour_code']}"
        if fm.get("tour_code") else "")
    cta_html = (f'<p><a class="cta" href="{html.escape(tour_url)}">'
                '讀完想出發了嗎？看樂活旅遊對應行程</a></p>') if tour_url else ""
    body_html, cover_caption = clean_body(
        markdown.markdown(body, extensions=["tables", "sane_lists"]), cover)
    url = f"{SITE}/articles/{slug}/"
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Article", "headline": title, "description": summary,
         "image": cover, "datePublished": date, "inLanguage": "zh-Hant",
         "mainEntityOfPage": url, "author": ORG, "publisher": ORG},
        ORG]}
    page = f"""<!DOCTYPE html>
<html lang="zh-Hant"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}｜樂活帶你玩</title>
<meta name="description" content="{html.escape(summary)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="article">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(summary)}">
<meta property="og:image" content="{html.escape(cover)}">
<meta property="og:url" content="{url}">
<meta property="og:site_name" content="樂活帶你玩">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<style>body{{font-family:system-ui,"Noto Sans TC",sans-serif;background:#f7faf7;color:#1c2b22;margin:0;line-height:1.9}}
main{{max-width:760px;margin:0 auto;padding:28px 20px 60px}}img{{max-width:100%;height:auto;border-radius:14px}}
a{{color:#0b6e4f}}header,footer{{max-width:760px;margin:0 auto;padding:18px 20px}}
.cta{{display:inline-block;background:#0b6e4f;color:#fff;padding:12px 22px;border-radius:999px;text-decoration:none;margin:18px 0}}
figcaption,p>em{{font-size:.72rem;color:#999;line-height:1.5}}
table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #cfddd2;padding:8px}}</style></head>
<body><header><a href="{SITE}/">樂活帶你玩</a>・分享旅遊知識與旅遊樂趣</header>
<main><h1>{html.escape(title)}</h1><p>{html.escape(summary)}</p>
{f'<img src="{html.escape(cover)}" alt="{html.escape(title)}">' if cover else ''}{f'<p><em>{html.escape(cover_caption)}</em></p>' if cover_caption else ''}
{body_html}
{cta_html}
<p><a href="https://lin.ee/6aOLpVT">LINE 諮詢樂活旅遊</a>・<a href="{SITE}/">回樂活帶你玩首頁看更多文章</a></p>
</main><footer>樂活旅遊（樂活旅行社股份有限公司）｜臺北市松山區南京東路3段346之3號9樓 (02)2777-1997｜台中市西區五權七街135號 (04)3707-3535｜團體旅遊・畢業旅行・企業旅遊・客製包團</footer>
</body></html>"""
    out = ROOT / "articles" / slug
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(page, encoding="utf-8")
    articles.append((slug, date))
    index_articles.append({
        "slug": slug,
        "file": p.name,
        "path": f"content/articles/{p.name}",
        "frontmatter": {k: (str(v) if v is not None else "") for k, v in fm.items()},
    })

urls = [f"  <url><loc>{SITE}/</loc></url>"] + [
    f"  <url><loc>{SITE}/articles/{s}/</loc><lastmod>{d}</lastmod></url>"
    for s, d in articles]
(ROOT / "sitemap.xml").write_text(
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "\n".join(urls) + "\n</urlset>\n", encoding="utf-8")
(ROOT / "robots.txt").write_text(
    f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n", encoding="utf-8")
# Same-origin article index: the homepage reads this first so it does
# not depend on the GitHub API (rate limits silently hid new articles).
(ROOT / "content/index.json").write_text(
    json.dumps({"generated": "build_seo.py", "count": len(index_articles),
                "articles": index_articles}, ensure_ascii=False, indent=1),
    encoding="utf-8")
print(f"generated {len(articles)} article pages + sitemap + robots + content/index.json")
