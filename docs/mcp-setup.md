# Connecting Claude Code to Home Assistant (MCP)

Claude Code talks to Home Assistant through **ha-mcp**, which runs inside HA as the **HA-MCP**
integration. With it Claude can:
- read states, history, logs and automation traces, and render templates;
- create and edit automations, scripts, scenes, helpers and labels;
- change the entity, device and area registries, e.g. assign labels.

How Claude may use it in this repo (show the change, wait for an OK) is in
[`CLAUDE.md`](../CLAUDE.md).

**Run only one ha-mcp server per HA.** Every computer connects to the same integration URL. Don't
also run a local `uvx ha-mcp` against the same HA.

## 1. Install HA-MCP in Home Assistant

Requires HA **2026.12** or later.

1. **Install:** *Settings → Marketplace*, search **HA-MCP**, install, then restart HA.
2. **Create a service account:** *Settings → People → Add person*, e.g. "HA-MCP", with
   **Allow login**, **Local access only** and **Administrator** on. Don't use your own login, so
   changes made through ha-mcp show up in the logbook under this user. HA-MCP signs in once,
   creates its own long-lived token ("HA-MCP Server") and doesn't keep the password.

   This also creates **`person.ha_mcp`**. It has no device tracker, so its state is `unknown` and it
   never counts as home. **Never give it a device tracker**: it would then count in
   `binary_sensor.anvandare_hemma` (see [presence and modes](presence-and-modes.md#presence)).
3. **Add the integration:** *Settings → Devices & services → Add integration → HA-MCP →
   HA-MCP Server*, and sign in with the service account. Settings:
   - **Remote access:** on, with **Home Assistant sign-in**.
   - **External URL:** `https://<your-ha-host>`, **without a port** (a port breaks remote clients).
   - **Network access:** *this machine only*. Clients connect over HTTPS through the external
     URL, so no unencrypted port is opened on the local network.
4. **Turn it on:** on the *HA-MCP Server* device page, switch **Access** on (it's off by default).
   Leave **Read Only Mode** off to allow edits; switch it on to make every client read-only.
5. **Copy the connect URL** from *HA-MCP Server → Configure*:
   `https://<your-ha-host>/api/webhook/mcp_<id>`. Not the `/api/mcp` URL under
   *Settings → System → AI*: that is HA's built-in MCP server (see [below](#built-in-mcp-server-not-used)).

6. **File & YAML Tools** (added 5 Dec 2026): *Settings → Devices & services → HA-MCP → Add entry →
   HA-MCP File & YAML Tools*. Tick the **LLM API** option for the file tools, then reload the
   *HA-MCP Server* entry and reconnect in Claude Code (`/mcp` → `ha-mcp` → Reconnect). Claude then
   has `ha_read_file`, `ha_list_files`, `ha_write_file`, `ha_delete_file`, `ha_config_get_yaml`
   and `ha_config_set_yaml`. Used for theme files (`themes/`); every write still needs your OK
   (see [CLAUDE.md](../CLAUDE.md)).
   - Writes are limited to `www/`, `themes/`, `custom_templates/` and `dashboards/`, plus an
     allowlist of top-level keys in `configuration.yaml` and packages.
   - ha-mcp never writes `homeassistant:`, `http:`, `frontend:` or `lovelace:`: edit those by
     hand (File editor app).

Don't add a second **HA-MCP Server** entry: that starts a second server.

## 2. Add the server to Claude Code

Run from this repository's directory:

```sh
claude mcp add --transport http ha-mcp https://<your-ha-host>/api/webhook/mcp_<id>
```

The default scope is `local`: the config lives in `~/.claude.json` and applies to this project
directory only. **Do not** use `--scope project`, which writes `.mcp.json` with the URL into the
repo.

Keep the URL private (out of commits, issues and screenshots). With *Home Assistant sign-in* the
URL alone doesn't grant access. In *Secret URL* mode the URL **is** the key: if it leaks, generate a
new one under *Configure*.

## 3. Authenticate

In Claude Code run `/mcp`, choose `ha-mcp` → *Authenticate*, and sign in to HA in the browser with
**your own** admin account. The service account is local-only, so it can't sign in through the
external URL. Changes are still made in HA with HA-MCP's own token.

## 4. Verify

```sh
claude mcp list
```

`ha-mcp` should show `✔ Connected`. Restart Claude Code (`/restart`) so the `mcp__ha-mcp__*`
tools load in the session.

## Other computers

Run the same `claude mcp add` with the same URL and authenticate with `/mcp`. Remove any older
local ha-mcp or `home-assistant` entry there (`claude mcp remove <name>`).

## Undo and backups

- **Per-edit backups:** before each edit of an automation, script, scene, helper or dashboard,
  ha-mcp saves the old version (`/config/.ha_mcp/backups`). Claude can list, diff and restore them
  (`ha_manage_backup`, scope `edits`) without restarting HA.
- **Not covered by per-edit backups:** labels, the entity/device/area registries and deletions of
  entities. Before larger or irreversible changes, Claude asks whether you want a full HA backup
  first.
- **Read Only Mode** (device page) blocks every write at once.

## Changing the server

`claude mcp` has no edit command. Remove and re-add:

```sh
claude mcp remove ha-mcp
claude mcp add --transport http ha-mcp https://<your-ha-host>/api/webhook/mcp_<id>
```

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| `! Needs authentication` | Run `/mcp` → `ha-mcp` → Authenticate. |
| Sign-in fails with the service account | It's local-only: sign in with your own admin account. |
| `✔ Connected` but no `mcp__ha-mcp__*` tools | Restart Claude Code. |
| Writes refused | **Read Only Mode** is on, or **Access** is off, on the *HA-MCP Server* device. |
| Warning: "File & YAML Tools entry is not set up" | Add the entry, see step 6. |
| File tools (`ha_read_file`, `ha_write_file`, …) missing after adding the entry | Tick **LLM API** for the file tools in the entry, reload the *HA-MCP Server* entry, then `/mcp` → `ha-mcp` → Reconnect. A reconnect before the reload keeps the old tool list. |
| `ha_call_service` refuses `ha_mcp_tools.*` | Intended: use the file tools above instead. |

## Built-in MCP server (not used)

HA also ships a **Model Context Protocol Server** integration, served at
`https://<your-ha-host>/api/mcp` with OAuth. It only sees entities exposed under
*Settings → Voice assistants → Expose*, and can't edit automations, scenes or labels. This repo
used it until 5 Dec 2026; ha-mcp replaced it. If you ever add it to Claude Code, use the full
`/api/mcp` path: the base URL fails with `HTTP 405: Method Not Allowed`.
