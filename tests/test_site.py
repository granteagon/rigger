"""Exercise the local origin without relying on a network service or JS."""
from functools import partial
from html import unescape
from html.parser import HTMLParser
from http.client import HTTPConnection
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import re
import struct
import subprocess
import sys
import runpy
import tempfile
import threading
import unittest
from unittest.mock import patch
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
            self.assertEqual(len(pages), 21)
            for page in pages:
                self.assertIn('content="noindex,nofollow"', page.read_text())
            with self.assertRaises(ValueError):
                SITE["build"](origin, public=True)

    def test_launch_recall_in_disposable_workspace(self):
        result = subprocess.check_output(
            [sys.executable, "-I", "-B", SITE["HERE"] / "replay.py"], text=True)
        self.assertEqual(result.splitlines(), [
            "Before approval: none",
            "Revision 1 (approved): checkout, page, ad, design, reply",
            "Revision 2 (revoked): none",
            "Recheck after revocation: reply only"])

    def test_readme_quickstart_matches_guide(self):
        readme = (SITE["ROOT"] / "README.md").read_text()
        recipes = re.findall(r"```(?:sh|text)\n(.+?)\n```", readme, re.S)
        for route in ("", "guide/", "#examples"):
            self.assertIn(f"]({BASE}{route})", readme)
        self.assertTrue(recipes[0].startswith("npx skills add "))
        self.assertEqual(recipes[1], SITE["PROMPT"])
        self.assertLess(readme.index(recipes[1]), readme.index("## What’s a factory?"))

    def test_stories_keep_their_own_shape_and_escape_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            examples = root / "examples"
            examples.mkdir()
            (examples / "note.md").write_text("Evidence")
            intro = "## Shop\n\n![A shirt](shop.svg)\n\n**Concept** · [Read](note.md)\n\n"
            story = ("### One <two> & three\n\nA question\n\n> $rigger Check <this> & that"
                     "\n\n#### Inside Rigger\n\n- **A → B** See <data>"
                     "\n\n#### Sample <list>\n\n- **<script>** Test & verify\n\nA <script>draft</script>")
            source = examples / "README.md"
            with patch.dict(SITE["workflows"].__globals__, ROOT=root, EXAMPLES=examples):
                for extra in ("", "\n\nOne more paragraph."):
                    source.write_text("Intro\n" + intro + story + extra)
                    row, = SITE["workflows"]()
                    self.assertEqual(row[4], "One &lt;two&gt; &amp; three")
                    self.assertIn("&lt;script&gt;", row[6])
                    self.assertIn("$rigger Check &lt;this&gt; &amp; that", row[9])
                    self.assertNotIn("<script>", row[6])
                    self.assertIn("Sample &lt;list&gt;", row[6])
                    self.assertIn("See &lt;data&gt;", row[6])
                    self.assertEqual("One more paragraph." in row[6], bool(extra))
                for token in ("> $rigger ", "#### Inside Rigger", "- **A → B** ", "#### Sample "):
                    source.write_text("Intro\n" + intro + story.replace(token, "bad"))
                    with self.assertRaises(ValueError):
                        list(SITE["workflows"]())
                source.write_text("Intro\n" + intro + "### Empty\n\nNo body")
                with self.assertRaises(ValueError):
                    list(SITE["workflows"]())

    def test_marketing_quickstart(self):
        with tempfile.TemporaryDirectory() as home:
            script = SITE["ROOT"] / "skills/rigger/scripts/examples.py"
            data = subprocess.check_output([sys.executable, "-I", "-B", script, "marketing"],
                                           env={"HOME": home}, cwd=home)
            demo, = json.loads(data)
            self.assertEqual(demo["first"]["draft"], ["Workshop invitation"])
            self.assertEqual(demo["first"]["held"], ["Product update"])
            self.assertIn("3 qualified replies", demo["later"]["hold_reasons"]["Product update"])
            self.assertFalse(demo["action_authorized"])
            self.assertEqual(list(Path(home).iterdir()), [])

    def test_pages_candidate_contains_only_the_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            origin = Path(tmp)
            SITE["build"](origin, public=True)
            self.assertEqual(list(origin.iterdir()), [origin / "rigger"])
            self.assertFalse(list(origin.rglob("llms.txt")))
            self.assertTrue((origin / "rigger/.nojekyll").is_file())
            self.assertIn('content="index,follow"', (origin / "rigger/index.html").read_text())

    def test_public_candidate_and_optional_root_guide(self):
        with tempfile.TemporaryDirectory() as tmp:
            origin = Path(tmp)
            SITE["build"](origin, public=True, account_guide=True)
            with ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=tmp)) as server:
                threading.Thread(target=server.serve_forever, daemon=True).start()
                try:
                    self.check_origin(server, origin)
                finally:
                    server.shutdown()

    def test_missing_card_blocks_publication(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out / "social").mkdir()
            with self.assertRaises(FileNotFoundError):
                SITE["social_tags"](out, "guide/missing/", "Missing", "Test", True, "Missing card")

    def check_social_card(self, html, doc, route, images, get):
        def meta(key):
            attr = "property" if key.startswith("og:") else "name"
            tag, = doc.find("meta", **{attr: key})
            return tag["content"]

        self.assertEqual(meta("og:type"), "website")
        self.assertEqual(meta("og:site_name"), "Rigger")
        self.assertEqual(meta("og:url"), urljoin(BASE, route))
        self.assertEqual(meta("twitter:card"), "summary_large_image")
        title = unescape(re.search(r"<title>(.*?)</title>", html)[1])
        description = doc.find("meta", name="description")[0]["content"]
        for prefix in ("og:", "twitter:"):
            self.assertEqual(meta(prefix + "title"), title)
            self.assertEqual(meta(prefix + "description"), description)
            self.assertIn("Rigger", meta(prefix + "image:alt"))
        self.assertEqual(meta("og:image:alt"), meta("twitter:image:alt"))
        self.assertIn(title.split(" · ")[0], meta("og:image:alt"))
        image = meta("og:image")
        self.assertEqual(image, meta("twitter:image"))
        self.assertTrue(image.startswith(BASE + "social/") and image.endswith(".png"))
        self.assertIn(f'property="og:image" content="{image}"', html.split("</head>")[0])
        media, png = get(urlsplit(image).path, binary=True)
        self.assertEqual(media, "image/png")
        self.assertEqual(media, meta("og:image:type"))
        self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
        size = struct.unpack(">II", png[16:24])
        self.assertEqual(size, (1200, 630))
        self.assertEqual(size, (int(meta("og:image:width")), int(meta("og:image:height"))))
        self.assertNotIn(png, images)
        images.add(png)

    def check_origin(self, server, origin):
        def get(route, *, binary=False):
            client = HTTPConnection(*server.server_address, timeout=5)
            try:
                client.request("GET", route, headers={"Host": urlsplit(BASE).netloc})
                response = client.getresponse()
                self.assertEqual(response.status, 200, route)
                self.assertIsNone(response.getheader("X-Robots-Tag"))
                body = response.read()
                return response.getheader("Content-Type"), body if binary else body.decode("utf-8")
            finally:
                client.close()

        media, guide = get("/llms.txt")
        self.assertEqual(media, "text/plain; charset=utf-8")
        self.assertTrue(guide.startswith("# Grant Eagon’s projects\n\n> Public documentation for Rigger"))
        self.assertIn("Rigger is an agent skill", guide)
        urls = re.findall(r'\]\(([^)]+)\)', guide)
        self.assertEqual(urls[-1], "https://granteagon.github.io/what-a-loser-support/")
        self.assertEqual(urls[:-1], [BASE + route for route in (
            "", "guide/", "guide/assistants/", "guide/learning/", "guide/disciplines/", "guide/memory/",
            "guide/skills/", "guide/blueprints/", "guide/ecosystem/", "guide/operations/",
            "examples/garden/", "examples/shop/")])
        self.assertIn("4 °C", guide)
        self.assertFalse((origin / "rigger/llms.txt").exists())
        pages = {}
        images = set()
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
            self.check_social_card(html, doc, route, images, get)
            self.assertTrue(all("alt" in img for img in doc.find("img")))
            if "/examples/" in route:
                self.assertIn('class="story-copy"', html)
                self.assertNotIn("?", re.search("<h1>(.*?)</h1>", html)[1])
                prompt, = re.findall(r"<code>(.*?)</code>", html)
                self.assertTrue(prompt.startswith("$rigger "))
                self.assertEqual(len(doc.find("button")), 1)
                self.assertLess(html.index(prompt), html.index("<h2>Inside Rigger"))
                self.assertLess(html.index("<h2>Inside Rigger"), html.index("<h2>Sample "))
                steps, result = re.findall(r"<dl>(.*?)</dl>", html, re.S)
                self.assertGreaterEqual(steps.count(" → "), 2)
                self.assertGreaterEqual(result.count("<dt>"), 2)
                expected = {"printer": "Try 2.2 mm", "lab": "1.6 seconds per swing",
                            "house": "Check the laundry room", "network": "wired stream continued",
                            "shop": "12 plain shirts", "garden": "West bed · Check now",
                            "components": "B and E", "brand": "We opened as Juniper Lane",
                            "maintenance": "Worker · B", "social": "Instagram", "search": "Wednesday"}
                slug = route.split("/")[-2]
                self.assertIn(expected[slug], result)
                if slug in ("printer", "lab", "network", "house"):
                    self.assertIn("Next time,", html.split("</dl></section>")[1])
                    self.assertIn("fictional data", html)
                    self.assertIn(" / Concept", html)
                self.assertRegex(html, r"/ (Replay|Concept)</p>")
                self.assertIn('class="caption"', html)
                evidence = re.search(r'<p class="caption">[^<]+<a href="([^"]+)"', html)[1]
                self.assertTrue(evidence.startswith(SITE["STABLE"]))
            if route == "/rigger/":
                headline = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S)[1]
                self.assertEqual(re.sub("<[^>]+>", "", headline), "Rigger turns AI skills into workflows that learn.")
                self.assertTrue(doc.find("a", href="#teams"))
                self.assertTrue(doc.find("a", href="#launch"))
                self.assertTrue(doc.find("a", href="guide/skills/#reuse"))
                briefs = re.findall(r'<details name="brief"[^>]*>(.*?)</details>', html, re.S)
                self.assertEqual(len(briefs), 4)
                for brief, role, source, limit in zip(
                        briefs, ("Review a price change", "Check a component", "Prepare a video", "Plan fulfillment"),
                        ("Stripe", "Chromatic", "YouTube", "24 boxes"),
                        ("Change nothing", "Don’t merge anything", "Don’t publish", "Don’t place an order")):
                    self.assertIn(f"<summary>{role}</summary>", brief)
                    prompt, = re.findall(r"<code>(.*?)</code>", brief)
                    self.assertTrue(prompt.startswith("$rigger "))
                    self.assertIn(source, prompt)
                    self.assertIn(limit, prompt)
                    self.assertEqual(len(Document(brief).find("button")), 1)
                pricing = re.search(r"<code>(.*?)</code>", briefs[0])[1]
                readme = (SITE["ROOT"] / "README.md").read_text()
                self.assertIn(pricing, readme)
                intro = ("Rigger is a skill for your AI assistant. Connect your tools and reference material, "
                         "then turn the corrections you approve into checks your whole team can reuse.")
                self.assertIn(intro, html)
                self.assertIn(intro, readme)
                self.assertIn("You can also use Rigger for…", html)
                cards = doc.find("a", **{"class": "card"})
                self.assertEqual(len(cards), 11)
                self.assertEqual([c["href"] for c in cards[:5]], [
                    f"examples/{name}/" for name in ("printer", "garden", "lab", "network", "house")])
                for slug, title, _, _, heading, *_ in SITE["workflows"]():
                    self.assertIn("examples/workflows/" + slug + ".svg", readme)
                    self.assertIn("README.md#" + title.lower().replace(" ", "-"), readme)
                    self.assertIn(heading, readme)
                self.assertLess(html.index("Layered factories"), html.index('id="teams"'))
                self.assertIn("same review skill", html)
                self.assertIn("Layered factories and shared memory", readme)
                self.assertIn("budget review never receives", readme)
                self.assertLess(len(html.split('<aside class="built">')[1].split('</aside>')[0].split()), 60)
                layout = json.loads(get("/rigger/launch.json")[1])
                for name, article in re.findall(r'<article id="(.*?)">(.*?)</article>', html, re.S):
                    workflow = layout["workflows"][name]
                    self.assertEqual(workflow["specialists"], ["claims"])
                    factory = layout["factories"][workflow["factory"]]
                    self.assertIn(factory["discipline"].title() + " discipline", article)
                    self.assertIn("factory</small>", article)
                self.assertIn("What’s a factory?", html)
                self.assertEqual(len(doc.find("svg", **{"aria-hidden": "true"})), 3)
                self.assertIn("Stripe still charges $19", html)
                self.assertIn("Hold the launch", html)
                self.assertIn("Fulfill orders more reliably", html)
                self.assertLess(html.index("reference guide"), html.index("npx skills add"))
                self.assertLess(readme.index("read-only database"), readme.index("npx skills add"))
                self.assertIn("Share a lesson with your team", readme)
                self.assertTrue(doc.find("a", href="guide/assistants/"))
                self.assertIn("Run the marketing example offline", html)
                self.assertLess(html.index("learning loop"), html.index("Field guide"))
                self.assertEqual([a["id"] for a in doc.find("article")],
                                 ["checkout", "page", "ad", "design", "reply"])
                self.assertEqual(len(doc.find("del")), 5)
                self.assertEqual(len(doc.find("strong")), 5)
            if "/guide/" in route:
                self.assertEqual(len(doc.find("a", **{"aria-current": "page"})), 1)
                self.assertTrue(doc.find("button"))
                self.assertNotRegex(html, r"\{\{|href=\"@|<pre>")
                self.assertIn("v1.0.0", html)
            if route == "/rigger/guide/":
                self.assertLess(html.index("npx skills add"), html.index(SITE["PROMPT"]))
                self.assertIn("three replies", html)
            if route == "/rigger/guide/assistants/":
                for command in ("$rigger version", "/rigger version", "zip -r rigger.zip rigger"):
                    self.assertIn(f"<code>{command}</code>", html)
                self.assertIn("If the assistant can’t run", html)
                self.assertIn("ChatGPT", html)
                self.assertIn("Claude Code", html)
            if route == "/rigger/guide/disciplines/":
                self.assertIn("How do skills share memories?", html)
                self.assertIn("no access to the support conversation", html)
                self.assertTrue(doc.find("a", href="../../#launch"))
            if route == "/rigger/guide/memory/":
                self.assertIn("$rigger share", html)
                self.assertIn("when they pull", html)
                self.assertIn("private workspace decision stays local", html)
            if route == "/rigger/guide/skills/":
                self.assertIn("price should stay unverified", html)
                self.assertIn("Show the skill used", html)
                self.assertTrue(doc.find("a", href="../../#teams"))
            if route.endswith("/garden/"):
                self.assertIn("at or below 4 °C", html)
        self.assertEqual(len(images), len(pages))
        self.assertTrue(all(urlsplit(url).path in pages for url in urls[:-1]))
        assets = set()
        for route, doc in pages.items():
            for tag, attrs in doc.tags:
                target = attrs.get("src") or attrs.get("href")
                if not target or attrs.get("rel") == "canonical":
                    continue
                if target.startswith("https://github.com/granteagon/rigger"):
                    continue
                url = urlsplit(urljoin(urljoin(BASE, route), target))
                if url.netloc in {"learn.chatgpt.com", "help.openai.com", "code.claude.com", "support.claude.com"}:
                    self.assertEqual(url.scheme, "https")
                    self.assertEqual(tag, "a")
                    continue
                self.assertEqual(url.netloc, urlsplit(BASE).netloc)
                self.assertTrue(url.path.startswith("/rigger/"))
                if tag == "a":
                    if url.path == "/rigger/launch.json":
                        layout = json.loads(get(url.path)[1])
                        self.assertEqual(layout["workflows"]["ad"]["specialists"], ["claims"])
                        continue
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
