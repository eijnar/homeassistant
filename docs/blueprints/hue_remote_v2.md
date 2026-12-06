# Hue Remote V2: mode/variant scenes

File: [`blueprints/automations/hue_remote_v2.yaml`](../../blueprints/automations/hue_remote_v2.yaml)
Current version: **v0.6.0**

Controls one room's lights with a Philips Hue Dimmer Switch V2 paired through Zigbee2MQTT.
Each room has a **mode** (Natt / Twilight / Dag) and a **variant** (1…n). The variant selects one
of the scenes in the room that carry the label of the current mode.

## Buttons

| Button | Z2M subtype | Action |
|---|---|---|
| On | `on_press` | **Toggle.** If any light in the area is on: turn all off and reset mode/variant to defaults. Otherwise reset to defaults and apply the scene. |
| Hue | `off_press` | **Next variant** (wraps around). Re-applies the scene if lights are on. |
| Up | `up_press` | **Brighter mode** (Natt → Twilight → Dag, stops at Dag), variant reset to 1. |
| Down | `down_press` | **Dimmer mode** (Dag → Twilight → Natt, stops at Natt), variant reset to 1. |

**The latest press wins** (`mode: restart`): a press while the previous one is still running
stops that run and handles the new press. Commands already sent to the lights are not undone.

While the lights are off, Up/Down/Hue only change the helpers. The On button resets them to
the defaults when turning the room on, so those changes have no visible effect.

## Modes, labels and scenes

- **Default mode** comes from the global mode helper (e.g. `input_select.hemmalage`):
  `Dag`, `Twilight`, `Natt` are used as-is, `Morgon` and `Kväll` map to `Twilight`, and
  anything else falls back to `Dag`.
- **Scenes per mode** are every `scene.*` in the target area that has the mode's label,
  sorted by entity ID. Variant *n* is the *n*-th scene; out-of-range variants are clamped.
  Prefix scene IDs (`01_…`, `02_…`) to control the order.

  | Room mode | Label used |
  |---|---|
  | Dag | `Dag` |
  | Twilight | `Morgon` 06:00–11:59, `Kväll` otherwise |
  | Natt | `Natt` |

  There is intentionally **no** `Twilight` label.
- The same scene list is used both for cycling variants (Hue button) and for applying the
  scene, so the number of variants always matches what gets applied.
- If a mode has no matching scenes, a warning is written to the HA system log
  (logger `blueprints.hue_remote_v2`) and nothing is applied.

## Inputs

| Input | Type | Notes |
|---|---|---|
| Remote device | MQTT device | The Z2M remote. Must expose `action` device triggers. |
| Target area | area | Room whose lights and scenes are used. |
| Room mode helper | `input_select` | Options: `Dag`, `Twilight`, `Natt`. |
| Room variant helper | `input_number` | Min 1, max at least the number of scenes per mode. |
| Global mode helper | `input_select` | House-wide mode, e.g. `input_select.hemmalage` (`Morgon/Dag/Kväll/Natt`). |
| Default variant | number (1–10) | Variant used when the room is (re)started. Default `1`. |
| Scene transition | seconds | Passed to `scene.turn_on`. Default `0.4`. |

## Related

- [Hallway welcome lights](hallway_welcome_lights.md) uses the same helpers and scene logic
  (`default_mode`, `scenes_by_mode`) to turn the room on at arrival/sunset. Keep the two
  blueprints' templates in sync.

## Dependencies

- Zigbee2MQTT with MQTT device triggers enabled.
- Scenes assigned to the area and labelled `Dag`, `Morgon`, `Kväll` or `Natt`.

## Updating

After a new version is merged, re-import the blueprint in HA from its raw GitHub URL and choose
to overwrite. Existing automations pick up the change automatically.

## Changelog

- **v0.6.0**: `mode: restart` instead of `single`. With slow lights a run can take several
  seconds (Hallen uppe's Matter-over-Thread bulbs took up to 10 s on 6 Dec 2026 while the Thread
  mesh re-routed), and `single` silently dropped presses made meanwhile. Now the latest press wins.

- **v0.5.0**: The blueprint applies scenes itself with `scene.turn_on`, from the same
  per-mode scene list it uses to count variants (Twilight → Morgon/Kväll label).
  `script.apply_mode_variant_scene_for_area` is no longer required. Mode helper input now
  documents `Dag/Twilight/Natt`. A warning is logged when no scene matches.
  *Correction:* the original v0.5.0 notes claimed the script could not resolve Twilight. That
  was wrong: the script does map Twilight to Morgon/Kväll itself. The change is still valid
  (one scene list for counting and applying, no external dependency), but it was not the fix
  for a script bug. The original cause of the Twilight problem was not identified. Make sure
  HA runs the current version by re-importing after each update (see *Updating*).
- **v0.4.4** and earlier: Twilight mode introduced; scene application via external script.
