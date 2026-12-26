#!/usr/bin/env python3
"""Daily import of new posts from the Archdiocese of Hue category into Supabase."""
import os, re, json, hashlib, html
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse
import requests
from bs4 import BeautifulSoup

SOURCE = "https://tonggiaophanhue.org/category/tin-tuc/tin-giao-phan/"
SOURCE_NAME = "Tổng Giáo phận Huế"
SUPABASE_URL = os.environ["SUPABASE_URL"].rstrip("/")
SERVICE_KEY = os.environ["SUPABASE_SERVICE_ROLE_KEY"]
HEADERS = {"User-Agent": "HaUcParishNewsBot/1.0 (+daily source synchronization)"}
HTTP = requests.Session()
HTTP.headers.update(HEADERS)

def get(url):
    r = HTTP.get(url, timeout=35)
    r.raise_for_status()
    return r

def clean_url(url):
    return url.split("#")[0].rstrip("/") + "/"

def parse_archive():
    # Prefer the WordPress category RSS feed; fall back to the visible category page.
    feed_url = SOURCE.rstrip("/") + "/feed/"
    try:
        root = BeautifulSoup(get(feed_url).content, "xml")
        items = root.find_all("item")
        links = [x.link.get_text(strip=True) for x in items if x.link]
        if links:
            return [clean_url(x) for x in links if urlparse(x).netloc.endswith("tonggiaophanhue.org")][:40]
    except Exception as exc:
        print("RSS unavailable, using category HTML:", exc)

    soup = BeautifulSoup(get(SOURCE).text, "html.parser")
    links = []
    candidates = soup.select("article h1 a, article h2 a, article h3 a, .entry-title a, .post-title a, h2 a, h3 a")
    for a in candidates:
        href = a.get("href")
        if not href:
            continue
        full = clean_url(urljoin(SOURCE, href))
        parsed = urlparse(full)
        if parsed.netloc.endswith("tonggiaophanhue.org") and "/category/" not in parsed.path and "/tag/" not in parsed.path:
            if full not in links:
                links.append(full)
    return links[:40]

def text_of(node):
    return re.sub(r"\\s+", " ", node.get_text(" ", strip=True)).strip()

