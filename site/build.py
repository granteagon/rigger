"""Build a local origin with a separate /rigger/ Pages artifact. No network."""
import argparse
from html import escape
from pathlib import Path
import re
import shutil

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
EXAMPLES = ROOT / "examples/workflows"
REPO = "https://github.com/granteagon/rigger"
STABLE = REPO + "/blob/v1.0.0/"
BASE = "https://granteagon.github.io/rigger/"


def workflows():
    """The public field guide is the only source for the seven examples."""
    for section in (EXAMPLES / "README.md").read_text(encoding="utf-8").split("\n## ")[1:]:
        title, image, evidence, steps = section.strip().split("\n\n")
        alt, filename = re.fullmatch(r"!\[([^\]]+)\]\(([a-z]+\.svg)\)", image).groups()
        kind, link, target = re.fullmatch(r"\*\*(Replay|Concept)\*\* · \[(.+)\]\((.+)\)", evidence).groups()
        path, _, fragment = target.partition("#")
        source = (EXAMPLES / path).resolve(strict=True).relative_to(ROOT)
        if source.parts[0] not in ("examples", "skills", "tests") or not re.fullmatch(
                r"[a-zA-Z0-9_./-]+", str(source)) or not re.fullmatch("[a-z0-9-]*", fragment):
            raise ValueError(target)
        url = STABLE + source.as_posix() + ("#" + fragment if fragment else "")
        rows = [re.fullmatch(r"- \*\*(.+?)\*\* — (.+)", row).groups() for row in steps.splitlines()]
        if [name for name, _ in rows] != ["Input", "First pass", "Approved feedback", "Next pass", "Your call"]:
            raise ValueError(title)
        body = "".join(f"<dt>{escape(k)}</dt><dd>{escape(v)}</dd>" for k, v in rows)
        yield Path(filename).stem, escape(title), escape(alt), kind, body, escape(link), url


