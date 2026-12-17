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
<div class="links"><a href="{rel}#examples">Examples</a><a href="{rel}guide/">Guides</a>
<a href="{REPO}">GitHub ↗</a><a class="button" href="{rel}#start">Get started</a></div></nav></header>
<main id="main">{content}</main>
<footer class="wrap">{logo}<div class="links"><a href="{REPO}/releases">Releases</a>
<a href="{STABLE}CONTRIBUTING.md">Contribute</a><a href="{rel}guide/">Core v1.0.0 guide</a></div></footer>
</body></html>""", encoding="utf-8")


def command(text):
    return (f'<div class="command"><code>{escape(text)}</code>'
            '<button hidden data-copy aria-live="polite">Copy</button></div>')


def build(origin, public=False):
    if origin.exists() and any(origin.iterdir()):
        raise ValueError("Choose an empty output directory")
    out = origin / "rigger"
    out.mkdir(parents=True)
    (out / ".nojekyll").touch()
    for name in ("preview.js", "style.css", "rig.svg", "mark.svg"):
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
    install, prompt = re.findall(r"```(?:sh|text)\n([^\n]+)\n```", readme)
    start = f"""<section id="start" class="dark"><div class="wrap start"><div>
<small>First task / Garden care</small><h2>Try a frost check.</h2>
<p>No account or project files needed. The offline example uses Python 3.9+. It simulates feedback and never operates equipment.</p></div>
<div><p>1. Install with Node.js and npx in your terminal.</p>{command(install)}
<p>2. Open a fresh agent chat and paste this.</p>{command(prompt)}
<p>Look for a stale west bed reading and a greenhouse above 4 °C. <a href="./examples/garden/">See the expected result</a></p></div></div></section>"""
    page(out, "", "Rigger · Teach your AI agent a repeatable workflow",
         "Turn trusted sources and approved feedback into repeatable agent workflows. Try a garden check offline and explore seven examples from print shops to code review.",
         f"""<section class="wrap hero"><div><p class="kicker">A skill for AI agents</p>
<h1>Teach your agent<br><span>what works.</span></h1>
<p class="intro">Rigger turns a task and your trusted sources into a repeatable workflow. Review the draft and choose which lessons your agent can use next time.</p>
<div class="actions"><a class="button" href="#start">Try it offline <span aria-hidden="true">↓</span></a>
<a href="#examples">Explore examples</a></div></div>
<img src="rig.svg" width="560" height="448" alt="A workshop crane lowers an approved proof onto a stack of custom shirts."></section>
<section class="demo" aria-label="Print shop replay"><div class="wrap">
<div><small>01 / First draft</small>Pack 12 paid custom shirts. The packing skill missed a proof check.</div>
<div><small>02 / Owner feedback</small>For paid custom runs of 12 or more, get a proof before packing.</div>
<div><small>03 / Next draft</small>Two orders go to proof. Correct labels rise from 4 to 6 out of 6. <a href="{STABLE}examples/learning-study/README.md">See the synthetic trial ↗</a></div></div></section>
<section class="wrap gallery" id="examples"><p class="kicker">Field guide</p>
<h2>What would you teach it?</h2><p class="intro">Replays show recorded results or runnable examples. Concepts show how you could adapt a workflow.</p>
<div class="grid">{''.join(cards)}
<div class="invite"><h3>Bring your own workflow.</h3><p>A Blueprint is a starter others can try. Share the questions your skill asks and a synthetic example. Keep private records and credentials out.</p>
<a href="{STABLE}CONTRIBUTING.md">Contribute a Blueprint ↗</a></div></div></section>{start}""", public)
    page(out, "guide/", "Get started with Rigger Core v1.0.0 · Installation and updates",
         "Install Rigger, try a garden task, separate workflows with different owners and preview Core updates before applying them.",
         f"""<article class="wrap story"><div><p class="kicker">Core v1.0.0</p><h1>Start with one task.</h1>
<p class="intro">A workflow is a set of steps for one job. A factory groups workflows under an owner. Add a separate factory when ownership or permissions change.</p>
<div class="actions"><a class="button" href="../#start">Try the garden task ↓</a></div></div>
<div><dl><dt>Install</dt><dd>Use the <a href="{STABLE}docs/install.md">v1.0.0 installation guide</a>. The unpinned installer follows the default branch. Check the version in chat with <code>$rigger version</code>.</dd>
<dt>Try another starter</dt><dd>Use <a href="{STABLE}skills/rigger/references/starters.md">the offline examples</a> before connecting your own sources. A draft gives no permission to act.</dd>
<dt>Decide what carries over</dt><dd>Review a correction, its scope and its readers. A shared skill grants no additional readers. <a href="{STABLE}skills/rigger/references/shared-knowledge.md">Read the sharing guide</a>.</dd>
<dt>Update safely</dt><dd>Use <code>$rigger check</code> for a read-only check and <code>$rigger update</code> for a preview. A factory upgrade is separate. Read <a href="{STABLE}docs/updates.md">updates and rollback</a> before replacing files.</dd></dl>
<a href="{REPO}/releases/tag/v1.0.0">Read the v1.0.0 release notes ↗</a></div></article>""", public)
    if public:
        # Host controls are separate from the project artifact and require root routing.
        (origin / "llms.txt").write_text(f"""# Rigger

> Rigger is an agent skill for repeatable workflows using trusted sources and owner-approved feedback.

## Getting started

- [Rigger]({BASE}): Install the skill, try an offline garden task and explore the field guide.
- [Core v1.0.0 guide]({BASE}guide/): Learn how workflows, factories, permissions and updates fit together.

## Examples

- [Garden care]({BASE}examples/garden/): Review stale observations and the 4 °C frost threshold.
- [Print shop]({BASE}examples/shop/): See which paid orders need a proof before packing.
""", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("origin", type=Path)
    parser.add_argument("--candidate", action="store_true", help="Build indexable files locally for review")
    args = parser.parse_args()
    build(args.origin, args.candidate)
