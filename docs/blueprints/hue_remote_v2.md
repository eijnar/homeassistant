# Hue Remote V2: mode/variant scenes

File: [`blueprints/automations/hue_remote_v2.yaml`](../../blueprints/automations/hue_remote_v2.yaml)
Current version: **v0.6.0**

Controls one room's lights with a Philips Hue Dimmer Switch V2 paired through Zigbee2MQTT.
Each room has a **mode** (Natt / Twilight / Dag) and a **variant** (1…n). The variant selects one
of the scenes in the room that carry the label of the current mode.

## Buttons

| Button | Z2M subtype | Lights on | Lights off |
|---|---|---|---|
| On | `on_press` | **Off.** The room's mode and variant are kept. | **On** with the room's last mode and scene, if chosen after the global mode last changed; otherwise the global mode and the default variant ([below](#which-scene-on-gives)). |
| Up, short | `up_press_release` | **Brighter mode** (Natt → Twilight → Dag, stops at Dag), variant 1. | **On in Dag**, variant 1. |
| Down, short | `down_press_release` | **Dimmer mode** (Dag → Twilight → Natt, stops at Natt), variant 1. | **On in Natt**, variant 1. |
| Up / Down, hold | `up_hold` / `down_hold` | **Brightness ±10 %** per hold event (about every 0.8 s while held). Holding Down to the bottom turns the lights off. | nothing |
| Hue | `off_press` | **Next scene** (variant) in the current mode, wraps around. | nothing |

- **Short press vs hold:** Up/Down react on release (`*_press_release`), because a hold also
  starts with `*_press`; this way holding dims without also stepping the mode.
- **The latest press wins** (`mode: restart`): a press while the previous one is still running
  stops that run and handles the new press. Commands already sent to the lights are not undone.
- **One command per bulb:** off and dimming go to the area's outermost lights that are on (a light
  that is a member of another area light, HA or Z2M group, is reached through that group).
- **New triggers:** Zigbee2MQTT creates an MQTT device trigger the first time it sees that action.
  The first hold (or first short Up/Down release) after setting up a new remote may be missed;
  after that it works.

### Which scene On gives

The room's mode and variant helpers are its last choice. On compares when they last changed
with when the global mode last changed:

| Situation | On gives |
|---|---|
| Choice made after the global mode last changed (e.g. Up to Dag in Kväll, then off and on again in Kväll) | the room's last mode and scene |
| Global mode changed since (e.g. Kväll → Natt) | the global mode (Morgon/Kväll → Twilight), default variant |
| Just after an HA restart (all helpers get the same timestamp, 5 s margin) | the global mode |

[Hallway welcome lights](hallway_welcome_lights.md) also set the helpers when they light the room,
to the global default, so a remote choice made earlier is replaced by the house's.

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
  | Twilight | the global mode's label when it is `Morgon` or `Kväll`; otherwise (Dag, Natt) `Morgon` 06:00–11:59, `Kväll` the rest of the day |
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

- **v0.6.0**:
  - *On remembers:* the room's last mode and scene are used while the global mode hasn't changed
    since they were chosen; turning off no longer resets them.
  - *Up/Down from off* turn the lights on in Dag / Natt (they used to change the helpers only,
    which On then reset).
  - *Hold Up/Down* dims ±10 % per hold event; short presses now react on release
    (`*_press_release`) so a hold doesn't also step the mode.
  - *Hue button while off* does nothing (it used to step the variant invisibly).
  - *Twilight follows the global mode:* Morgon/Kväll scenes come from `hemmalage` when it is
    Morgon or Kväll, the clock only otherwise.
  - *One command per bulb:* off and dimming target the outermost lights that are on, instead of
    the whole area (the area turn-off sent each Hallen uppe bulb the command up to three times).
  - `mode: restart` instead of `single`: with slow lights a run can take seconds (Hallen uppe's
    Matter-over-Thread bulbs took up to 10 s on 6 Dec 2026 while the Thread mesh re-routed), and
    `single` silently dropped presses made meanwhile. Now the latest press wins.
  - Inputs unchanged.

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
