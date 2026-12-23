import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import fetch_and_merge as f


class Daily(unittest.TestCase):
    def test_two_runs(self):
        old = [dict(sample=True, item_name="北海道 夾心餅乾", category="伴手禮",
                    reason="酥薄的餅乾搭配濃郁巧克力，獨立包裝適合分送朋友。", buy_location="札幌")]
        product = {k: old[0][k] for k in f.FIELDS}
        links = ["https://www.threads.net/@a/post/X?ref=1",
                 "https://threads.com/@a/post/X", "https://instagram.com/p/Y/"]
        self.assertEqual(f.merge(old, [], "2026-01-01"), old)

        def api(url, body=None):
            if body is None:
                return {"items": [{"link": link} for link in links]}
            rows = [dict(product, post=i) for i in range(2)]
            rows.append(dict(product, post=999))
            return {"candidates": [{"finishReason": "STOP", "content": {
                "parts": [{"text": json.dumps(rows)}]}}]}

        with tempfile.TemporaryDirectory() as tmp, patch.object(f, "DATA", Path(tmp)), patch.dict(f.os.environ, SEARCH_PROVIDER="google"), \
                patch.object(f, "request_json", side_effect=api) as mock, \
                patch.dict(f.os.environ, dict.fromkeys(
                    ["GOOGLE_API_KEY", "GOOGLE_CSE_ID", "GEMINI_API_KEY"], "mock")):
            path = f.DATA / "items.json"
            path.write_text(json.dumps(old))
            f.main()
            self.assertEqual(mock.call_count, 2 * len(f.GROUPS) + 1)
            first, = json.loads(path.read_text())
            self.assertEqual(first["mention_count"], 2)
            self.assertEqual(first["platforms"], ["Instagram", "Threads"])
            product["item_name"] = product["item_name"].replace(" ", "－")
            links[:] = ["https://instagram.com/reel/Y/", "https://instagram.com/p/Z"]
            f.main()
            second, = json.loads(path.read_text())
            self.assertEqual(first["id"], second["id"])
            self.assertEqual(second["mention_count"], 3)
            self.assertEqual(json.loads((f.DATA / "meta.json").read_text())["total_posts"], 3)
            updated, = f.merge([second], [(product, links[1])], "2030-01-01")
            self.assertEqual(updated["last_seen"], "2030-01-01")
            self.assertEqual(updated["first_seen"], first["first_seen"])
            self.assertEqual(updated["mention_count"], 3)


class FreeSearch(unittest.TestCase):
    def test_public_results(self):
        from public_search import Results
        page = Results()
        page.feed('<div><h3><a href="https://www.instagram.com/p/abc/?x=1">北海道</a></h3>'
                  '<p>' + '北海道推薦商品' * 10 + '</p></div>')
        rows = list(page.results())
        with patch.dict(f.os.environ, SEARCH_PROVIDER=""), patch.object(f, "lookup", return_value=rows), patch.object(f.time, "sleep"):
            post, = f.search()
            self.assertEqual(post[0], "https://www.instagram.com/p/abc/")
            self.assertIn("推薦商品", post[2])

    def test_empty(self):
        with patch.dict(f.os.environ, SEARCH_PROVIDER=""), patch.object(f, "lookup", return_value=[]), patch.object(f.time, "sleep"):
            with self.assertRaises(RuntimeError):
                f.search()
