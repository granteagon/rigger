# Choose skills once and check them for each project

> Start a new project with my SaaS Startup Blueprint. I want to fix duplicate reservations first.

Use the selected Blueprint to show what the first job needs. In this example choose `code` and `regression`. Show the coding, acceptance and regression skills that match. Leave advertising and motion for later. A request to preview ends here.

## Set up a private profile

Use the installed `python3 -I -B "<skill-directory>/scripts/profiles.py"`. Send literal JSON through stdin. Only the owner can consult personal profiles. For a bundled starter use its file name without the suffix. For a local library entry supply its ID and `--local`. For a bundle handle each starter separately.

1. Read the selected manifest and [check the inventory](advisor.md#look-at-what-they-have). Verify available skills by provider, scope, description and inputs. Include the host plugin catalog. Choose a skill for each relevant capability and explain when to use it. A role may have no match. Never guess a provider from its name or execute an installer.
2. Preview a proposed private draft with `draft saas-startup` and, for example, `{"skills":{"coding-practice":"focus","regression-test":"toolkit:tdd"}}`. These are synthetic IDs. Valid local names can include one plugin prefix. Review the previous and proposed choices. Only upon explicit approval to save this selection, repeat the same command and input with `--apply DIGEST`. A new revision is private to this owner. It never activates skills or alters a workspace. To change it, preview a complete replacement. An empty skills map clears future selections while keeping history.
3. For “my SaaS Startup” use `show saas-startup` with the manifest ID to read the saved profile. Keep all results private. A changed manifest requires a fresh review. A missing profile is an invitation to draft one, never permission to save.

## Preview another project

Run `match saas-startup --mine` with a freshly checked inventory, for example `{"available":["focus","toolkit:tdd"],"overrides":{"coding-practice":"focus"}}`. Supply only relevant verified IDs. Include duplicate names when more than one provider still matches. A project override replaces the preference for this preview. Use null to omit a provider. Respect local removals. For a one-off draft omit `--mine` and pass `skills` in the input instead.

With no activities filter, match all roles for setup. Show missing and ambiguous roles. Hold required gaps, offer alternatives or a smaller workflow, and disclose optional gaps. Recheck access and source questions separately. Pass the verified `skills` map to [setup](setup.md) or [local adoption](exchange.md) for a fresh preview. For repository setup, carry the reviewed role, skill, trigger and evidence check into the private project catalog through [factory setup](factory-lifecycle.md). Show the proposed changes before saving them. Keep all personal choices out of team files. Resolve conflicts with the existing project before changing anything.

## During a task

Use the pinned activity descriptions and project bindings. Select every applicable activity by meaning. A pricing decision and a pricing page involve different work. A still ad needs creative review. A moving ad needs both creative and motion review. An analytics request alone needs neither. Apply relevant project rules throughout.

For a matching current template, supply `activities` to `match` with the project's bindings as `skills` and fresh `available` names. For example `{"activities":["code","regression"],"skills":{"regression-test":"toolkit:tdd"},"available":["toolkit:tdd"]}`. An empty list keeps only required roles. For older pins use the snapshot directly. Combine the listed roles in order, deduplicate and retain required roles. Never replace an existing project's choices with newer personal defaults.

Check the actual skill and instructions before dispatch. Give the specialist just the applicable brief and checks. Report which skills were used, skipped or unavailable and why. A match is a recommendation. It cannot invoke a skill, authorize a service, approve a release or prove work happened.
