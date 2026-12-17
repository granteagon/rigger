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


def walkthrough(prompt, inside, steps, result, output, *notes):
    if (not prompt.startswith("> $rigger ") or inside != "#### Inside Rigger"
            or not result.startswith("#### Sample ") or not notes):
        raise ValueError("Expected a Rigger prompt, steps, sample result and review note")
    explanation = "".join(f"<p>{escape(note)}</p>" for note in notes)
    return (f'<h2>What you ask</h2>{command(prompt[2:])}',
            f'<h2>Inside Rigger</h2><p>One possible setup, organized by '
            f'<a href="../../guide/disciplines/">discipline and factory</a>.</p>{entries(steps)}'
            f'<section class="result"><h2>{escape(result[5:])}</h2>{entries(output)}</section>'
            f'{explanation}')


def workflows():
    """The public field guide is the only source for the examples."""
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


GUIDES = ("start", "assistants", "learning", "disciplines", "memory", "skills", "blueprints", "ecosystem", "operations")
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
    for name in ("preview.js", "style.css", "rig.svg", "mark.svg", "launch.json"):
        shutil.copyfile(HERE / name, out / name)
    cards = []
    stories = list(workflows())
    for i, (slug, title, alt, kind, heading, lead, body, label, url, request) in enumerate(stories):
        shutil.copyfile(EXAMPLES / (slug + ".svg"), out / (slug + ".svg"))
        cards.append(f"""<a class="card" href="examples/{slug}/">
<img src="{slug}.svg" alt="{alt}" width="420" height="236">
<div><small>{title} / {kind}</small><h3>{heading} <span aria-hidden="true">↗</span></h3></div></a>""")
        following, name = stories[(i+1) % len(stories)][:2]
        note = ("This walkthrough adapts a recorded trial or offline sample."
                if kind == "Replay" else "This example uses fictional data. Explore the underlying method.")
        page(out, f"examples/{slug}/", f"{heading} · {title} · Rigger", lead,
             f"""<article class="wrap story"><div><p class="kicker">{title} / {kind}</p>
<h1>{heading}</h1><p class="intro">{lead}</p>
{request}<img src="../../{slug}.svg" alt="{alt}" width="420" height="236"></div>
<div class="story-copy">{body}
<p class="caption">{note} <a href="{url}">{label} ↗</a></p>
<div class="row pager"><a href="../../#examples">All examples</a>
<a href="../{following}/">Next · {name} →</a></div></div></article>""", public,
             image_alt=f"Rigger — {title}. {heading}. {alt}.")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    install = re.search(r"```sh\n(npx skills add [^\n]+)\n```", readme)[1]
    chapters = documentation(out, install, public)
    start = f"""<section id="start" class="dark"><div class="wrap start"><div>
<small>Quickstart / Offline sample</small><h2>Try a learning loop in two steps.</h2>
<p>The sample comes with campaign data. For your own work, bring a reference your AI can check. Try a brief, a ticket or a read-only export.</p>
<p><a href="guide/assistants/">Set up ChatGPT, Codex or Claude →</a><br><a href="guide/skills/#sources">Choose your sources →</a></p></div>
<div><p>1. Install with Node.js and npx in your terminal.</p>{command(install)}
<p>2. Paste this in Codex. In Claude Code, use <code>/rigger</code> in place of <code>$rigger</code>.</p>{command(PROMPT)}
<p>Requires Python 3.9+. The example simulates feedback, saves nothing and never contacts a customer. <a href="guide/">Check your result →</a></p></div></div></section>"""
    launch = (HERE / "launch.html").read_text(encoding="utf-8")
    page(out, "", "Rigger · AI workflows that learn from mistakes",
         "Turn AI skills into workflows that learn from mistakes. Connect layered factories and share approved decisions across disciplines with Rigger.",
         commands(launch) + start + f"""<section class="wrap gallery" id="examples"><p class="kicker">Field guide</p>
<h2>You can also use Rigger for…</h2><p class="intro">A jammed lid. A surprising lab result. A sensor that went quiet. Try a prompt and see how one small correction can change the next run.</p>
<div class="grid">{''.join(cards)}
<div class="invite"><h3>Have a method worth sharing?</h3><p>If you’ve figured out how to spot a mistake others keep making, turn your method into a <a href="guide/blueprints/">Blueprint</a>. Include a fictional example so someone else can try it safely.</p>
<a href="{STABLE}CONTRIBUTING.md">Contribute a Blueprint ↗</a></div></div></section>""", public,
         image_alt="Rigger — AI workflows that learn from mistakes. A crane lifts a checklist and a megaphone.")
    if public and account_guide:
        write_account_guide(origin, chapters)


def write_account_guide(origin, chapters):
    """Only for a host owner who has requested a separate account guide."""
    guide_links = "\n".join(
        f"- [{title}]({BASE}guide/{slug}/): {answer.split('. ')[0]}."
        for slug, (title, answer, _) in chapters.items() if slug != "start")
    (origin / "llms.txt").write_text(f"""# Grant Eagon’s projects

> Public documentation for Rigger and support for the What a Loser app.

## Rigger

Rigger is an agent skill that connects existing skills into workflows with learning loops and shared decisions.

## Getting started with Rigger

- [Rigger]({BASE}): Follow one price change through five workflows and catch a mismatch at checkout.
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
    parser.add_argument("--account-guide", action="store_true", help="Also prepare an optional host-level guide")
    args = parser.parse_args()
    if args.account_guide and not args.candidate:
        parser.error("--account-guide requires --candidate")
    build(args.origin, args.candidate, account_guide=args.account_guide)
