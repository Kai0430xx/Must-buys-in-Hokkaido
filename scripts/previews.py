"""Collect only public post preview URLs, never a copy of the photo."""
import os
import json
import re
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener

DATA = Path(__file__).resolve().parents[1] / "data"
POST = re.compile(r"https://(?:www\.)?(?:instagram\.com/(?:p|reels?|tv)/[\w-]+|threads\.(?:net|com)/(?:@[\w.-]+/post|t)/[\w-]+)/?")


def image_url(url):
    return bool(re.fullmatch(r"https://[a-zA-Z0-9.-]+\.(?:cdninstagram\.com|fbcdn\.net)/[^\s]+", url)
                and not re.search(r"t51\.2885-19|t39\.30808-1/|profile_pic|s150x150", url))


class PublicOnly(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if POST.fullmatch(newurl) or image_url(newurl):
            return super().redirect_request(req, fp, code, msg, headers, newurl)


class Preview(HTMLParser):
    def __init__(self):
        super().__init__()
        self.photos = []
        self.description = ""

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "meta" and (attrs.get("property") or attrs.get("name")) == "og:description":
            self.description = (attrs.get("content") or "")[:1000]
        if tag == "meta" and (attrs.get("property") or attrs.get("name")) in (
                "og:image", "og:image:secure_url", "twitter:image"):
            url = attrs.get("content") or ""
            if image_url(url) and url not in self.photos:
                self.photos.append(url)


def description(link):
    if not POST.fullmatch(link):
        return ""
    parser = Preview()
    try:
        with build_opener(PublicOnly()).open(link.replace("threads.net/", "threads.com/"), timeout=6) as response:
            parser.feed(response.read(1200000).decode("utf-8", "replace"))
    except (OSError, ValueError):
        return ""
    return parser.description


def collect(link):
    opener = build_opener(PublicOnly())
    parser = Preview()
    with opener.open(link, timeout=8) as response:
        parser.feed(response.read(2500000).decode("utf-8", "replace"))
    valid = []
    for url in parser.photos[:4]:
        try:
            with opener.open(url, timeout=6) as photo:
                if photo.headers.get_content_type() in ("image/jpeg", "image/webp", "image/png") and photo.read(16):
                    valid.append(url)
        except (OSError, ValueError):
            continue
    return valid


def main():
    items = json.loads((DATA / "items.json").read_text())
    links = list(dict.fromkeys(link for item in items for link in item["source_links"]
                               if POST.fullmatch(link)))
    path = DATA / "previews.json"
    old = json.loads(path.read_text()) if path.exists() else {}
    result = {k: old[k] for k in links if k in old}
    if os.getenv("NEW_ONLY") == "true":
        links = [link for link in links if link not in result]
    start = (int(time.time() // 86400) * 100) % max(1, len(links))
    refreshed = 0
    for link in (links[start:] + links[:start])[:100]:
        try:
            photos = collect(link.replace("threads.net/", "threads.com/"))
            if photos:
                result[link] = photos
                refreshed += 1
            else:
                result.pop(link, None)
        except (OSError, ValueError) as exc:
            if getattr(exc, "code", None) in (404, 410):
                result.pop(link, None)
            print(urlsplit(link).hostname, type(exc).__name__, getattr(exc, "code", ""))
        time.sleep(1)
    path.write_text(json.dumps(result, indent=2) + "\n")
    print(f"::notice::Updated public previews for {refreshed} of {min(len(links),100)} posts")


if __name__ == "__main__":
    main()
