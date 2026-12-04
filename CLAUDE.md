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
3. **Clean up merged branches.** The GitHub repo has *Automatically delete head branches*
   enabled, so the remote branch disappears when its PR is merged. Locally, after a merge:
   ```sh
   git switch main && git pull                 # fetch.prune drops deleted remote branches
   git branch --merged main | grep -vE '^\*|\bmain$' | xargs -r git branch -d
   ```
   For squash-merged PRs git can't detect the merge; delete those with `git branch -D <name>`.

## Repository settings

| Where | Setting | Value |
|---|---|---|
| GitHub → Settings → General → Pull Requests | Automatically delete head branches | on |
| Local clone (`git config`) | `fetch.prune` | `true` |

A fresh clone needs `git config fetch.prune true` set again (it is per clone, not stored in the repo).

## Conventions

- Bump the version in the blueprint `name` when changing its behaviour.
- Never commit tokens, URLs with credentials, or other secrets.
- Presence: use `binary_sensor.huset_ar_besatt` (residents + guests) for "is anyone home". Never
  list `person.*` entities in blueprints or automations; people are managed only in
  *Settings → People*. Guest rooms are marked with the `guest` label. See
  [`docs/presence-and-modes.md`](docs/presence-and-modes.md), and keep it updated when the
  global helpers, their templates or the automations that write them change.
- Scenes decide how lights look, automations decide when: automations apply scenes rather than
  setting levels themselves (exception: Room lights' global brightness helpers). Keep each light in
  one "turn on" automation; `scene.kvallsbelysning_inne` is mood lights only. See
  [`docs/presence-and-modes.md`](docs/presence-and-modes.md#scenes-and-automations).
- The live HA instance is reachable via the `home-assistant` MCP server (see
  `docs/mcp-setup.md`). Use it to check entities, labels, helpers and logs. Ask before calling
  actions that change state.
