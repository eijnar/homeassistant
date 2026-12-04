# Hallway welcome lights: lit whenever it's dark and someone is home

File: [`blueprints/automations/hallway_welcome_lights.yaml`](../../blueprints/automations/hallway_welcome_lights.yaml)
Current version: **v0.3.0**

Keeps a room lit while it's dark and the house is occupied. Used for *Hallen uppe*: the main
entrance and the critical path to every room, with no motion sensor. Evening scene from sunset or
arrival, Natt scene through the night, Morgon scene when people get up in the dark, off at sunrise.

"Occupied" comes from one sensor, `binary_sensor.huset_ar_besatt`, which covers everyone with
access (residents and guests). People are managed there only, never in this automation.

## Behaviour

All triggers require the house to be occupied (arrival makes it occupied).

| Trigger | Condition | Result |
|---|---|---|
| House occupied sensor `off` → `on` (first person or guest home) | dark, room off, Nattläge off | current mode's scene |
| Sunset (± offset) | room off, Nattläge off | current mode's scene (Kväll) |
| Global mode → **Natt** (Nattläge on for 30 s) | always, also if the room is on | **Natt scene**, after *Delay before the Natt scene* (10 s) |
| Global mode leaves **Natt** (Nattläge off) | dark | new mode's scene: **Morgon** after *Morgon från*, Kväll before |
| Global mode changes otherwise (e.g. Kväll → Morgon at *Morgon från*) | dark, room off | new mode's scene |
| **Sunrise** | — | off, by *Turn off lights at sunrise* (the hallway ceiling is labelled Kvällslampor) |

Why the Natt cases ignore the "room on" rule: Nattläge is an explicit "the house is going to
sleep", and leaving it means people are up. The other triggers never change a light someone has
set.

**At Nattläge** the house's all-off (`script.lampor`, run by *Lampor - Nattläge*) turns the hallway
off first; after the delay this blueprint applies the Natt scene. Expect the hallway to be dark for
about 10 s. In summer the Natt scene is applied even if it's still light outside; sunrise turns it
off.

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
| Delay before the Natt scene | seconds (0–60) | 10 | 10 |
| Sunset offset | `HH:MM:SS`, may be negative | `00:00:00` | `00:00:00` |
| Scene transition | seconds | 2 | 2 |

## Setup for Hallen uppe

- `light.hallen_uppe_taklampor` is **not** in `scene.kvallsbelysning_inne`: this blueprint is the
  only automation turning the hallway on.
- `light.hallen_uppe_taklampor` has the **Kvällslampor** label, so *Turn off lights at sunrise*
  turns it off (see [presence and modes](../presence-and-modes.md#sunrise-automationturn_off_lights_at_sunrise)).
  It is **not** labelled Nattlampor: that would also keep it on when the house is left.
- Each mode needs a working scene in the area: `scene.01_hallen_uppe_daglage` (Dag),
  `scene.01_hallen_uppe_morgon` (Morgon), `scene.01_hallen_uppe_kvallslage_default` /
  `scene.02_hallen_uppe_mysigare_ljus` (Kväll), `scene.01_hallen_uppe_nattlage_default` (Natt).

## Notes

- **Sunset vs. global mode:** the scene follows `input_select.hemmalage`, which *Hemläge* sets to
  Kväll 30 min before sunset, so the sunset trigger always gets the Kväll scene.
- **Arrival timing** depends on the phone's presence detection; lights may come on shortly
  before reaching the door.
- **One owner:** if another automation or scene also turns the hallway on (as
  `scene.kvallsbelysning_inne` did at sunset), this blueprint sees the light as already on and
  skips, so the room's mode/variant helpers aren't reset and the remote continues from a stale
  mode. Keep the hallway out of other automations.
- **Known issue (Dec 2026):** `scene.01_hallen_uppe_nattlage_default` and
  `scene.01_hallen_uppe_morgon` reference light entities that no longer exist (old IDs from before
  the lights were renamed), so they light nothing, also from the Hue remote. Re-save them with the
  current lights (`light.hallen_uppe_taklampa_dorren_1…3`, `light.hallen_uppe_taklampa_sovrummet_1…3`
  or the two group lights).
- The `default_mode` and `scenes_by_mode` templates are duplicated from `hue_remote_v2.yaml`;
  change both blueprints together.

## Updating

Re-import the blueprint, then open the automation and save it once.

From **v0.1.0**: the *People* and *Guest mode* inputs no longer exist; remove them (⋮ → *Edit in
YAML*) and save. The *House occupied sensor* defaults to `binary_sensor.huset_ar_besatt`.

From **v0.2.0**: nothing to change; *Delay before the Natt scene* defaults to 10 s.

## Changelog

- **v0.3.0**: Keeps the room lit through the whole dark period. New trigger on the global mode:
  Natt → Natt scene (after a delay, also if the room is on); leaving Natt in the dark → the new
  mode's scene (Morgon); other mode changes in the dark → the new scene if the room is off.
  Sunrise turn-off is left to the house's sunrise automation (Kvällslampor label).

- **v0.2.0**: Presence from one sensor (`binary_sensor.huset_ar_besatt`, residents + guests)
  instead of a list of people, so people are managed in one place. Arrival = house goes from
  empty to occupied. Guest mode no longer blocks the lights; guests are treated like residents.

- **v0.1.0**: First version: arrival after dark, sunset when someone is home; skips when lights
  are on or guest/night mode is on.
