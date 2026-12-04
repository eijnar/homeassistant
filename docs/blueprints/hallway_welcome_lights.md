# Hallway welcome lights: arrival and sunset

File: [`blueprints/automations/hallway_welcome_lights.yaml`](../../blueprints/automations/hallway_welcome_lights.yaml)
Current version: **v0.1.0**

Lights up a room (used for *Hallen uppe*, the main entrance) when someone comes home after dark,
and at sunset when someone is home. It never changes lights someone has already set.

## Behaviour

| Trigger | Lights come on when… |
|---|---|
| A selected person's state changes to `home` | the sun is below the horizon |
| Sunset (± offset) | at least one selected person is home |

For both triggers, nothing happens if **any** of these is true:

- any light in the target area is already on (someone has set the light: leave it alone)
- guest mode (`input_boolean.gastlage`) is on
- night mode (`input_boolean.nattlage`) is on

Arrivals from `unknown`/`unavailable` (e.g. after an HA restart) are ignored.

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
| People | `person` (multiple) | — | `person.johan_andersson`, `person.annika_gardeman` |
| Target area | area | — | Hallen uppe |
| Room mode helper | `input_select` | — | `input_select.hallen_uppe_mode` |
| Room variant helper | `input_number` | — | `input_number.hallen_uppe_variant` |
| Global mode helper | `input_select` | — | `input_select.hemmalage` |
| Variant to apply | number (1–10) | 1 | 1 |
| Guest mode toggle | `input_boolean` | none | `input_boolean.gastlage` |
| Night mode toggle | `input_boolean` | none | `input_boolean.nattlage` |
| Sunset offset | `HH:MM:SS`, may be negative | `00:00:00` | `00:00:00` |
| Scene transition | seconds | 2 | 2 |

## Notes

- **Sunset vs. global mode:** the scene follows `input_select.hemmalage`. If the
  *Hemläge - Synca läge* automation hasn't switched it to `Kväll` by sunset, the `Dag` scene is
  used. Use a negative sunset offset or adjust the sync automation if that happens.
- **Arrival timing** depends on the phone's presence detection; lights may come on shortly
  before reaching the door.
- **Overlap:** the existing UI automations *Kvällsbelysning inomhus* (sunset) and *Komma hem*
  (arrival) are not part of this repo. If either also turns on Hallen uppe, remove it there to
  avoid double handling.
- The `default_mode` and `scenes_by_mode` templates are duplicated from `hue_remote_v2.yaml`;
  change both blueprints together.

## Changelog

- **v0.1.0**: First version: arrival after dark, sunset when someone is home; skips when lights
  are on or guest/night mode is on.
