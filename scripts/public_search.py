"""Read public search result titles and snippets without a search API key."""
from html.parser import HTMLParser
from urllib.parse import urlencode, unquote
from urllib.request import urlopen


class Results(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack = []
        self.rows = []
        self.anchor = None

    def handle_starttag(self, tag, attrs):
        if tag in ("div", "li", "section", "article"):
            self.stack.append([tag, []])
        if tag == "a":
            url = dict(attrs).get("href") or ""
            if url.startswith("https://r.search.yahoo.co.jp/") and "/RU=" in url:
                url = unquote(url.split("/RU=")[1].split("/RK=")[0])
            self.anchor = (url, [], [parts for _, parts in self.stack[::-1]])

    def handle_data(self, data):
        if self.anchor:
            self.anchor[1].append(data)
        for _, parts in self.stack:
            parts.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.anchor:
            self.rows.append(self.anchor)
            self.anchor = None
        if self.stack and self.stack[-1][0] == tag:
            self.stack.pop()

    def results(self):
        for url, labels, parents in self.rows:
            title = " ".join(labels).strip()
            if not title:
                continue
            snippet = ""
            for parts in parents:
                text = " ".join(parts).strip()
                if len(text) > len(title) + 40 and len(text) < 950 and text.count(title) == 1:
                    if any(other != url and len(" ".join(label)) > 15 and parts is block
                           for other, label, blocks in self.rows for block in blocks):
                        break
                    snippet = text
                    break
            yield url, title, snippet


def lookup(site, keyword):
    query = urlencode({"p": f"site:{site} {keyword}"})
    with urlopen("https://search.yahoo.co.jp/search?" + query, timeout=20) as response:
        page = Results()
        page.feed(response.read(3000000).decode("utf-8", "replace"))
        return list(page.results())
