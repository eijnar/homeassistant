# Hallway welcome lights: arrival and sunset

File: [`blueprints/automations/hallway_welcome_lights.yaml`](../../blueprints/automations/hallway_welcome_lights.yaml)
Current version: **v0.2.0**

Lights up a room (used for *Hallen uppe*, the main entrance) when the house becomes occupied
after dark, and at sunset when the house is occupied. It never changes lights someone has
already set.

"Occupied" comes from one sensor, `binary_sensor.huset_ar_besatt`, which covers everyone with
access (residents and guests). People are managed there only, never in this automation.

## Behaviour

| Trigger | Lights come on when… |
|---|---|
| House occupied sensor changes `off` → `on` (first person or guest home) | the sun is below the horizon |
| Sunset (± offset) | the house is occupied |

For both triggers, nothing happens if **any** of these is true:

- any light in the target area is already on (someone has set the light: leave it alone)
- night mode (`input_boolean.nattlage`) is on

Only the transition from empty to occupied counts as an arrival. If someone is already home, a
later arrival doesn't trigger it: whoever is home manages the lights. Guests are treated like
residents. Changes from `unknown`/`unavailable` (e.g. after an HA restart) are ignored.

## Which scene is applied

The blueprint uses the same mode/variant logic as [Hue Remote V2](hue_remote_v2.md), so the
result is exactly what pressing **On** on the room's remote would give:

1. The room mode helper is set to the default from the global mode helper
   (`Dag`/`Natt` as-is, `Morgon`/`Kväll` → `Twilight`, anything else → `Dag`).
2. The room variant helper is set to *Variant to apply* (default 1).
3. The scene is the *n*-th `scene.*` in the area with the mode's label (Twilight uses `Morgon`
   06:00–11:59, otherwise `Kväll`), applied with `scene.turn_on`.

Because the helpers are updated too, the remote continues from the same state afterwards: the
Hue button cycles variants, and On turns the lights off.

If no scene matches, a warning is logged (logger `blueprints.hallway_welcome_lights`).

## Inputs

| Input | Type | Default | Hallen uppe setup |
|---|---|---|---|
| House occupied sensor | `binary_sensor` | `binary_sensor.huset_ar_besatt` | default |
| Target area | area | — | Hallen uppe |
| Room mode helper | `input_select` | — | `input_select.hallen_uppe_mode` |
| Room variant helper | `input_number` | — | `input_number.hallen_uppe_variant` |
| Global mode helper | `input_select` | — | `input_select.hemmalage` |
| Variant to apply | number (1–10) | 1 | 1 |
| Night mode toggle | `input_boolean` | none | `input_boolean.nattlage` |
| Sunset offset | `HH:MM:SS`, may be negative | `00:00:00` | `00:00:00` |
| Scene transition | seconds | 2 | 2 |

## Notes

- **Sunset vs. global mode:** the scene follows `input_select.hemmalage`. If the
  *Hemläge - Synca läge* automation hasn't switched it to `Kväll` by sunset, the `Dag` scene is
  used. Use a negative sunset offset or adjust the sync automation if that happens.
- **Arrival timing** depends on the phone's presence detection; lights may come on shortly
  before reaching the door.
- **Overlap:** the UI automations *Kvällsbelysning inomhus* (sunset, via
  `scene.kvallsbelysning_inne`) and *Komma hem* (house occupied) both also turn on
  `light.hallen_uppe_taklampor`. Remove the hallway from that scene and from *Komma hem* so this
  blueprint is the only one handling it.
- The `default_mode` and `scenes_by_mode` templates are duplicated from `hue_remote_v2.yaml`;
  change both blueprints together.

## Updating from v0.1.0

After re-importing, open the automation and save it once. The *People* and *Guest mode* inputs
no longer exist and the new *House occupied sensor* defaults to `binary_sensor.huset_ar_besatt`.

## Changelog

- **v0.2.0**: Presence from one sensor (`binary_sensor.huset_ar_besatt`, residents + guests)
  instead of a list of people, so people are managed in one place. Arrival = house goes from
  empty to occupied. Guest mode no longer blocks the lights; guests are treated like residents.

- **v0.1.0**: First version: arrival after dark, sunset when someone is home; skips when lights
  are on or guest/night mode is on.
