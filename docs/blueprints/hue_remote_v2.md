# Hue Remote V2: mode/variant scenes

File: [`blueprints/automations/hue_remote_v2.yaml`](../../blueprints/automations/hue_remote_v2.yaml)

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

While the lights are off, Up/Down/Hue only change the helpers. The On button resets them to
the defaults when turning the room on, so those changes have no visible effect.

## Modes and scene labels

- **Default mode** comes from the global mode helper (e.g. `input_select.hemmalage`):
  `Dag`, `Twilight`, `Natt` are used as-is, `Morgon` and `Kväll` map to `Twilight`, and
  anything else falls back to `Dag`.
- **Twilight** is resolved by time of day when picking scenes: 06:00–11:59 → `Morgon`,
  otherwise `Kväll`.
- Scenes are found by **area + label**: every `scene.*` in the target area that has the label
  matching the effective mode (`Dag`, `Morgon`, `Kväll`, `Natt`). They are sorted by entity
  ID, and variant *n* is the *n*-th scene.

## Inputs

| Input | Type | Notes |
|---|---|---|
| Remote device | MQTT device | The Z2M remote. Must expose `action` device triggers. |
| Target area | area | Room whose lights and scenes are used. |
| Room mode helper | `input_select` | Options must include `Natt`, `Twilight`, `Dag`. |
| Room variant helper | `input_number` | Min 1, max at least the number of scenes per mode. |
| Global mode helper | `input_select` | House-wide mode, e.g. `input_select.hemmalage`. |
| Default variant | number (1–10) | Variant used when the room is (re)started. Default `1`. |
| Scene transition | seconds | Passed to the apply script. Default `0.4`. |

## Dependencies

- **`script.apply_mode_variant_scene_for_area`**: not part of this repo, lives in the HA config.
  Called with `area_name`, `mode_helper`, `variant_helper` and `transition`; it resolves and
  activates the scene for the room's current mode/variant.
- Zigbee2MQTT with MQTT device triggers enabled.
- Scenes assigned to the area and labelled per mode.

## Known issues

- The *Room mode helper* input description still lists `Dag/Morgon/Kväll/Natt`, but the
  blueprint cycles `Natt/Twilight/Dag`. Use the latter as the helper's options.
- The "next variant" logic resolves Twilight to Morgon/Kväll itself. If the apply script
  doesn't do the same, the variant count and the applied scene can disagree.
