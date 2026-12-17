# Rigger changes

## 0.1.0 (2026-12-16)

- Ask for `$rigger version` to see the installed Core version and the factory format it understands. The check works offline and leaves active work alone.
- Personal commands and standards can live in a private file outside the installed package. See [installation and migration](docs/install.md#personal-extensions).
- Factory contract 2 remains current. No factory migration is required. Existing unversioned installations need a manual comparison before replacement, especially if the installed skill contains custom instructions.
- Subscribe through **Watch → Custom → Releases** on GitHub. Automatic updates and in-session update notices are still planned.

## Earlier builds

Identify earlier installations by Git revision. The builder already supported private and team workflows, specialist memory, reference sources and explicit factory upgrades.
