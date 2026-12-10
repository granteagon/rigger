# Installation

You can install the builder in one project. The Click replay is independent of the agent client and needs only the checkout and its test tools.

## With the skills CLI

From the root of your target repository, run:

```sh
npx skills add granteagon/shop-traveler --skill code-factory-builder -a codex
```

This uses the third-party skills CLI. For its Node.js requirements and other supported clients, see the [CLI documentation](https://github.com/vercel-labs/skills). The skill itself is Markdown. You can also copy its complete folder directly.

## By hand

Clone Shop Traveler in a separate directory. In your target repository, run the following with the path to that clone. The final command copies only when the destination does not already exist.

```sh
mkdir -p .agents/skills
test ! -e .agents/skills/code-factory-builder && cp -R /path/to/shop-traveler/skills/code-factory-builder .agents/skills/
```

For an existing installation, compare both the skill and its reference with the new version before updating. For another agent client, copy the complete folder into that client's documented skill-discovery directory.

## Check the installation

Open a new project session. Select `code-factory-builder` in the skill picker or explicitly ask to use it. A first request can be “Design a delivery factory for this repository. Show the phase contract and identify the release trigger.” To create the files, ask the agent to scaffold the factory in the target repository.

| Symptom | What to check |
| --- | --- |
| The builder is missing | Confirm the session opened in the target repository and that the skill directory contains `SKILL.md` and the complete `references/` directory. Restart the project session after installation. |
| The agent begins working on a ticket during setup | Specify that the deliverable is the factory skill and run-folder contract. When ready, invoke the generated skill with the ticket, or pass it to the builder to route to an existing factory. |
| A gate is listed but never executes | Check its mechanism in the generated contract. Mark it instructional until a corresponding hook or required CI check is configured and tested. |

[Read the skill source](../skills/code-factory-builder/SKILL.md) · [Run the Click example](../examples/click/README.md)
