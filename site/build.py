"""Build a local origin with a separate /rigger/ Pages artifact. No network."""
import argparse
import json
from html import escape
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
EXAMPLES = ROOT / "examples/workflows"
REPO = "https://github.com/granteagon/rigger"
CORE_VERSION = json.loads((ROOT / "skills/rigger/core.json").read_text())["version"]
STABLE = f"{REPO}/blob/v{CORE_VERSION}/"
CONTRIBUTING = REPO + "/blob/codex/launch/CONTRIBUTING.md"
BASE = "https://granteagon.github.io/rigger/"


def entries(block):
    """Render the field guide’s labeled list, keeping user-facing text literal."""
    items = []
    for line in block.splitlines():
        match = re.fullmatch(r"- \*\*(.+?)\*\* (.+)", line)
        if not match:
            raise ValueError(f"Expected a labeled item: {line}")
        label, text = match.groups()
        items.append(f"<dt>{escape(label)}</dt><dd>{escape(text)}</dd>")
    return "<dl>" + "".join(items) + "</dl>"


def walkthrough(prompt, result, output, *details):
    *notes, inside, steps = details
    if (not prompt.startswith("> $rigger ") or inside != "#### Inside Rigger"
            or not result.startswith("#### Sample ") or not notes):
        raise ValueError("Expected a Rigger prompt, steps, sample result and review note")
    request, *materials = prompt[2:].split("\n>\n> ")
    if not materials or not all(part.strip() for part in materials):
        raise ValueError("Separate the request and sample material with a blank quoted line")
    inputs = "".join(f"<p>{escape(part)}</p>" for part in materials)
    result_title = result.removeprefix("#### Sample ")
    explanation = "".join(f"<p>{escape(note)}</p>" for note in notes)
    return (f'<div class="inputbox"><h3>Your request</h3><div class="ask">{escape(request)}</div>'
            f'<h3>Sample material you provide</h3><div class="material">{inputs}</div>'
            '<button hidden data-both aria-live="polite">Copy request + sample material</button></div>',
            f'<section class="result"><h3><small>Sample answer</small>{escape(result_title[:1].upper() + result_title[1:])}</h3>'
            f'{entries(output)}</section>'
            f'{explanation}<h3>Inside Rigger</h3><p>One possible setup, organized by '
            f'<a href="../../guide/disciplines/">discipline and factory</a>.</p>{entries(steps)}')


def workflows():
    """Read each standalone exercise and its evidence from the public field guide."""
    for section in (EXAMPLES / "README.md").read_text(encoding="utf-8").split("\n## ")[1:]:
        title, image, evidence, heading, lead, *paragraphs = section.strip().split("\n\n")
        alt, filename = re.fullmatch(r"!\[([^\]]+)\]\(([a-z]+\.svg)\)", image).groups()
        kind, label, target = re.fullmatch(r"\*\*(Replay|Concept)\*\* · \[(.+)\]\((.+)\)", evidence).groups()
        path, _, fragment = target.partition("#")
        source = (EXAMPLES / path).resolve(strict=True).relative_to(ROOT)
        if source.parts[0] not in ("examples", "skills", "tests") or not re.fullmatch(
                r"[a-zA-Z0-9_./-]+", str(source)) or not re.fullmatch("[a-z0-9-]*", fragment):
            raise ValueError(target)
        url = STABLE + source.as_posix() + ("#" + fragment if fragment else "")
        if not heading.startswith("### ") or not heading[4:].strip() or len(paragraphs) < 6:
            raise ValueError(f"Missing headline or story in {title}")
        request, body = walkthrough(*paragraphs)
        yield (Path(filename).stem, escape(title), escape(alt), kind, escape(heading[4:]),
               escape(lead), body, escape(label), url, request)


def social_tags(out, route, title, description, public, image_alt):
    """Serve static metadata to link crawlers without loading images in the page."""
    name = (route.rstrip("/").replace("/", "-") or "home") + ".png"
    image = BASE + "social/" + name
    source = HERE / "social" / name
    # A preview can bootstrap cards for new pages before the artwork exists.
    if public or source.exists():
        shutil.copyfile(source, out / "social" / name)
    return f'''<meta property="og:type" content="website">
<meta property="og:site_name" content="Rigger">
<meta property="og:url" content="{BASE}{route}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{description}">
<meta property="og:image" content="{image}">
<meta property="og:image:type" content="image/png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{image_alt}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{description}">
<meta name="twitter:image" content="{image}">
<meta name="twitter:image:alt" content="{image_alt}">'''


