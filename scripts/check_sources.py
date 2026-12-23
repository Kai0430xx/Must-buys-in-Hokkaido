"""Read-only source diagnostics. Emit only status codes, counts and known terms."""
import os
import re
import json
from urllib.request import urlopen, Request
from urllib.parse import urlencode, unquote
from urllib.error import HTTPError


def probe(name, url, headers=None):
    try:
        with urlopen(Request(url, headers=headers or {}), timeout=15) as r:
            body = r.read(3000000).decode("utf8", "replace")
            if name == "Gemini":
                models = {m["name"] for m in json.loads(body)["models"]}
                return " ".join(m for m in ["gemini-2.5-flash", "gemini-3.1-flash-lite",
                                             "gemini-2.5-flash-lite"] if "models/"+m in models) or "other models"
            page = unquote(body).replace(r"\/", "/")
            return f"{r.status} matches " + str(len(set(re.findall(
                r'(?:instagram.com/(?:p|reel)/|threads.com/@[^/ ]+/post/)[\w-]+', page))))
    except HTTPError as e:
        if name != "Google":
            return str(e.code)
        message = json.load(e)["error"]["message"].lower()
        allowed = set("this project does not have the access to custom search json api has no permission is enabled for use caller request blocked requests from are denied service disabled key invalid referer forbidden please contact support customers new available only existing quota limit exceeded daily authorized been granted restricted can be used by configured".split())
        return str(e.code) + " " + " ".join(w if w in allowed else "_" for w in re.findall("[a-z]+", message)[:50])
    except Exception as e:
        return type(e).__name__


if __name__ == "__main__":
    q = urlencode({"q": "site:instagram.com 北海道 必買"})
    for name, url in [
        ("Google", "https://customsearch.googleapis.com/customsearch/v1?" + q + "&" +
         urlencode(dict(key=os.environ["GOOGLE_API_KEY"], cx=os.environ["GOOGLE_CSE_ID"]))),
        ("Gemini", "https://generativelanguage.googleapis.com/v1beta/models"),
        ("DuckDuckGo", "https://html.duckduckgo.com/html/?" + q),
        ("Bing", "https://www.bing.com/search?format=rss&" + q),
        ("YahooJP", "https://search.yahoo.co.jp/search?" + q.replace("q=", "p=")),
    ]:
        headers = {"x-goog-api-key": os.environ["GEMINI_API_KEY"]} if name == "Gemini" else {}
        print("::notice::" + name + " " + probe(name, url, headers))
