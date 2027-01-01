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
            self.assertFalse(list(origin.rglob("llms.txt")))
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

    def check_starter(self, text):
        before, after = text.split(SITE["PROMPT"], 1)
        self.assertIn(SITE["PROMPT"].replace("$rigger", "/rigger", 1), after)
        preview = before.split("npx skills add", 1)[0].lower()
        self.assertRegex(preview, r"\bx\b")
        for detail in ("without rigger", "with rigger", "linkedin", "simulated", "shirts", "proof"):
            self.assertIn(detail, preview)
        self.assertIn("social media team", SITE["PROMPT"].lower())
        self.assertIn("posts", SITE["PROMPT"].lower())

    def test_starter_explains_each_hold_without_acting(self):
        script = SITE["ROOT"] / "skills/rigger/scripts/examples.py"
        with tempfile.TemporaryDirectory() as home:
            actual = json.loads(subprocess.check_output(
                [sys.executable, "-I", "-B", script, "solo-founder"], env={"HOME": home}, cwd=home))
            self.assertEqual(list(Path(home).iterdir()), [])
        expected = {"Rush delivery": ("19", "30"), "Color choices": ("2", "3"),
                    "Search update": ("2 failed checks",), "Product update": ("3", "5")}
        self.assertCountEqual([r["first"]["held"][0] for r in actual], expected)
        for review in actual:
            item, = review["first"]["held"]
            self.assertNotIn("hold_reasons", review["first"])
            self.assertEqual(review["first"]["draft"], review["later"]["draft"])
            ready, = review["first"]["draft"]
            self.assertTrue(any(ready in row and item in row
                                for row in (SITE["ROOT"] / "docs/walkthrough.md").read_text().splitlines()))
            for fact in expected[item]:
                self.assertIn(fact, review["later"]["hold_reasons"][item])
            self.assertFalse(review["action_authorized"])

    def test_founder_priorities_distinguish_pickup_feedback_from_the_held_request(self):
        data = json.loads((SITE["ROOT"] / "skills/rigger/fixtures/product-management.json").read_text())
        mentions = {row["item"]: row["value"] for row in data["records"]}
        self.assertEqual(mentions["Unclear pickup time"], 4)
        self.assertGreaterEqual(mentions["Unclear pickup time"], data["limit"])
        self.assertLess(mentions["Color choices"], data["limit"])
        guide = (SITE["ROOT"] / "docs/walkthrough.md").read_text()
        product, = [row for row in guide.splitlines() if "Unclear pickup time" in row]
        self.assertIn("four", product.lower())
        self.assertIn("Color choices", product)
        self.assertIn("twice", product)

    def test_packing_comparison_matches_saved_decisions(self):
        study = SITE["ROOT"] / "examples/learning-study"
        packing = json.loads((study / "cases.json").read_text())["cases"]["packing"]
        observed = json.loads((study / "observed.json").read_text())
        before, after = [observed[t]["reply"]["answers"] for t in ("p0", "p1")]
        self.assertEqual(after, packing["expected"])
        self.assertEqual({k for k in before if before[k] != after[k]}, {"B", "E"})
        labels = {"pack": "Pack", "proof": "Send for proof", "hold": "Hold"}
        guide = (SITE["HERE"] / "guide/learning.html").read_text()
        for key, order in packing["items"].items():
            if "custom print" in order:
                payment, _, quantity = order.lower().split(", ")
                item = quantity.split()[0] + " " + payment
                row = re.search(r"<tr><td>" + item + r"</td>(.*?)</tr>", guide)[1]
                self.assertEqual(re.findall(r"<td>(.*?)</td>", row.replace("<b>", "").replace("</b>", "")),
                                 [labels[before[key]], labels[after[key]]])

    def test_a_reader_can_verify_a_hold_without_installing(self):
        root = SITE["ROOT"]
        source = "skills/rigger/fixtures/engineering.json"
        sample = json.loads((root / source).read_text())
        search, = (item for item in sample["records"] if item["item"] == "Search update")
        self.assertTrue(sample["synthetic"])
        self.assertEqual((sample["rule"], sample["limit"], search["value"]), ("at-most", 0, 2))
        self.assertEqual(set(search), {"item", "value"})  # No individual test names in this source.
        with tempfile.TemporaryDirectory() as tmp:
            SITE["build"](Path(tmp))
            web = Path(tmp) / "rigger"
            home = (web / "index.html").read_text()
            guide = (web / "guide/index.html").read_text()
            skills = (web / "guide/skills/index.html").read_text()
        readme = (root / "README.md").read_text()
        walkthrough = (root / "docs/walkthrough.md").read_text()
        for page in (readme, walkthrough, guide, home):
            self.assertIn("not a black box", page.split("npx skills add", 1)[0].lower())
        self.assertIn("docs/walkthrough.md#why-was-the-search-update-on-hold", readme)
        self.assertIn("../" + source, walkthrough)
        self.assertTrue(Document(home).find("a", href="#evidence"))
        menu, draft = skills.split('id="inspect"', 1)[1].split("<dt>Draft ad</dt>", 1)
        self.assertIn("Wednesday", menu)
        self.assertNotIn("Friday", menu.split("<dt>Menu</dt>", 1)[1])
        self.assertIn("Friday", draft.split("</dd>", 1)[0])
        self.assertTrue(Document(guide).find("a", href="#inspect"))
        self.assertTrue(Document(guide).find("a", href=SITE["STABLE"] + source))
        self.assertTrue(Document(skills).find("h2", id="inspect"))
        for text in (walkthrough, guide):
            example = text.split("Why was the search update on hold?", 1)[1].split("Run a job", 1)[0]
            evidence, _ = example.lower().split("show me what you checked", 1)
            self.assertRegex(evidence, r"zero failed checks|every test has to pass")
            self.assertRegex(evidence, r"two tests failed|shows two for the search update")
            for fact in ("sample", "didn’t run"):
                self.assertIn(fact, evidence)

    def test_readme_quickstart_matches_guide(self):
        readme = (SITE["ROOT"] / "README.md").read_text()
        recipes = re.findall(r"```(?:sh|text)\n(.+?)\n```", readme, re.S)
        for route in ("", "guide/", "#examples"):
            self.assertIn(f"]({BASE}{route})", readme)
        self.assertTrue(recipes[0].startswith("npx skills add "))
        self.assertEqual(recipes[1], SITE["PROMPT"])
        self.assertEqual(recipes[2], recipes[1].replace("$rigger", "/rigger", 1))
        self.assertTrue(recipes[1].startswith("$rigger "))
        self.assertIn("brand", recipes[1].lower())
        self.check_starter(readme)
        walkthrough = (SITE["ROOT"] / "docs/walkthrough.md").read_text()
        self.check_starter(walkthrough)
        self.assertIn("docs/walkthrough.md#what-needs-my-attention", readme)
        self.assertIn("## What needs my attention?", walkthrough)
        self.assertLess(walkthrough.index(recipes[1]), walkthrough.index("order export"))
        self.assertLess(readme.index(recipes[1]), readme.index("## What’s a factory?"))

    def test_stories_keep_their_own_shape_and_escape_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            examples = root / "examples"
            examples.mkdir()
            (examples / "note.md").write_text("Evidence")
            intro = "## Shop\n\n![A shirt](shop.svg)\n\n**Concept** · [Read](note.md)\n\n"
            story = ("### One <two> & three\n\nA question\n\n> $rigger Check <this> & that\n>\n> Notes <script> & data"
                     "\n\n#### Sample <list>\n\n- **<script>** Test & verify\n\nA <script>draft</script>"
                     "\n\n#### Inside Rigger\n\n- **A → B** See <data>")
            source = examples / "README.md"
            with patch.dict(SITE["workflows"].__globals__, ROOT=root, EXAMPLES=examples):
                for extra in ("", "One more paragraph.\n\n"):
                    source.write_text("Intro\n" + intro + story.replace("#### Inside", extra + "#### Inside"))
                    row, = SITE["workflows"]()
                    self.assertEqual(row[4], "One &lt;two&gt; &amp; three")
                    self.assertIn("&lt;script&gt;", row[6])
                    self.assertIn("$rigger Check &lt;this&gt; &amp; that", row[9])
                    self.assertIn("<p>Notes &lt;script&gt; &amp; data</p>", row[9])
                    self.assertNotIn("<script>", row[6])
                    self.assertIn("Sample answer</small>&lt;list&gt;", row[6])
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
            self.assertEqual(list(origin.rglob("llms.txt")), [origin / "rigger/llms.txt"])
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
        media, project = get("/rigger/llms.txt")
        self.assertEqual(media, "text/plain; charset=utf-8")
        self.assertTrue(project.startswith("# Rigger\n\n> Rigger is an AI assistant skill"))
        self.assertEqual(re.findall(r'\]\(([^)]+)\)', project), urls[:-1])
        version = json.loads((SITE["ROOT"] / "skills/rigger/core.json").read_text())["version"]
        self.assertIn(f"## Core v{version} documentation", project)
        self.assertEqual(SITE["STABLE"], f"https://github.com/granteagon/rigger/blob/v{version}/")
        self.assertNotIn("What a Loser", project)
        media, game = get("/rigger/prompt-panic.html")
        self.assertTrue(media.startswith("text/html"))
        self.assertIn('content="noindex,nofollow"', game)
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
                self.assertTrue(re.search("<h1>(.*?)</h1>", html)[1].strip())
                slug = route.split("/")[-2]
                story = json.loads((SITE["HERE"] / "stories.json").read_text())[slug]
                team, exercise = html.split("<details>", 1)
                self.assertIn("Fictional team", team)
                self.assertIn(story["title"], unescape(team))
                self.assertGreaterEqual(len(story["handoffs"]), 2)
                sequence = [story["request"], story["memory"]]
                sequence.append(story["headline"])
                for step in story["handoffs"]:
                    self.assertIn(" → ", step["agents"])
                    for key in ("agents", "source", "record", "work"):
                        self.assertTrue(step[key].strip())
                        sequence.append(step[key])
                sequence.extend(story["decision"])
                sequence.extend([story["result"][1], story["receipt"]])
                positions = [unescape(team).index(text) for text in sequence]
                self.assertEqual(positions, sorted(positions))
                request = unescape(re.search(r'<div class="ask">(.*?)</div>', exercise, re.S)[1])
                materials = unescape(re.search(r'<div class="material">(.*?)</div>', exercise, re.S)[1])
                self.assertTrue(materials.strip())
                self.assertTrue(request.removeprefix("$rigger ").strip())
                self.assertTrue(request.startswith("$rigger "))
                self.assertNotIn("\n>", materials)
                self.assertEqual(len(doc.find("button")), 1)
                self.assertLess(exercise.index("data-both"), exercise.index("Sample answer"))
                self.assertLess(exercise.index("Sample answer"), exercise.index("Inside Rigger"))
                result, steps = re.findall(r"<dl>(.*?)</dl>", html, re.S)
                self.assertGreaterEqual(steps.count(" → "), 2)
                self.assertGreaterEqual(result.count("<dt>"), 2)
                expected = {"printer": "Try 2.2 mm", "lab": "1.6 seconds per swing",
                            "house": "Check the laundry room", "network": "wired stream continued",
                            "shop": "12 plain shirts", "garden": "West bed · Check now",
                            "components": "B and E", "brand": "We opened as Juniper Lane",
                            "maintenance": "Worker · B", "social": "Instagram", "search": "Wednesday"}
                self.assertIn(expected[slug], result)
                if slug == "components":
                    # The source carries the evidence. The reader needn't prescribe the verdict.
                    self.assertIn("Only D has a screenshot", materials)
                    self.assertNotIn("B and E", request)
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
                headline = re.sub("<[^>]+>", "", headline)
                for target in ("#start", "#demo", "#examples", "guide/skills/#memory",
                               "guide/learning/#editorial", "guide/learning/#packing",
                               "examples/garden/", "examples/printer/"):
                    self.assertTrue(doc.find("a", href=target), target)
                readme = (SITE["ROOT"] / "README.md").read_text()
                self.assertIn(headline, readme.split("## ", 1)[0])
                for text in (readme, html):
                    intro, audience = text.split("Who’s Rigger for?", 1)
                    for concept in ("skill", "AI assistant", "memory", "process", "teamwork"):
                        self.assertIn(concept, intro)
                    audience = re.split(r"</section>|\n## ", audience, 1)[0]
                    for reader in ("Developers", "Solo founders", "Farmers", "3D print", "Shop owners", "Teachers"):
                        self.assertIn(reader, audience)
                    self.assertLess(audience.index("Developers"), audience.index("Solo founders"))
                    self.check_starter(text)
                self.assertEqual(len(doc.find("svg", **{"class": "symbol", "aria-hidden": "true"})), 3)
                self.assertEqual(len(doc.find("button", **{"aria-controls": "rollout"})), 2)
                self.assertTrue(doc.find("div", role="log"))
                self.assertTrue(doc.find("a", href="guide/#results"))
                self.assertIn("<noscript>", html)
                # Check what the visitor can learn and do without freezing the page order.
                for anchor in ("demo", "how", "who", "evidence", "layers", "start", "examples"):
                    self.assertEqual(html.count(f'id="{anchor}"'), 1)
                intro, demo = html.split('id="demo"', 1)
                for concept in ("AI assistant", "skills", "memory", "process", "teamwork", "approve"):
                    self.assertIn(concept, intro)
                self.assertTrue(doc.find("a", href="guide/disciplines/#launch"))
                self.assertIn("simulation", demo.split("</section>", 1)[0].lower())
                self.assertIn("welcome email", demo.split("</section>", 1)[0])
                trace = html.split('id="evidence"', 1)[1].split("</section>", 1)[0]
                self.assertRegex(trace, r"Website → Checkout.*?\$29\.99")
                self.assertRegex(trace, r"Email → Checkout.*?\$19")
                self.assertTrue(doc.find("div", id="launch-record", **{"aria-live": "polite"}))
                self.assertTrue(doc.find("a", href="#install"))
                cards = doc.find("a", **{"class": "card"})
                self.assertEqual(len(cards), 11)
                self.assertEqual([c["href"] for c in cards[:5]], [
                    f"examples/{name}/" for name in ("components", "brand", "garden", "printer", "network")])
                for slug, title, _, _, heading, *_ in SITE["workflows"]():
                    self.assertIn("examples/workflows/" + slug + ".svg", readme)
                    self.assertIn("README.md#" + title.lower().replace(" ", "-"), readme)
                    self.assertIn(heading, readme)
                self.assertIn("Layered factories and shared memory", readme)
                self.assertIn("budget review never receives", readme)
                self.assertIn("Share a lesson with your team", readme)
                self.assertTrue(doc.find("a", href="guide/assistants/"))
                self.assertIn("writing skill", html)
            if "/guide/" in route:
                self.assertEqual(len(doc.find("a", **{"aria-current": "page"})), 1)
                self.assertTrue(doc.find("button"))
                self.assertNotRegex(html, r"\{\{|href=\"@|<pre>")
                version = json.loads((SITE["ROOT"] / "skills/rigger/core.json").read_text())["version"]
                self.assertIn(f"Docs / v{version}", html)
                self.assertIn(f"Core v{version} docs", html)
                if route == "/rigger/guide/assistants/":
                    self.assertIn(f"/tree/v{version}/skills/rigger", html)
                if route == "/rigger/guide/operations/":
                    self.assertIn(f"Core {version} supports factory contract 2", html)
            if route == "/rigger/guide/blueprints/":
                scripts = SITE["ROOT"] / "skills/rigger/scripts"
                catalog = json.loads(subprocess.check_output(
                    [sys.executable, "-I", "-B", scripts / "setup.py", "options"]))["starters"]
                self.assertCountEqual(re.findall(r"<li>.*?<code>([a-z-]+)</code>", html), catalog)
                starters = (scripts.parent / "references/starters.md").read_text()
                self.assertCountEqual(re.findall(r" · `([a-z-]+)`", starters), catalog)
                reviews = json.loads(subprocess.check_output(
                    [sys.executable, "-I", "-B", scripts / "exchange.py", "audit"]))
                self.assertEqual(html.count('<div class="rating">'), len(reviews))
                for name, row in reviews.items():
                    item = html.split(f"<code>{name}</code>", 1)[1].split("</li>", 1)[0]
                    badge = " · Verified by Rigger" if row["verified"] else ""
                    self.assertIn(f'<b>{row["level"]}{badge}</b> · {row["version"]}', item)
                    if row["verified"]:
                        self.assertIn(row["trial"]["rerun"], item)
                    self.assertIn(row["limitation"], item.split("<details>")[0])
                    self.assertIn(row["next_test"], item)
                    self.assertIn(row["evidence"], item)
                    self.assertIn(f" · `{name}` | {row['level']} |", starters)
                self.assertTrue(doc.find("a", href="../../content-team.json"))
                self.assertIn("Core 1.3", html)
                self.assertIn("New in Core 1.4", html)
                self.assertNotIn("Core 1.4 preview", html)
                self.assertIn("$rigger Install the Content Team Blueprint.", html)
            if route == "/rigger/guide/":
                self.assertLess(html.index("npx skills add"), html.index(SITE["PROMPT"]))
                self.assertTrue(doc.find("a", href="assistants/#activation"))
                self.assertIn("Shorten the LinkedIn post. Keep the link.", html)
                self.assertTrue(doc.find("h2", id="results"))
                self.assertIn(SITE["social_team"]("learning/#packing"), html)
                self.check_starter(html)
                self.assertTrue(doc.find("a", href="learning/#evidence"))
            if route == "/rigger/guide/assistants/":
                self.assertTrue(doc.find("h2", id="activation"))
                self.assertIn("“Resume Rigger” leaves automatic help off", html)
                self.assertIn("Conversation if none was saved", html)
                self.assertIn("connect and test each client separately", html)
                for command in ("$rigger version", "/rigger version", "zip -r rigger.zip rigger",
                                "$rigger skip", "$rigger pause", "$rigger off", "$rigger on",
                                "$rigger activation project", "$rigger activation conversation"):
                    self.assertIn(f"<code>{command}</code>", html)
                self.assertIn("If the assistant can’t run", html)
                self.assertIn("ChatGPT", html)
                self.assertIn("Claude Code", html)
                self.assertIn("From Plugins → Rigger", html)
                self.assertIn("/rigger activation connect cursor", html)
                self.assertIn("single folder", html)
                self.assertIn("All three clients then need a direct request", html)
            if route == "/rigger/guide/operations/":
                self.assertIn("Before returning to 1.6.0 or earlier", html)
                self.assertIn("pause protected work", html)
            if route == "/rigger/guide/disciplines/":
                self.assertIn("How do skills share memories?", html)
                self.assertIn("no access to the support conversation", html)
                layout = json.loads(get("/rigger/launch.json")[1])
                for name, article in re.findall(r'<article id="(.*?)">(.*?)</article>', html, re.S):
                    workflow = layout["workflows"][name]
                    self.assertEqual(workflow["specialists"], ["claims"])
                    factory = layout["factories"][workflow["factory"]]
                    self.assertIn(factory["discipline"].title() + " discipline", article)
                    self.assertIn("factory</small>", article)
                self.assertIn("Stripe still charges $19", html)
                self.assertIn("Hold the launch", html)
                self.assertEqual([a["id"] for a in doc.find("article") if a["id"] != "article"],
                                 ["checkout", "page", "ad", "design", "reply"])
                self.assertEqual(len(doc.find("del")), 5)
                self.assertEqual(len(doc.find("strong")), 5)
                self.assertTrue(doc.find("a", href="../skills/#teams"))
            if route == "/rigger/guide/memory/":
                self.assertIn("$rigger share", html)
                self.assertIn("when they pull", html)
                self.assertIn("private workspace decision stays local", html)
            if route == "/rigger/guide/learning/":
                # The next request must exercise recall without supplying the saved check.
                followup, = re.findall(r"<code>(\$rigger [^<]+)</code>", html.split('id="evidence"')[0])
                self.assertNotIn("screenshot", followup.lower())
                self.assertIn("screenshot", html.split(followup, 1)[1].split('id="evidence"')[0])
                self.assertTrue(doc.find("h2", id="editorial"))
                # The editing example quotes the actual opening, even without JS.
                edit = html.split('id="editorial"', 1)[1].split("<h2", 1)[0]
                original, revised = re.findall(r"<dd>(.*?)</dd>", edit)
                self.assertNotEqual(original, revised)
                self.assertIn(revised, html.split("<h2", 1)[0].split("<h1>", 1)[1])
                self.assertIn("Humanizer", edit)
                self.assertTrue(doc.find("h2", id="clients"))
                exercise = html.split('id="clients"', 1)[1].split("<h2", 1)[0]
                self.assertIn("<code>$rigger ", exercise)
                self.assertTrue(doc.find("a", href="../../content.json"))
                self.assertTrue(doc.find("a", href="../skills/#memory"))
                answer = "Rigger can reuse your existing skills without editing them."
                self.assertIn(answer, get("/rigger/guide/skills/")[1])
                self.assertIn("without changing the skill", html)
                readme = (SITE["ROOT"] / "README.md").read_text()
                self.assertIn("leaves the skill unchanged", readme)
                self.assertIn("without carrying that voice over", readme)
                self.assertIn("docs/walkthrough.md#where-does-a-skills-memory-live", readme)
            if route == "/rigger/guide/operations/":
                steps = re.findall(r"<li>(.*?)</li>", html)
                self.assertEqual(len(steps), 6)
                for step, expected in zip(steps, ("backup", "$rigger update", "stop here",
                                                 "assistant again", "$rigger version", "workflow")):
                    self.assertIn(expected, step)
            if route == "/rigger/guide/skills/":
                self.assertTrue(doc.find("a", href="../learning/#clients"))
                self.assertTrue(doc.find("h2", id="memory"))
                self.assertIn("won’t automatically load Rigger’s decisions", html)
                self.assertIn("price should stay unverified", html)
                self.assertTrue(doc.find("h2", id="proof"))
                # The log proves approval, but it has no delivery receipt.
                proof = html.split('id="proof"', 1)[1].split("<h2", 1)[0]
                self.assertIn("approved", proof)
                self.assertIn("delivery status", proof)
                briefs = re.findall(r'<details name="brief"[^>]*>(.*?)</details>', html, re.S)
                self.assertEqual(len(briefs), 4)
                for brief, sources, outcome in zip(
                        briefs, (("Stripe", "$29.99", "$19"), ("Chromatic", "checkout"),
                                 ("YouTube", "music"), ("24 boxes", "30 orders", "40 cards")),
                        ("$19", "screenshot", "music", "6 boxes")):
                    prompt, = re.findall(r"<code>(.*?)</code>", brief, re.S)
                    self.assertTrue(prompt.startswith("$rigger "))
                    for source in sources:
                        self.assertIn(source, prompt)
                    self.assertIn(outcome, brief.split("</code>", 1)[1])
                    self.assertEqual(len(Document(brief).find("button")), 1)
                self.assertTrue(doc.find("a", href="#teams"))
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
                    if url.path == "/rigger/content-team.json":
                        media, data = get(url.path)
                        self.assertTrue(media.startswith("application/json"))
                        bundle = json.loads(data)
                        package = SITE["ROOT"] / "skills/rigger"
                        self.assertEqual(set(bundle), {"manifest", "fixture", "credit"})
                        for key, directory in (("manifest", "blueprints"), ("fixture", "fixtures"),
                                               ("credit", "credits")):
                            source = package / directory / "content-team.json"
                            self.assertEqual(bundle[key], json.loads(source.read_bytes()))
                        continue
                    if url.path == "/rigger/content.json":
                        layout = json.loads(get(url.path)[1])
                        self.assertEqual(layout, json.loads((SITE["HERE"] / "content.json").read_text()))
                        for job in ("web", "readme", "guides"):
                            self.assertTrue({"strategist", "writer", "editor"} <= set(layout["workflows"][job]["specialists"]))
                            self.assertIn(job, layout["workflows"]["design-plan"]["handoffs"])
                            self.assertEqual(set(layout["workflows"][job]["handoffs"]), {"design-critique"})
                        self.assertEqual(set(layout["workflows"]["design-critique"]["handoffs"]), {"design-review"})
                        design = layout["workflows"]["design-review"]
                        self.assertEqual(layout["factories"][design["factory"]]["discipline"], "design")
                        self.assertIn("check", design["handoffs"])
                        self.assertNotIn("decisions", layout)
                        continue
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
