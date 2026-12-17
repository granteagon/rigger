# Preview the Rigger site

Run from the repository root with Python 3.9+. The builder requires a new or empty output directory. It generates the homepage, eight documentation chapters and seven [field guide](../examples/workflows/README.md) pages. The install command comes from the [README](../README.md). Keep the seven example sections and their five labels in order. The builder escapes the example text and restricts illustration names. Evidence and contribution links point to v1.0.0. Review those links when changing the version.

```sh
preview=$(mktemp -d)
python3 -I -B site/build.py "$preview"
python3 -m http.server 8742 --bind 127.0.0.1 --directory "$preview"
```

Open [the project preview](http://127.0.0.1:8742/rigger/). The default build marks all pages noindex and omits the public guide. JavaScript adds copy buttons and a launch example switcher. Without it, all five drafts appear in order. The text and navigation work without it.

## Edit and test the guides

The first two lines of each chapter in `guide/` are its title and direct answer. The rest is trusted HTML. Put plain text prompts in `<pre>` elements to get copy controls. A link beginning with `@` points into the pinned release. Keep chapter order in `GUIDES` in the builder. Check the generated guide links after changing any heading or summary.

Run `python3 -I -B site/replay.py` to verify the audiences in the illustrative launch. It uses `launch.json` and disposable Core state. Expect no initial readers, then positioning, page, ad, reply and segment, then none after revocation. Only the sales reply needs review on resume. The budget job never received the shipping policy.

## Review an indexable candidate

```sh
candidate=$(mktemp -d)
python3 -I -B site/build.py "$candidate" --candidate
python3 -B -m unittest discover -s tests -p test_site.py -v
```

This only builds local files. The proposed canonical base is `https://granteagon.github.io/rigger/`. Only the contents of the generated `rigger/` directory belong in the project Pages artifact. The sibling `llms.txt` requires separate control of the host root. A copy under the project path cannot satisfy that requirement. If the host already serves other projects, coordinate a combined guide with the host owner. Preserve existing crawler policy. No root robots rules, domain bindings or deployment workflow are included.

The test serves a disposable loopback origin with the proposed host header, direct UTF-8 text for the root guide and no extra crawler headers. It verifies internal links, assets, fragments, metadata and every guide destination. That local model cannot establish actual Pages routing. The site does not use a sitemap.

## Launch decision

Keep publication on hold until the owner confirms the canonical host, routing and publication scope. If the host changes, update the base, rebuild and repeat the checks. Record the commit and artifact digest, intended indexing, rendered desktop and phone results, external destinations and owner in the release review. Inspect titles, descriptions, canonicals, page answers and source evidence. Check the anonymous HTTP status and headers including X-Robots-Tag, robots.txt, page directives and bot-specific controls. Verify a direct 200 and UTF-8 text or Markdown at the actual host root `/llms.txt`, then check its content and every linked canonical destination. A failed or unverified root needs a HOLD or an explicit owner exception with reason and scope.

After separate launch authorization, repeat those requests live, compare the deployed guide to the reviewed bytes and verify the install, example and contribution paths. If the release fails, restore the previous site artifact and corresponding root guide under the host owner's release process. Site publication is independent of Core tagging and upgrades.
