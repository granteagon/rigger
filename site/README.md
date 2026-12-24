# Preview the Rigger site

Run from the repository root with Python 3.9+. The builder requires a new or empty output directory. It generates the homepage, nine documentation chapters and eleven [field guide](../examples/workflows/README.md) pages. The install command comes from the [README](../README.md). Follow the [Content discipline](content.md) and [trial voice](voice.md). Each example has a topic, illustration, evidence link, story headline, opening paragraph and a walkthrough. Follow the existing Markdown structure for a quoted $rigger prompt, a Sample result, one or more review notes and an Inside Rigger section. Separate the request from its sample notes with a blank quoted line (`>`). Copy should include both. Use a list with bold labels in each section. The same source supplies GitHub and the smaller exercise on each team page. Edit the fictional team stories in [stories.json](stories.json). Match each key to the exercise illustration name. Give each handoff a pair of agents, a named source, a sample record and the action it prompts. Show how the next agent uses that work. Keep the remembered check, owner decision and sample result distinct from the smaller exercise. Keep the evidence type and the limits of each example clear. The builder escapes the example text and restricts illustration names. Evidence links use the version in `skills/rigger/core.json`. Check the tag before publishing. The contributor guide follows the default branch. The Blueprints chapter lists the new 1.4 starters separately and offers Content Team as an exchange file built from the packaged manifest, fixture and credit. Review those links when changing the version.

```sh
preview=$(mktemp -d)
python3 -I -B site/build.py "$preview"
python3 -m http.server 8742 --bind 127.0.0.1 --directory "$preview"
```

Open [the project preview](http://127.0.0.1:8742/rigger/). The default build marks all pages noindex and omits the public guide. Check that the opening explains Rigger without the examples. Try both trial decisions in the price demo. Switch between Desktop and Terminal before approving. Confirm that the final message respects the selected price or requires consent. Check the billing and support records after you change your answer and reset. Follow **Play Prompt Panic** to the character game. The builder packages the game from [its standalone source](../prototypes/prompt-panic/README.md). Check that the silent demo waits until it comes into view. Choose a character on a phone, scroll away and resume. Try Rigger, check the automatic congratulations at 12 lights and play again as a different character. Check that both **Get Rigger** and **Skip to installation** bypass the game. Expand **See how one edit changes two sample posts** or open Quickstart. In the social team example, update X and LinkedIn separately without Rigger. With Rigger, apply one edit to both posts. Check that each mode keeps its own edits and resets. Verify the drafts and the underlying study remain readable without JavaScript. Compare the packing decisions with the [saved study](../examples/learning-study/README.md). Check the copy buttons and the five price reviews in the disciplines chapter. Without JavaScript, the price scenario and all five guide reviews should remain readable.

## Edit an illustrated handoff

Each team story uses three handoffs and a result. In [stories.json](stories.json), give each handoff a short caption and a graphic from [illustrations.svg](illustrations.svg). The map’s `applies_to` value selects which handoff uses the saved check, counting from 1. On a phone, the check appears immediately before that handoff. The owner’s decision precedes the result.

Draw each scene in a 160 by 120 view. The builder includes the required artwork in the page so it also works in a local preview. Keep each decision understandable from the captions alone. The source records and smaller exercise open independently.

## Edit and test the guides

For each individual starter, include one `{{review:NAME}}` marker in its catalog row. The build replays the packaged examples and renders the matching Board decisions. Check the levels, limits and disclosures at both widths.

The first two lines of each chapter in `guide/` are its title and direct answer. The rest is trusted HTML. Put plain text prompts in `<pre>` elements to get copy controls. A link beginning with `@` points into the pinned release. Keep chapter order in `GUIDES` in the builder. Check the generated guide links after changing any heading or summary.

Run `python3 -I -B site/replay.py` to verify the audiences in the illustrative launch. It uses `launch.json` and disposable Core state. Expect no initial readers, then checkout, page, ad, design and reply, then none after revocation. Only the support reply needs review on resume. The budget job never received the pricing decision.

## Refresh link previews

Every page includes Open Graph and large-image card metadata in its HTML. The site build copies the committed 1200 × 630 PNGs from [social](social/). It needs no network connection, Node installation or image library.

After adding a page or changing a title, chapter order or illustration, regenerate the previews from the repository root. The [renderer](cards.cjs) uses Node.js 22+, the existing SVG artwork and Inter ExtraBold. Install its tools in a temporary directory.

```sh
tools=$(mktemp -d)
npm install --prefix "$tools" --ignore-scripts @resvg/resvg-js@2.6.2 @expo-google-fonts/inter@0.4.3
NODE_PATH="$tools/node_modules" node site/cards.cjs
```

Review the changed PNGs at thumbnail size and commit them with the page edits. The public build fails when an image is missing. After publishing, check each page’s `og:image` URL for a direct PNG response under the project path.

## Review an indexable candidate

```sh
candidate=$(mktemp -d)
python3 -I -B site/build.py "$candidate" --candidate
python3 -B -m unittest discover -s tests -p test_site.py -v
```

Publish only the contents of the generated `rigger/` directory, including its empty `.nojekyll`, to the root of the project’s dedicated `gh-pages` branch. The canonical destination is [Rigger](https://granteagon.github.io/rigger/). Leave account-level settings, other projects and the source branch separate.

The public build serves a Rigger-only guide at [the project root](https://granteagon.github.io/rigger/llms.txt). Its links point to indexable pages. The standalone game is excluded from search because the homepage already embeds it.

The project shares a host with other sites. For this GitHub Pages launch the owner chose to skip the account-wide `/llms.txt`. The project does not control the host root. Record this exception with the release. If the host owner later requests a proposed shared guide, build with `--candidate --account-guide` in an empty directory. Review the separate root file and all its links before any separately authorized publication.

## Launch decision

Review the exact revision and artifact digest. Check the page answers, rendered desktop and phone layouts, external destinations, metadata, canonical links and indexing intent. Inspect the anonymous HTTP responses, robots.txt, X-Robots-Tag and page directives. The site does not use a sitemap. Revisit the guide requirement if the host changes.

After an authorized release, compare the live pages and assets with the candidate. Verify the install, example and contribution paths. Keep the previous artifact for recovery when updating a live site. Site publication is independent of Core tagging and upgrades.

## Test the interactive examples

Build a local preview as above. Use Node.js 22.13 or newer. Install the DOM test library in a temporary directory.

```sh
tools=$(mktemp -d)
npm install --prefix "$tools" --ignore-scripts jsdom@27
RIGGER_PREVIEW="$preview" GAME_FILE="$preview/rigger/prompt-panic.html" NODE_PATH="$tools/node_modules" node --test tests/test_demo.cjs prototypes/prompt-panic/test.cjs
```

Check the rendered page at phone and desktop widths. Switch views during the conversation, change the trial decision, approve the simulated release and start over. Check keyboard focus, transcript scrolling and both trial outcomes. Read the large headings without the small labels. Each should make sense on its own.