def parse_article(url):
    soup = BeautifulSoup(get(url).text, "html.parser")
    title_node = soup.select_one("h1.entry-title, .entry-title, article h1, main h1, h1")
    title = text_of(title_node) if title_node else ""
    if not title:
        title = (soup.title.get_text(strip=True) if soup.title else "Tin Giáo phận Huế")
    article = None
    selectors = [
        ".entry-content", ".post-content", ".td-post-content",
        "article .content", "main article", ".content-area article",
        "article"
    ]
    for selector in selectors:
        nodes = soup.select(selector)
        if nodes:
            article = max(nodes, key=lambda n: len(n.get_text(" ", strip=True)))
            if len(article.get_text(" ", strip=True)) > 150:
                break
    if article is None:
        raise ValueError("Không tìm thấy nội dung bài viết: " + url)

    date = ""
    time_node = soup.select_one("time[datetime], .posted-on time, .entry-date")
    if time_node:
        date = time_node.get("datetime") or time_node.get_text(strip=True)
    if date:
        try:
            date = datetime.fromisoformat(date.replace("Z", "+00:00")).date().isoformat()
        except Exception:
            m = re.search(r"(20\\d{2})[-/.](\\d{1,2})[-/.](\\d{1,2})", date)
            if m:
                date = f"{int(m.group(1)):04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    if not date:
        date = datetime.now(timezone.utc).date().isoformat()

    # Keep article text, formatting, links, and original image URLs; remove executable/irrelevant elements.
    for bad in article.select("script, style, noscript, form, button, nav, .sharedaddy, .jp-relatedposts, .related, .post-navigation, .adsbygoogle"):
        bad.decompose()
    for img in article.find_all("img"):
        src = img.get("src") or img.get("data-src") or img.get("data-lazy-src")
        if src:
            img["src"] = urljoin(url, src)
        srcset = img.get("data-srcset") or img.get("srcset")
        if srcset:
            img["srcset"] = ", ".join(
                urljoin(url, part.strip()) if part.strip().startswith("/") else part.strip()
                for part in srcset.split(",")
            )
        for attr in ("data-src", "data-srcset", "data-lazy-src", "width", "height", "decoding", "loading"):
            img.attrs.pop(attr, None)
        img["loading"] = "lazy"
        img["referrerpolicy"] = "no-referrer-when-downgrade"
    for a in article.find_all("a", href=True):
        a["href"] = urljoin(url, a["href"])
        a["target"] = "_blank"
        a["rel"] = "noopener noreferrer"
    for tag in article.find_all(True):
        # Strip inline handlers and style attributes from source markup.
        for attr in list(tag.attrs):
            if attr.lower().startswith("on") or attr.lower() == "style":
                tag.attrs.pop(attr, None)

    body_html = "".join(str(x) for x in article.contents)
    plain = text_of(article)
    excerpt = plain[:260] + ("…" if len(plain) > 260 else "")
    # Prefer a page-specific social/WordPress featured image, then fall back
    # to the first meaningful image inside the article body.
    image = ""
    for selector, attr in [
        ('meta[property="og:image"]', "content"),
        ('meta[name="twitter:image"]', "content"),
        ('meta[property="twitter:image"]', "content"),
        ('link[rel="image_src"]', "href"),
    ]:
        node = soup.select_one(selector)
        candidate = node.get(attr, "").strip() if node else ""
        if candidate:
            image = urljoin(url, candidate)
            break
    if not image:
        for first_img in article.find_all("img"):
            candidate = first_img.get("src", "").strip()
            if candidate and not re.search(r"(logo|avatar|icon|placeholder|blank)", candidate, re.I):
                image = candidate
                break
    return {
        "title": title[:300],
        "date": date,
        "excerpt": excerpt,
        "body": plain,
        "bodyHtml": body_html,
        "image": image,
        "sourceUrl": url,
        "sourceName": SOURCE_NAME,
    }

def main():
    # Supabase sb_secret_* keys belong in the apikey header only; they are not JWTs.
    # Do not send them as Authorization: Bearer, which can cause 403 responses.
    headers = {"apikey": SERVICE_KEY}
    api = SUPABASE_URL + "/rest/v1/site_content"
    r = HTTP.get(api, params={"id": "eq.1", "select": "payload"}, headers=headers, timeout=30)
    if not r.ok:
        raise RuntimeError(f"Supabase read failed: HTTP {r.status_code}: {r.text[:1200]}")
    rows = r.json()
    if not rows:
        raise RuntimeError("site_content row id=1 chưa tồn tại. Hãy chạy schema Supabase trước.")
    payload = rows[0].get("payload") or {}
    posts = payload.get("posts") or []
    known = {clean_url(p.get("sourceUrl", "")) for p in posts if p.get("sourceUrl")}
    links = parse_archive()
    added = []
    for url in links:
        normalized = clean_url(url)
        if normalized in known:
            continue
        try:
            post = parse_article(normalized)
            post["id"] = int(hashlib.sha256(normalized.encode()).hexdigest()[:12], 16)
            post["category"] = "Tin Giáo phận"
            post["published"] = True
            post["importedAt"] = datetime.now(timezone.utc).isoformat()
            posts.insert(0, post)
            known.add(normalized)
            added.append(post["title"])
            print("Imported:", post["title"])
        except Exception as exc:
            print("Skipped:", normalized, exc)

    if added:
        payload["posts"] = posts
        patch = HTTP.patch(
            api,
            params={"id": "eq.1"},
            headers={**headers, "Content-Type": "application/json", "Prefer": "return=minimal"},
            json={"payload": payload, "updated_at": datetime.now(timezone.utc).isoformat()},
            timeout=45,
        )
        if not patch.ok:
            raise RuntimeError(f"Supabase write failed: HTTP {patch.status_code}: {patch.text[:1200]}")
    print(json.dumps({"checked": len(links), "imported": len(added), "titles": added}, ensure_ascii=False))

if __name__ == "__main__":
    main()
