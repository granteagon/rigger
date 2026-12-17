"""Exercise the local origin without relying on a network service or JS."""
from functools import partial
from html.parser import HTMLParser
from http.client import HTTPConnection
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
import runpy
import tempfile
import threading
import unittest
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree

SITE = runpy.run_path(str(Path(__file__).resolve().parents[1] / "site/build.py"))
BASE = SITE["BASE"]


class Document(HTMLParser):
    def __init__(self, body):
        super().__init__()
        self.tags = []
        self.feed(body)

    def handle_starttag(self, name, attributes):
        self.tags.append((name, dict(attributes)))

    def find(self, tag, **match):
        return [attrs for name, attrs in self.tags
                if name == tag and all(attrs.get(k) == v for k, v in match.items())]


class Handler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".txt": "text/plain; charset=utf-8"}

    def log_message(self, *args):
        pass


class SiteTest(unittest.TestCase):
    def test_preview_is_excluded_and_clean_build_required(self):
        with tempfile.TemporaryDirectory() as tmp:
            origin = Path(tmp)
            SITE["build"](origin)
            self.assertFalse((origin / "llms.txt").exists())
            pages = list(origin.rglob("index.html"))
            self.assertEqual(len(pages), 9)
            for page in pages:
                self.assertIn('content="noindex,nofollow"', page.read_text())
            with self.assertRaises(ValueError):
                SITE["build"](origin, public=True)

    def test_public_candidate_and_root_guide(self):
        with tempfile.TemporaryDirectory() as tmp:
            origin = Path(tmp)
            SITE["build"](origin, public=True)
            with ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=tmp)) as server:
                threading.Thread(target=server.serve_forever, daemon=True).start()
                try:
                    self.check_origin(server, origin)
                finally:
                    server.shutdown()

    def check_origin(self, server, origin):
        def get(route):
            client = HTTPConnection(*server.server_address, timeout=5)
            try:
                client.request("GET", route, headers={"Host": urlsplit(BASE).netloc})
                response = client.getresponse()
                self.assertEqual(response.status, 200, route)
                self.assertIsNone(response.getheader("X-Robots-Tag"))
                return response.getheader("Content-Type"), response.read().decode("utf-8")
            finally:
                client.close()

        media, guide = get("/llms.txt")
        self.assertEqual(media, "text/plain; charset=utf-8")
        self.assertTrue(guide.startswith("# Rigger\n\n> Rigger is an agent skill"))
        urls = re.findall(r'\]\(([^)]+)\)', guide)
        self.assertEqual(urls, [BASE + route for route in ("", "guide/", "examples/garden/", "examples/shop/")])
        self.assertIn("4 °C", guide)
        self.assertFalse((origin / "rigger/llms.txt").exists())
        pages = {}
        for file in origin.rglob("index.html"):
            route = "/" + file.parent.relative_to(origin).as_posix() + "/"
            media, html = get(route)
            self.assertTrue(media.startswith("text/html"))
            doc = pages[route] = Document(html)
            self.assertEqual(len(doc.find("h1")), 1)
            self.assertEqual(len(doc.find("title")), 1)
            self.assertTrue(doc.find("meta", name="description")[0]["content"])
            self.assertEqual(doc.find("link", rel="canonical")[0]["href"], urljoin(BASE, route))
            self.assertTrue(doc.find("meta", name="robots", content="index,follow"))
            self.assertTrue(doc.find("meta", name="viewport"))
            self.assertTrue(all("alt" in img for img in doc.find("img")))
            if "/examples/" in route:
                self.assertEqual(len(doc.find("dt")), 5)
                self.assertIn("Approved feedback", html)
                self.assertIn("Your call", html)
            if route == "/rigger/":
                self.assertIn("4 to 6 out of 6", html)
                self.assertIn("Run the garden example offline", html)
            if route.endswith("/garden/"):
                self.assertIn("4 °C", html)
        self.assertTrue(all(urlsplit(url).path in pages for url in urls))
        assets = set()
        for route, doc in pages.items():
            for tag, attrs in doc.tags:
                target = attrs.get("src") or attrs.get("href")
                if not target or attrs.get("rel") == "canonical":
                    continue
                if target.startswith("https://github.com/granteagon/rigger"):
                    continue
                url = urlsplit(urljoin(urljoin(BASE, route), target))
                self.assertEqual(url.netloc, urlsplit(BASE).netloc)
                self.assertTrue(url.path.startswith("/rigger/"))
                if tag == "a":
                    self.assertIn(url.path, pages)
                    if url.fragment:
                        self.assertTrue(any(a.get("id") == url.fragment for _, a in pages[url.path].tags))
                else:
                    assets.add(url.path)
        for asset in assets:
            media, data = get(asset)
            self.assertTrue(data)
            if asset.endswith(".svg"):
                self.assertTrue(media.startswith("image/svg+xml"))
                ElementTree.fromstring(data)
