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

articles = []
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
        if fm.get("tour_code") else "https://www.lohastravel.com.tw/")
    body_html = markdown.markdown(body, extensions=["tables", "sane_lists"])
    url = f"{SITE}/articles/{slug}/"
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Article", "headline": title, "description": summary,
         "image": cover, "datePublished": date, "inLanguage": "zh-Hant",
         "mainEntityOfPage": url, "author": ORG, "publisher": ORG},
        ORG]}
    page = f"""<!DOCTYPE html>
<html lang="zh-Hant"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}｜樂活旅行社 - 旅人誌</title>
<meta name="description" content="{html.escape(summary)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="article">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(summary)}">
<meta property="og:image" content="{html.escape(cover)}">
<meta property="og:url" content="{url}">
<meta property="og:site_name" content="樂活旅行社 - 旅人誌">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<style>body{{font-family:system-ui,"Noto Sans TC",sans-serif;background:#f7faf7;color:#1c2b22;margin:0;line-height:1.9}}
main{{max-width:760px;margin:0 auto;padding:28px 20px 60px}}img{{max-width:100%;height:auto;border-radius:14px}}
a{{color:#0b6e4f}}header,footer{{max-width:760px;margin:0 auto;padding:18px 20px}}
.cta{{display:inline-block;background:#0b6e4f;color:#fff;padding:12px 22px;border-radius:999px;text-decoration:none;margin:18px 0}}
table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #cfddd2;padding:8px}}</style></head>
<body><header><a href="{SITE}/">樂活旅行社 - 旅人誌</a>・分享旅遊知識與旅遊樂趣</header>
<main><h1>{html.escape(title)}</h1><p>{html.escape(summary)}</p>
{f'<img src="{html.escape(cover)}" alt="{html.escape(title)}">' if cover else ''}
{body_html}
<p><a class="cta" href="{html.escape(tour_url)}">讀完想出發了嗎？看樂活旅遊對應行程</a></p>
<p><a href="https://lin.ee/6aOLpVT">LINE 諮詢樂活旅遊</a>・<a href="{SITE}/">回旅人誌首頁看更多文章</a></p>
</main><footer>樂活旅遊（樂活旅行社股份有限公司）｜臺北市松山區南京東路3段346之3號9樓 (02)2777-1997｜台中市西區五權七街135號 (04)3707-3535｜團體旅遊・畢業旅行・企業旅遊・客製包團</footer>
</body></html>"""
    out = ROOT / "articles" / slug
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(page, encoding="utf-8")
    articles.append((slug, date))

urls = [f"  <url><loc>{SITE}/</loc></url>"] + [
    f"  <url><loc>{SITE}/articles/{s}/</loc><lastmod>{d}</lastmod></url>"
    for s, d in articles]
(ROOT / "sitemap.xml").write_text(
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "\n".join(urls) + "\n</urlset>\n", encoding="utf-8")
(ROOT / "robots.txt").write_text(
    f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n", encoding="utf-8")
print(f"generated {len(articles)} article pages + sitemap + robots")