def page(out, route, title, description, content, public):
    rel = "../" * route.count("/") or "./"
    folder = out / route
    folder.mkdir(parents=True, exist_ok=True)
    logo = f'<a class="logo" href="{rel}"><img src="{rel}mark.svg" alt="">Rigger</a>'
    (folder / "index.html").write_text(f"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{description}">
<meta name="robots" content="{'index,follow' if public else 'noindex,nofollow'}">
<link rel="canonical" href="{BASE}{route}">
<link rel="icon" href="{rel}mark.svg" type="image/svg+xml">
<link rel="stylesheet" href="{rel}style.css">
<script defer src="{rel}preview.js"></script></head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="wrap"><nav aria-label="Main">{logo}
<div class="links"><a href="{rel}#examples">Examples</a><a href="{rel}guide/">Docs</a>
<a href="{REPO}">GitHub ↗</a><a class="button" href="{rel}#start">Get started</a></div></nav></header>
<main id="main">{content}</main>
<footer class="wrap">{logo}<div class="links"><a href="{REPO}/releases">Releases</a>
<a href="{STABLE}CONTRIBUTING.md">Contribute</a><a href="{rel}guide/">Core v1.0.0 docs</a></div></footer>
</body></html>""", encoding="utf-8")


def command(text):
    return (f'<div class="command"><code>{escape(text)}</code>'
            '<button hidden data-copy aria-live="polite">Copy</button></div>')


GUIDES = ("start", "learning", "disciplines", "memory", "skills", "blueprints", "ecosystem", "operations")
PROMPT = "$rigger Run the marketing example offline. Show both drafts and explain what changed. Save nothing."


def commands(body):
    return re.sub(r"<pre>(.*?)</pre>", lambda m: command(m[1]), body, flags=re.S)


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
        body = body.replace('href="@', f'href="{STABLE}')
        body = body.replace("{{install}}", command(install)).replace("{{task}}", command(PROMPT))
        body = commands(body)
        route = "guide/" if slug == "start" else f"guide/{slug}/"
        page(out, route, f"{heading} · Rigger v1.0.0 docs", answer,
             f"""<div class="wrap manual">
<aside><a class="skip" href="#article">Skip chapter list</a>
<div class="chapters" id="chapters"><p class="kicker">Docs / v1.0.0</p>{menu}</div></aside>
<article class="chapter" id="article"><div class="row"><small>Docs / {i+1:02} of {len(GUIDES):02}</small><a class="jump" href="#chapters">All chapters ↓</a></div>
<h1>{heading}</h1><p class="intro">{answer}</p>{body}
<div class="row pager">{''.join(links)}</div></article></div>""", public)
    return chapters


def build(origin, public=False):
    if origin.exists() and any(origin.iterdir()):
        raise ValueError("Choose an empty output directory")
    out = origin / "rigger"
    out.mkdir(parents=True)
    (out / ".nojekyll").touch()
    for name in ("preview.js", "style.css", "rig.svg", "mark.svg", "launch.json"):
        shutil.copyfile(HERE / name, out / name)
    cards = []
    stories = list(workflows())
    for i, (slug, title, alt, kind, body, label, url) in enumerate(stories):
        shutil.copyfile(EXAMPLES / (slug + ".svg"), out / (slug + ".svg"))
        cards.append(f"""<a class="card" href="examples/{slug}/">
<img src="{slug}.svg" alt="{alt}" width="420" height="236">
<div><small>0{i+1} / {kind}</small><h3>{title} <span aria-hidden="true">↗</span></h3></div></a>""")
        following, name = stories[(i+1) % len(stories)][:2]
        page(out, f"examples/{slug}/", f"{title} workflow example · Rigger",
             f"See how feedback changes a {title.lower()} draft, what evidence the skill uses and which actions still need human approval.",
             f"""<article class="wrap story"><div><p class="kicker">{kind} · Synthetic example</p>
<h1>{title}</h1><p>{'A recorded trial or offline fixture demonstrates the review step.' if kind == 'Replay' else 'An illustrative scenario with imagined approvals. The linked guide or test shows the underlying mechanics.'}</p>
<img src="../../{slug}.svg" alt="{alt}" width="420" height="236">
<div class="actions"><a href="{url}">{label} ↗</a></div></div>
<div><dl>{body}</dl><div class="row"><a href="../../#examples">All examples</a>
<a href="../{following}/">Next · {name} →</a></div></div></article>""", public)
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    install = re.search(r"```sh\n(npx skills add [^\n]+)\n```", readme)[1]
    chapters = documentation(out, install, public)
    start = f"""<section id="start" class="dark"><div class="wrap start"><div>
<small>Quickstart / Marketing</small><h2>Try a learning loop.</h2>
<p>One campaign qualifies. The other falls short. Watch the second draft explain why after one piece of feedback.</p>
<p><a href="guide/">See the expected result →</a></p></div>
<div><p>1. Install with Node.js and npx in your terminal.</p>{command(install)}
<p>2. Open a fresh chat with your AI assistant and paste this.</p>{command(PROMPT)}
<p>Requires Python 3.9+. The example simulates feedback, saves nothing and never contacts a customer.</p></div></div></section>"""
    launch = (HERE / "launch.html").read_text(encoding="utf-8")
    page(out, "", "Rigger · Build an AI team with the skills you already use",
         "Connect your existing AI skills into a team. Plan a campaign, inspect each handoff and share approved corrections through a learning loop you control.",
         commands(launch) + start + f"""<section class="wrap gallery" id="examples"><p class="kicker">Field guide</p>
<h2>You can also use Rigger for…</h2><p class="intro">Explore a print shop, a garden and five more ways to work. Replays use recorded results or offline examples. Concepts illustrate possible workflows.</p>
<div class="grid">{''.join(cards)}
<div class="invite"><h3>Bring your own workflow.</h3><p>A <a href="guide/blueprints/">Blueprint</a> is a starter others can try. Share the questions your skill asks and a synthetic example. Keep private records and credentials out.</p>
<a href="{STABLE}CONTRIBUTING.md">Contribute a Blueprint ↗</a></div></div></section>""", public)
    if public:
        guide_links = "\n".join(
            f"- [{title}]({BASE}guide/{slug}/): {answer.split('. ')[0]}."
            for slug, (title, answer, _) in chapters.items() if slug != "start")
        (origin / "llms.txt").write_text(f"""# Grant Eagon’s projects

> Public documentation for Rigger and support for the What a Loser app.

## Rigger

Rigger is an agent skill that connects existing skills into workflows with learning loops and shared decisions.

## Getting started with Rigger

- [Rigger]({BASE}): Follow a portrait shop’s shipping policy from an ad to a customer reply.
- [Quickstart]({BASE}guide/): Install Rigger and try an offline marketing review.

## Core v1.0.0 documentation

{guide_links}

## Rigger examples

- [Garden care]({BASE}examples/garden/): Review stale observations and the 4 °C frost threshold.
- [Print shop]({BASE}examples/shop/): See which paid orders need a proof before packing.

## What a Loser

- [Support and FAQ](https://granteagon.github.io/what-a-loser-support/): Find answers about weight goals, manual entries and optional Apple Health access on iPhone and Apple Watch.
""", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("origin", type=Path)
    parser.add_argument("--candidate", action="store_true", help="Build indexable files locally for review")
    args = parser.parse_args()
    build(args.origin, args.candidate)
