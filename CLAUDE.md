# Working in this repo

Home Assistant automation blueprints, imported into HA from their raw GitHub URLs
(see [README.md](README.md)).

## Rules

1. **Document everything.** New blueprints, fixes, behaviour changes and setup steps are
   documented. Update the docs in the **same** change that alters behaviour:
   - `README.md`: blueprint index and general setup links
   - `docs/blueprints/<blueprint>.md`: one page per blueprint (behaviour, inputs, dependencies, known issues)
   - `docs/*.md`: setup guides (e.g. [`docs/mcp-setup.md`](docs/mcp-setup.md))
2. **One branch and PR per change.** Branch from an up-to-date `main`
   (`git switch main && git pull && git switch -c <topic>`), push, and open a PR to `main`.
   Never commit directly to `main`.

## Conventions

- Bump the version in the blueprint `name` when changing its behaviour.
- Never commit tokens, URLs with credentials, or other secrets.
- The live HA instance is reachable via the `home-assistant` MCP server (see
  `docs/mcp-setup.md`). Use it to check entities, labels, helpers and logs. Ask before calling
  actions that change state.
