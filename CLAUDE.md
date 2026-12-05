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
  one "turn on" automation. Evening and night lighting are the scenes labelled **Kvällsbelysning**
  and **Nattbelysning** (labels go on scenes, not lights); `scene.kvallsbelysning_inne` is mood
  lights only. See [`docs/presence-and-modes.md`](docs/presence-and-modes.md#scenes-and-automations).

## Working in the live HA instance

The live HA instance is reachable via the `ha-mcp` MCP server (see
[`docs/mcp-setup.md`](docs/mcp-setup.md)), which can read and edit HA's configuration.

- **Reading is free:** entities, labels, helpers, automations, scripts, scenes, logs, traces,
  templates.
- **Every change needs an OK first.** This covers config edits, label and registry changes,
  deletions, and actions that change state. Show the exact change (YAML, or a before/after diff
  for edits) and wait for the user's OK. Approval covers only the change that was shown.
- **Backups:** ha-mcp backs up each edited automation, script, scene, helper and dashboard by
  itself. Labels, registry changes and deletions have no automatic backup: before larger or
  irreversible changes, ask whether the user wants a full HA backup first.
- **Verify** each change after writing it (read it back, test templates, check traces or the log).
- **Document** HA-side changes like repo changes (rule 1), e.g. in
  [`docs/presence-and-modes.md`](docs/presence-and-modes.md), in a docs PR.
- `person.ha_mcp` is ha-mcp's service account. Never give it a device tracker.
