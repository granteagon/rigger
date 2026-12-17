# Preview the Rigger site

Run from the repository root with Python 3.9+. The builder requires a new or empty output directory. It generates the homepage, nine documentation chapters and eleven [field guide](../examples/workflows/README.md) pages. The install command comes from the [README](../README.md). Follow the [Content discipline](content.md) and [trial voice](voice.md). Each example has a topic, illustration, evidence link, story headline, opening paragraph and a walkthrough. Follow the existing Markdown structure for a quoted $rigger prompt, an Inside Rigger section, a Sample result and one or more closing notes. Use a list with bold labels in each section. The same source supplies GitHub and the site. Keep the evidence type and the limits of each example clear. The builder escapes the example text and restricts illustration names. Evidence and contribution links point to v1.0.0. Review those links when changing the version.

```sh
preview=$(mktemp -d)
python3 -I -B site/build.py "$preview"
python3 -m http.server 8742 --bind 127.0.0.1 --directory "$preview"
```

Open [the project preview](http://127.0.0.1:8742/rigger/). The default build marks all pages noindex and omits the public guide. JavaScript adds copy buttons and a price review switcher. Without it, all five drafts appear in order. The text and navigation work without it.

## Edit and test the guides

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

The project shares a host with other sites. For this GitHub Pages launch the owner chose to skip the account-wide `/llms.txt`. The project does not control the host root. Record this exception with the release. If the host owner later requests a proposed shared guide, build with `--candidate --account-guide` in an empty directory. Review the separate root file and all its links before any separately authorized publication.

## Launch decision

Review the exact revision and artifact digest. Check the page answers, rendered desktop and phone layouts, external destinations, metadata, canonical links and indexing intent. Inspect the anonymous HTTP responses, robots.txt, X-Robots-Tag and page directives. The site does not use a sitemap. Revisit the guide requirement if the host changes.

After an authorized release, compare the live pages and assets with the candidate. Verify the install, example and contribution paths. Keep the previous artifact for recovery when updating a live site. Site publication is independent of Core tagging and upgrades.
