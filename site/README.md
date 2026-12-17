# Preview the Rigger site

Run from the repository root with Python 3.9+. The builder requires a new or empty output directory. It generates the homepage, eight documentation chapters and seven [field guide](../examples/workflows/README.md) pages. The install command comes from the [README](../README.md). Follow the [Content discipline](content.md) and [trial voice](voice.md). Each example has a topic, illustration, evidence link, story headline, opening paragraph and a walkthrough. Follow the existing Markdown structure for a quoted $rigger prompt, an Inside Rigger section, a Sample result and one or more closing notes. Use a list with bold labels in each section. The same source supplies GitHub and the site. Keep the evidence type and the limits of each example clear. The builder escapes the example text and restricts illustration names. Evidence and contribution links point to v1.0.0. Review those links when changing the version.

```sh
preview=$(mktemp -d)
python3 -I -B site/build.py "$preview"
python3 -m http.server 8742 --bind 127.0.0.1 --directory "$preview"
```

Open [the project preview](http://127.0.0.1:8742/rigger/). The default build marks all pages noindex and omits the public guide. JavaScript adds copy buttons and a launch example switcher. Without it, all five drafts appear in order. The text and navigation work without it.

## Edit and test the guides

The first two lines of each chapter in `guide/` are its title and direct answer. The rest is trusted HTML. Put plain text prompts in `<pre>` elements to get copy controls. A link beginning with `@` points into the pinned release. Keep chapter order in `GUIDES` in the builder. Check the generated guide links after changing any heading or summary.

Run `python3 -I -B site/replay.py` to verify the audiences in the illustrative launch. It uses `launch.json` and disposable Core state. Expect no initial readers, then positioning, page, ad, reply and segment, then none after revocation. Only the sales reply needs review on resume. The budget job never received the product decision.

## Review an indexable candidate

```sh
candidate=$(mktemp -d)
python3 -I -B site/build.py "$candidate" --candidate
python3 -B -m unittest discover -s tests -p test_site.py -v
```

The build creates two separate publishing artifacts on disk. It makes no network requests.

| Source in the candidate | GitHub Pages repository | Public destination |
| --- | --- | --- |
| Contents of `rigger/`, including `.nojekyll` | `granteagon/rigger` | [Rigger](https://granteagon.github.io/rigger/) |
| Only `llms.txt` and an empty `.nojekyll` | `granteagon/granteagon.github.io` | [Shared guide](https://granteagon.github.io/llms.txt) |

Use the root of a dedicated `gh-pages` branch in each repository. Keep the project files out of the account repository. Keep the guide at the account root. Review the current host guide against the generated copy before an update. Preserve other projects’ entries, including the [support site](https://granteagon.github.io/what-a-loser-support/), and check each external destination directly. Coordinate any new account entries with the host owner. Neither artifact sets crawler policy, changes domains or runs a custom deployment workflow.

The test serves a disposable loopback origin with the proposed host header, direct UTF-8 text for the root guide and no extra crawler headers. It verifies internal links, assets, fragments, metadata and every guide destination. That local model cannot establish actual Pages routing. The site does not use a sitemap.

## Launch decision

Keep publication on hold until the owner confirms the canonical host, routing and publication scope. If the host changes, update the base, rebuild and repeat the checks. Record the commit and artifact digest, intended indexing, rendered desktop and phone results, external destinations and owner in the release review. Inspect titles, descriptions, canonicals, page answers and source evidence. Check the anonymous HTTP status and headers including X-Robots-Tag, robots.txt, page directives and bot-specific controls. Verify a direct 200 and UTF-8 text or Markdown at the actual host root `/llms.txt`, then check its content and every linked canonical destination. A failed or unverified root needs a HOLD or an explicit owner exception with reason and scope.

After separate launch authorization, repeat those requests live, compare the deployed guide to the reviewed bytes and verify the install, example and contribution paths. If the release fails, restore the previous site artifact and corresponding root guide under the host owner's release process. Site publication is independent of Core tagging and upgrades.
