import unittest
from previews import Preview, POST, image_url


class Images(unittest.TestCase):
    def test_public_only(self):
        self.assertFalse(POST.fullmatch("https://instagram.com.example.org/p/abc/"))
        self.assertFalse(image_url("https://cdn.fbcdn.net.example.org/image"))
        self.assertFalse(image_url("https://a.cdninstagram.com/v/t51.2885-19/avatar.jpg"))
        page = Preview()
        page.feed('<meta property="og:image" content="https://a.fbcdn.net/a.jpg?a=1&amp;b=2">'
                  '<meta name="twitter:image" content="https://a.fbcdn.net/a.jpg?a=1&amp;b=2">')
        self.assertEqual(page.photos, ["https://a.fbcdn.net/a.jpg?a=1&b=2"])