def page(out, route, title, description, content, public, *, image_alt):
    rel = "../" * route.count("/") or "./"
    folder = out / route
    folder.mkdir(parents=True, exist_ok=True)
    home = rel if route else ""
    action = ('<a class="button" href="#demo">Try the demo</a>' if not route else
              f'<a class="button" href="{rel}#start">Get started</a>')
    logo = f'<a class="logo" href="{rel}"><img src="{rel}mark.svg" alt="">Rigger</a>'
    (folder / "index.html").write_text(f"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{description}">
<meta name="robots" content="{'index,follow' if public else 'noindex,nofollow'}">
<link rel="canonical" href="{BASE}{route}">
{social_tags(out, route, title, description, public, image_alt)}
<link rel="icon" href="{rel}mark.svg" type="image/svg+xml">
<link rel="stylesheet" href="{rel}style.css">
<script defer src="{rel}preview.js"></script></head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="mast"><nav class="wrap" aria-label="Main">{logo}
<div class="links"><a href="{home}#examples">Examples</a><a href="{rel}guide/">Docs</a>
<a href="{REPO}">GitHub ↗</a>{action}</div></nav></header>
<main id="main">{scene_library(content)}{content}</main>
<footer class="wrap">{logo}<div class="links"><a href="{REPO}/releases">Releases</a>
<a href="{CONTRIBUTING}">Contribute</a><a href="{rel}guide/">Core v{CORE_VERSION} docs</a></div></footer>
</body></html>""", encoding="utf-8")


def command(text):
    return (f'<div class="command"><code>{escape(text)}</code>'
            '<button hidden data-copy aria-live="polite">Copy</button></div>')


GUIDES = ("start", "assistants", "learning", "disciplines", "memory", "skills", "blueprints", "ecosystem", "operations")
BRIEF = "Build me a social media team that sounds like my brand. Keep going until my first posts are ready to review."
PROMPT = "$rigger " + BRIEF


def starter():
    """Keep both client prompts available when scripts are disabled."""
    claude = PROMPT.replace("$rigger", "/rigger", 1)
    return f"""<div class="starter">
<div class="clients" role="group" aria-label="Choose your assistant" hidden></div>
<div id="codex-prompt"><strong>Codex</strong>{command(PROMPT)}</div>
<div id="claude-prompt"><strong>Claude Code</strong>{command(claude)}</div>
</div>"""


def commands(body):
    return re.sub(r"<pre>(.*?)</pre>", lambda m: command(m[1]), body, flags=re.S)


def illustration(name):
    return (f'<svg class="spot" viewBox="0 0 160 120" aria-hidden="true">'
            f'<use href="#art-{name}"/></svg>')


def scene_library(content):
    """Inline just the referenced drawings, including their shared parts, for file previews."""
    needed = set(re.findall('href="#art-([a-z-]+)"', content))
    if not needed:
        return ""
    source = (HERE / "illustrations.svg").read_text(encoding="utf-8")
    drawings = {node.attrib['id']: node for node in ElementTree.fromstring(source)[0]}
    used = {}
    while needed:
        key = min(needed)
        needed.remove(key)
        node = drawings[key]
        used[key] = node
        for part in node.iter():
            if 'href' in part.attrib:
                child = part.attrib['href'][1:]
                if child not in used:
                    needed.add(child)
    ElementTree.register_namespace("", "http://www.w3.org/2000/svg")
    groups = "".join(ElementTree.tostring(node, encoding="unicode") for node in used.values())
    groups = groups.replace('id="', 'id="art-').replace('href="#', 'href="#art-')
    return f'<svg width="0" height="0" aria-hidden="true" class="drawings"><defs>{groups}</defs></svg>'


def connector():
    return """<svg class="handoff" viewBox="0 0 112 48" aria-hidden="true">
<path class="trail" d="M3 32Q48 -8 101 29"/><path d="m94 15 10 16-19 1"/></svg>"""


def team_map(story):
    info = story["map"]
    if info["applies_to"] not in (1, 2, 3) or len(story["handoffs"]) != 3:
        raise ValueError("Connect the saved check to one of the three handoffs")
    scenes = []
    for i, step in enumerate(story["handoffs"], 1):
        if i == info["applies_to"]:
            scenes.append(f"""<li class="remember">{connector()}{illustration('note')}
<div><b>Saved check</b>{escape(info['rule'])}</div></li>""")
        actor = step["agents"].split(" → ")[0]
        scenes.append(f"""<li class="stage step-{i}">{connector()}{illustration(step["graphic"])}
<div><b>{escape(actor)}</b>{escape(step["caption"])}</div></li>""")
    return f"""<section class="journey" aria-label="How this team works">
<div class="wrap">
<ol class="flow rule-{info['applies_to']}">
{''.join(scenes)}
<li class="owner">{connector()}{illustration('approval')}<div><b>Your decision</b>{escape(info['choice'])}</div></li>
<li class="stage delivery">{illustration(info['graphic'])}<div><b>{escape(info['finish'])}</b>{escape(info['outcome'])}</div></li>
</ol></div></section>"""


def social_team(study):
    body = (HERE / "social.html").read_text(encoding="utf-8")
    body = body.replace("{{brief}}", escape(BRIEF)).replace("{{study}}", study)
    return re.sub(r"{{art:([a-z-]+)}}", lambda m: illustration(m[1]), body)


def reviewed_catalog(body):
    # Always check the exact packaged examples, including their credits, offline.
    records = json.loads(subprocess.check_output(
        [sys.executable, "-I", "-B", ROOT / "skills/rigger/scripts/exchange.py", "audit"]))
    for key, row in records.items():
        marker = "{{review:" + key + "}}"
        if body.count(marker) != 1:
            raise ValueError(f"Expected one catalog entry for {key}")
        label = escape(row["level"]) + (" · Verified by Rigger" if row["verified"] else "")
        notes = "".join(f"<p>{escape(row[field])}</p>" for field in ("practice", "retirement") if field in row)
        for field in ("trial", "transfer"):
            if field in row:
                notes += "".join(f"<p>{escape(k.replace('_', ' ').title())} · {escape(v)}</p>"
                                 for k, v in row[field].items())
        review = f"""
<div class="rating"><b>{label}</b> · {escape(row["version"])}
<p>{escape(row["limitation"])}</p>
<details><summary>Why this rating? <span>({escape(key)})</span></summary>
{notes}<p><b>Sample result</b> · {escape(row["evidence"])}</p>
<p><b>Next test</b> · {escape(row["next_test"])}</p>
<small>{escape(row["maintainer"])} · Reviewed {escape(row["reviewed"])}</small></details></div>"""
        body = body.replace(marker, review)
    if "{{review:" in body:
        raise ValueError("Unknown starter in catalog")
    return body


def documentation(out, install, public):
    chapters = {}
    for slug in GUIDES:
        source = (HERE / "guide" / (slug + ".html")).read_text(encoding="utf-8")
        heading, answer, body = source.split("\n", 2)
        chapters[slug] = (escape(heading), escape(answer), body)

    for i, (slug, (heading, answer, body)) in enumerate(chapters.items()):
        root = "./" if slug == "start" else "../"

        def chapter_link(key, label):
            path = root if key == "start" else root + key + "/"
            current = ' aria-current="page"' if key == slug else ""
            return f'<a href="{path}"{current}>{label}</a>'

        menu = "".join(chapter_link(k, v[0]) for k, v in chapters.items())
        links = []
        if i:
            prev = GUIDES[i-1]
            links.append(chapter_link(prev, "← " + chapters[prev][0]))
        if i + 1 < len(GUIDES):
            nxt = GUIDES[i+1]
            links.append(chapter_link(nxt, chapters[nxt][0] + " →"))
        else:
            links.append('<a href="../../#examples">Explore examples →</a>')
        body = body.replace("{{version}}", CORE_VERSION)
        body = body.replace('href="@', f'href="{STABLE}')
        body = body.replace("{{install}}", command(install)).replace("{{task}}", starter())
        if slug == "blueprints":
            body = reviewed_catalog(body)
        if slug == "start":
            body = body.replace("{{social}}", social_team("learning/#packing"))
        body = commands(body)
        route = "guide/" if slug == "start" else f"guide/{slug}/"
        page(out, route, f"{heading} · Rigger v{CORE_VERSION} docs", answer,
             f"""<div class="wrap manual">
<aside><a class="skip" href="#article">Skip chapter list</a>
<div class="chapters" id="chapters"><p class="kicker">Docs / v{CORE_VERSION}</p>{menu}</div></aside>
<article class="chapter" id="article"><div class="row"><small>Docs / {i+1:02} of {len(GUIDES):02}</small><a class="jump" href="#chapters">All chapters ↓</a></div>
<h1>{heading}</h1><p class="intro">{answer}</p>{body}
<div class="row pager">{''.join(links)}</div></article></div>""", public,
             image_alt=f"Rigger docs, chapter {i+1:02} — {heading}")
    return chapters


def build(origin, public=False, *, account_guide=False):
    if origin.exists() and any(origin.iterdir()):
        raise ValueError("Choose an empty output directory")
    out = origin / "rigger"
    out.mkdir(parents=True)
    (out / ".nojekyll").touch()
    (out / "social").mkdir()
    for name in ("preview.js", "style.css", "rig.svg", "mark.svg", "launch.json", "content.json"):
        shutil.copyfile(HERE / name, out / name)
    # Offer the reviewed starter to clients that support exchange before it ships in Core.
    package = ROOT / "skills/rigger"
    bundle = {field: json.loads((package / folder / "content-team.json").read_bytes())
              for field, folder in (("manifest", "blueprints"), ("fixture", "fixtures"), ("credit", "credits"))}
    (out / "content-team.json").write_text(json.dumps(bundle, indent=2, ensure_ascii=False) + "\n",
                                           encoding="utf-8")
    readers = {
        "components": "Developers", "brand": "Brand teams", "garden": "Farmers",
        "printer": "3D printing enthusiasts", "network": "Home network builders",
        "shop": "Shop owners", "social": "Marketers", "lab": "Teachers",
        "search": "Retailers", "maintenance": "Software teams", "house": "Homeowners",
    }
    cards = []
    stories = list(workflows())
    teams = json.loads((HERE / "stories.json").read_text(encoding="utf-8"))
    if set(teams) != {row[0] for row in stories}:
        raise ValueError("Match each team story to one field guide exercise")
    for i, (slug, title, alt, kind, exercise, lead, body, label, url, request) in enumerate(stories):
        shutil.copyfile(EXAMPLES / (slug + ".svg"), out / (slug + ".svg"))
        story = teams[slug]
        heading = escape(story["title"])
        question = escape(story["request"])
        steps = "".join(
            f'<li><b>{escape(step["agents"])}</b>'
            f'<div class="source"><small>{escape(step["source"])}</small>{escape(step["record"])}</div>'
            f'{escape(step["work"])}</li>' for step in story["handoffs"])
        study = ('<a href="../../guide/learning/#packing">See the proof rule in a recorded test →</a>'
                 if slug == "shop" else "")
        choice, decision = map(escape, story["decision"])
        finish, result = map(escape, story["result"])
        cards.append(f"""<a class="card" href="examples/{slug}/">
<img src="{slug}.svg" alt="{alt}" width="420" height="236">
<div><small>{readers[slug]}</small><h3>{heading} <span aria-hidden="true">↗</span></h3></div></a>""")
        following, name = stories[(i+1) % len(stories)][:2]
        note = ("This walkthrough adapts a recorded trial or offline sample."
                if kind == "Replay" else "This example uses fictional data. Explore the underlying method.")
        page(out, f"examples/{slug}/", f"{heading} · {title} · Rigger",
             f"Follow a fictional Rigger team from one request to the result. “{question}”",
             f"""<article class="crew"><div class="wrap scene-title">
<p class="kicker">{title} · Fictional team</p><h1>{heading}</h1>
<p class="request">“{question}”</p></div>
{team_map(story)}
<div class="story-copy">
<p class="caption">Fictional example. The team uses tools connected by the owner.</p>
<details class="records"><summary>Inspect the sources and decisions</summary>
<p><b>Saved check</b> {escape(story["memory"])}</p><h2>{escape(story["headline"])}</h2>
<ol>{steps}</ol>
<div class="turn"><small>Back to you</small><h3>{choice}</h3><p>{decision}</p></div>
<section class="finish"><h2>{finish}</h2><p>{result}</p><div class="source"><small>Sample record</small>{escape(story["receipt"])}</div>{study}</section>
</details>
<details><summary>Try a smaller task with sample data</summary>
<p class="kicker">{title} / {kind}</p><h2>{exercise}</h2><p>{lead}</p>
{request}{body}
<p class="caption">{note} <a href="{url}">{label} ↗</a></p></details>
<nav aria-label="Team stories"><a href="../../#examples">All team stories</a>
<a href="../{following}/">Next · {name} →</a></nav></div></article>""", public,
             image_alt=f"Rigger — {title}. {heading}. {alt}.")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    install = re.search(r"```sh\n(npx skills add [^\n]+)\n```", readme)[1]
    chapters = documentation(out, install, public)
    # Reuse the tested offline game, keeping its styles and sounds out of the main page.
    arcade = runpy.run_path(str(ROOT / "prototypes/prompt-panic/bundle.py"))
    (out / "prompt-panic.html").write_text(arcade["build"](), encoding="utf-8")
    start = f"""<section class="dark" id="prompt-panic" aria-labelledby="campaign-title"><div class="wrap try">
<div class="arcade">
<div class="challenge">
<small class="kicker">Prompt Panic · Arcade game</small>
<h2 id="campaign-title">Can you keep up when the plan changes?</h2>
<p>The forecast changed. Your AI still has the crew covering the wrong beds. Play as a farmer, developer, solo founder, social media manager, print shop owner or science teacher.</p>
<p class="play-invite">You have 45 seconds. How many changes can you handle? Try Rigger to see the team fix the affected work and finish the job in the game.</p>
<noscript><p>Turn on JavaScript to play Prompt Panic, or expand the sample posts below to compare the edits.</p></noscript>
<a class="install-link" href="#install">Skip to installation ↓</a>
</div>
<iframe data-arcade title="Prompt Panic — choose a character and play" src="prompt-panic.html" loading="lazy"></iframe>
</div>
<details class="walkthrough"><summary>See how one edit changes two sample posts</summary>
{social_team("guide/learning/#packing")}
</details>
<div id="start" tabindex="-1"><div class="start" id="install" tabindex="-1"><div class="first-run"><h3>1. Install Rigger in your terminal</h3>
<p>You’ll need Node.js with npx and Python 3.9 or later.</p>{command(install)}
<a href="guide/assistants/">Set up ChatGPT or Claude on the web →</a></div>
<div class="first-run"><h3>2. Give Rigger your brief</h3>
<p>Attach your brand guide or a post you like in a new chat.</p>{starter()}
<a href="guide/#results">See how to brief your team →</a></div></div></div></div></section>"""
    launch = (HERE / "launch.html").read_text(encoding="utf-8")
    launch = re.sub(r"{{art:([a-z]+)}}", lambda m: illustration(m[1]), launch)
    page(out, "", "Rigger · AI workflows that learn from mistakes",
         "Rigger gives your AI skills memory, process and teamwork. See how a correction becomes a check your assistant can use on the next job.",
         commands(launch) + start + f"""<section class="wrap gallery" id="examples"><div id="who"><p class="kicker">Illustrated team stories</p>
<h2>Who’s Rigger for?</h2><p class="intro"><a href="examples/components/">Developers</a> can check a release across three apps. <a href="#demo">Solo founders</a> can roll out a new price. See what a team set up for your work could do.</p></div>
<div class="grid">{''.join(cards)}
<div class="invite"><h3>Have a method worth sharing?</h3><p>Turn a check that saved you time into a <a href="guide/blueprints/">Blueprint</a>. Include a fictional example so someone else can try it safely.</p>
<a href="{CONTRIBUTING}">Contribute a Blueprint ↗</a></div></div></section>""", public,
         image_alt="Rigger — AI workflows that learn from mistakes. A crane lifts a checklist and a megaphone.")
    if public:
        write_guides(origin, chapters, account_guide)


def write_guides(origin, chapters, account_guide):
    guide_links = "\n".join(
        f"- [{title}]({BASE}guide/{slug}/): {answer.split('. ')[0]}."
        for slug, (title, answer, _) in chapters.items() if slug != "start")
    project = f"""## Getting started

- [Rigger]({BASE}): Learn how Rigger combines your skills, sources and approved checks for recurring work.
- [Quickstart]({BASE}guide/): Install Rigger and revise two social posts from one brief.

## Core v{CORE_VERSION} documentation

{guide_links}

## Rigger examples

- [Garden care]({BASE}examples/garden/): Review stale observations and the 4 °C frost threshold.
- [Print shop]({BASE}examples/shop/): See which paid orders need a proof before packing.
"""
    (origin / "rigger/llms.txt").write_text(f"""# Rigger

> Rigger is an AI assistant skill that coordinates other skills, checks their work and remembers corrections you approve.

{project}""", encoding="utf-8")
    if not account_guide:
        return
    (origin / "llms.txt").write_text(f"""# Grant Eagon’s projects

> Public documentation for Rigger and support for the What a Loser app.

## Rigger

Rigger is an agent skill that connects existing skills into workflows with learning loops and shared decisions.

{project}
## What a Loser

- [Support and FAQ](https://granteagon.github.io/what-a-loser-support/): Find answers about weight goals, manual entries and optional Apple Health access on iPhone and Apple Watch.
""", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("origin", type=Path)
    parser.add_argument("--candidate", action="store_true", help="Build indexable files locally for review")
    parser.add_argument("--account-guide", action="store_true", help="Also prepare an optional host-level guide")
    args = parser.parse_args()
    if args.account_guide and not args.candidate:
        parser.error("--account-guide requires --candidate")
    build(args.origin, args.candidate, account_guide=args.account_guide)
