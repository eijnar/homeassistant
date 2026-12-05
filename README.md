# Home Assistant blueprints

Automation blueprints for my Home Assistant installation (Home Assistant OS).

| Blueprint | File | Docs |
|---|---|---|
| Hue Remote V2: mode/variant scenes per room | [`blueprints/automations/hue_remote_v2.yaml`](blueprints/automations/hue_remote_v2.yaml) | [docs/blueprints/hue_remote_v2.md](docs/blueprints/hue_remote_v2.md) |
| Hallway welcome lights: lit while dark outside Nattläge (arrival, sunset, morning), off at sunrise | [`blueprints/automations/hallway_welcome_lights.yaml`](blueprints/automations/hallway_welcome_lights.yaml) | [docs/blueprints/hallway_welcome_lights.md](docs/blueprints/hallway_welcome_lights.md) |
| Room lights: door / motion / wasp-in-a-box + manual override | [`blueprints/automations/room_lights.yaml`](blueprints/automations/room_lights.yaml) | [docs/blueprints/room_lights.md](docs/blueprints/room_lights.md) |
| ~~Room lights: door, night mode and optional occupancy~~ (deprecated, use Room lights) | [`blueprints/automations/door_activated_lights.yaml`](blueprints/automations/door_activated_lights.yaml) | [docs/blueprints/door_activated_lights.md](docs/blueprints/door_activated_lights.md) |

## Installing a blueprint

In Home Assistant go to **Settings → Automations & scenes → Blueprints → Import blueprint**
and paste the raw GitHub URL of the YAML file, for example:

```
https://raw.githubusercontent.com/eijnar/homeassistant/main/blueprints/automations/hue_remote_v2.yaml
```

To pick up a newer version, re-import from the same URL; HA asks whether to overwrite.
Then create an automation from the blueprint and fill in the inputs described in its docs page.

## Dashboards

| Dashboard | Config | Docs |
|---|---|---|
| Hem: house scenes, a pop-up per room with its scenes and lamp sliders, dark *Glöd* theme | [`dashboards/hem.yaml`](dashboards/hem.yaml), [`themes/glod.yaml`](themes/glod.yaml) | [docs/dashboards.md](docs/dashboards.md) |

## Setup

- [Connecting Claude Code to Home Assistant (MCP)](docs/mcp-setup.md): ha-mcp inside HA, so Claude can read and (with your OK) edit HA config
- [Presence, guests and house modes](docs/presence-and-modes.md): the global helpers every automation reads
- [Migrating rooms to Room lights](docs/room-lights-migration.md): per-room YAML, order, tests and cleanup

## Contributing

See [CLAUDE.md](CLAUDE.md) for the workflow: every change goes on its own branch from `main`
and is merged by pull request, with documentation updated in the same change.
