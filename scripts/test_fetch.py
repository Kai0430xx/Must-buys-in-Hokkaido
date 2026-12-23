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


class Specialties(unittest.TestCase):
    def test_aliases_and_evidence(self):
        for name in ("北海道神宮の梅酒", "神宫 梅酒", "神宮梅酒"):
            self.assertEqual(f.normalize(name), "北海道神宮梅酒")
        self.assertNotEqual(f.normalize("小樽梅酒"), f.normalize("神宮梅酒"))
        self.assertTrue(f.shrine_wine("#北海道神宮 の梅酒"))
        self.assertFalse(f.shrine_wine("北海道神宮賞梅"))
        self.assertFalse(f.shrine_wine("伊勢神宮の梅酒"))

    def test_short_and_duplicate_snippets(self):
        link = "https://www.instagram.com/p/abc/"
        def results(site, keyword):
            if keyword == "北海道神宮 梅酒":
                return [(link, "北海道神宮の梅酒", ""), (link + "?x=2", "北海道神宮の梅酒", "飲みやすい"),
                        ("https://threads.com/@a/post/a1", "北海道神宮梅酒好喝", "")]
            return []
        with patch.dict(f.os.environ, SEARCH_PROVIDER="", SPECIALTIES_ONLY="true"), \
                patch.object(f, "lookup", side_effect=results), patch.object(f.time, "sleep"):
            posts = f.search()
            self.assertEqual(len(posts), 2)
            self.assertEqual(posts[0][2], "飲みやすい")

    def test_local_clues_without_region(self):
        self.assertTrue(f.shrine_wine("判官さま好吃，神宮梅酒也值得帶回家"))
        self.assertFalse(f.shrine_wine("神宮梅酒"))
        self.assertFalse(f.shrine_wine("札幌出發去伊勢神宮喝梅酒"))
        self.assertIn("札幌", f.local_context("狸小路必吃"))
        self.assertIn("北海道伴手禮", f.local_context("白い恋人が大好き"))
        self.assertEqual(f.local_context("梅酒很好喝"), [])


class CatalogMerge(unittest.TestCase):
    def test_series_history_and_replay(self):
        link = "https://www.instagram.com/p/xyz/"
        def record(name):
            return dict(item_name=name, category="伴手禮", buy_location="十勝", reason="美味")
        a = dict(record("三方六的小割奶油蘇格蘭口味"), id="a", source_links=[link],
                 first_seen="2025-01-02", last_seen="2025-01-04")
        b = dict(a, item_name="柳月三方六巧克力口味", id="b", previous_ids=["c"],
                 first_seen="2025-01-01", last_seen="2025-01-03")
        item, = f.merge([a, b], [], None)
        self.assertEqual(item["variants"], ["小割奶油蘇格蘭", "巧克力"])
        self.assertEqual(item["previous_ids"], ["b", "c"])
        self.assertEqual((item["first_seen"], item["last_seen"]), ("2025-01-01", "2025-01-04"))
        self.assertEqual(item["mention_count"], 1)
        self.assertEqual(f.merge([item], [], None), [item])
        name = "十勝卡門貝爾起司仙貝捲"
        rows = [(record("北海道"+name), link), (record(name), "https://instagram.com/reel/xyz/")]
        single, = f.merge([], rows, "2025-01-02")
        self.assertEqual(single["mention_count"], 1)
        rows.append((record(name), "https://threads.com/@a/post/abcd"))
        again, = f.merge([single], rows, "2025-01-05")
        self.assertEqual(again["mention_count"], 2)
        self.assertEqual(again["id"], single["id"])
        self.assertEqual(again["platforms"], ["Instagram", "Threads"])

    def test_distinct_products_in_one_post(self):
        rows = [(dict(item_name=name, category="伴手禮", buy_location="機場", reason="推薦"),
                 "https://instagram.com/p/abc/") for name in ["SNOWS 雪之球 黑", "SNOWS 雪花夾心餅乾"]]
        self.assertEqual(len(f.merge([], rows, "2025-01-01")), 2)
