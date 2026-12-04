# Connecting Claude Code to Home Assistant (MCP)

Claude Code talks to Home Assistant through HA's built-in **Model Context Protocol Server**
integration. Once connected, Claude can read entity states, history and logs, render templates,
and call actions on the entities you expose.

## 1. Enable the MCP Server in Home Assistant

1. **Settings → Devices & services → Add integration → Model Context Protocol Server.**
2. **Settings → Voice assistants → Expose**: pick which entities Claude may see and control.
   Claude only sees exposed entities.

The integration serves MCP (Streamable HTTP) at:

```
https://<your-ha-host>/api/mcp
```

## 2. Add the server to Claude Code

Run from this repository's directory:

```sh
claude mcp add --transport http home-assistant https://<your-ha-host>/api/mcp
```

> **Use the full `/api/mcp` path, not the base URL.** With only `https://<your-ha-host>`,
> Claude Code POSTs to the frontend and fails with `HTTP 405: Method Not Allowed`.
> A request to `/api/mcp` without credentials returning `401` confirms the endpoint exists.

The default scope is `local`: the config lives in `~/.claude.json` and applies to this
project directory only. Use `--scope user` to make it available everywhere. **Do not** use
`--scope project` with a token, as that writes `.mcp.json` into the repo.

## 3. Authenticate

Pick one:

- **OAuth (recommended):** in Claude Code run `/mcp`, choose `home-assistant` → *Authenticate*,
  and log in to Home Assistant in the browser. No token is stored in config.
- **Long-lived access token:** create one under your HA profile → *Security*, then add the
  server with a header instead:

  ```sh
  claude mcp add --transport http home-assistant https://<your-ha-host>/api/mcp \
    --header "Authorization: Bearer <token>"
  ```

Never commit tokens to this repository.

## 4. Verify

```sh
claude mcp list
```

`home-assistant` should show `✔ Connected`. Restart Claude Code so the `mcp__home-assistant__*`
tools load in the session.

## Changing the server

`claude mcp` has no edit command. Remove and re-add:

```sh
claude mcp remove home-assistant
claude mcp add --transport http home-assistant https://<your-ha-host>/api/mcp
```

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| `405 Method Not Allowed` | URL is the base address; append `/api/mcp`. |
| `! Needs authentication` | Run `/mcp` → Authenticate, or add a bearer-token header. |
| `401` | Token is wrong, revoked or truncated. |
| `404` on `/api/mcp` | Integration not added, or a very old HA (SSE only at `/mcp_server/sse`). |
| Entity missing for Claude | Not exposed under *Voice assistants → Expose*. |
