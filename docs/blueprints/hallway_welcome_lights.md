# Hallway welcome lights: lit while dark and someone is there, Nattläge off

File: [`blueprints/automations/hallway_welcome_lights.yaml`](../../blueprints/automations/hallway_welcome_lights.yaml)
Current version: **v0.8.1**

Two ways to run it:

- **With motion sensors** (Hallen uppe since v0.8.0): the room is lit only while someone is in
  it and it's dark (sun down, or optionally a light sensor below a threshold), never in Nattläge. See
  [With motion sensors](#with-motion-sensors).
- **Without motion sensors**: keeps the room lit while it's dark, the house is occupied and
  Nattläge is off, as described below.

Without motion sensors: evening scene from sunset or arrival (phones, or the front door being unlocked or opened), off in Nattläge (only the Nattbelysning lights stay on), off at
sunrise. The Morgon scene when Nattläge ends in the dark is optional (*Light up in the morning*),
and off for Hallen uppe: Nattläge can end from one phone's Focus while someone is still asleep,
and the hallway light reaches the bedroom.

"Occupied" comes from one sensor, `binary_sensor.huset_ar_besatt`, which covers everyone with
access (residents and guests). People are managed there only, never in this automation.

## Behaviour

This section describes the blueprint without motion sensors. With motion sensors, arrival, sunset
and global mode changes no longer turn the room on; see [With motion sensors](#with-motion-sensors).

All triggers except the front door require the house to be occupied (arrival makes it occupied).
The front door counts while the house is still empty: the lock is usually unlocked before the
phones' presence catches up, so the light is on when the door opens.

| Trigger | Condition | Result |
|---|---|---|
| House occupied sensor `off` → `on` (first person or guest home) | dark, room off, Nattläge off | current mode's scene |
| Front door lock `locked` → `unlocked`, or door contact `off` → `on` (optional) | dark, house **empty or occupied for less than the arrival window** (5 min), room off, Nattläge off | current mode's scene, like an arrival |
| Sunset (± offset) | room off, Nattläge off | current mode's scene (Kväll) |
| Global mode → **Natt** (Nattläge) | — | nothing: the house's all-off (`script.lampor`) turns the room off |
| Global mode leaves **Natt** (Nattläge off) | dark | new mode's scene: **Morgon** after *Morgon från* (only with *Light up in the morning* on), Kväll before |
| Global mode changes otherwise (e.g. Kväll → Morgon at *Morgon från*) | dark, room off; to Morgon only with *Light up in the morning* on | new mode's scene |
| **Sunrise** (± offset) | *Turn off at sunrise* on, a light in the room on | **off**, fading over *Sunrise fade-out* (900 s); also if someone set the light |

Leaving Natt ignores the "room on" rule: it means people are up. Sunrise turns the room off
whoever turned it on. The other triggers never change a light someone has set.

**Whatever turns the room on also turns it off**: the room needs no label for the house's sunrise
automation. At sunrise only the area's outermost lights that are on get the command (a light that
is a member of another light group in the area, HA or Zigbee2MQTT, is left to that group), so each bulb gets one
command. For Hallen uppe that's `light.hallen_uppe_taklampor`, which reaches all six bulbs. The room's Natt scene is only used from its Hue remote.

Only the transition from empty to occupied counts as an arrival, and the front door only while
the house is empty or within the arrival window after it became occupied. If someone is already home, a
later arrival doesn't trigger it: whoever is home manages the lights. Guests are treated like
residents. Changes from `unknown`/`unavailable` (e.g. after an HA restart) are ignored.

## With motion sensors

Set *Motion sensors* and the room is lit only while someone is in it:

| Trigger | Condition | Result |
|---|---|---|
| Any motion sensor `off` → `on` | **dark**, room off, Nattläge off, global mode not Natt, **not turned off by hand** within *Off delay after a manual change* (15 min) | current mode's scene (same as the remote's On) |
| Every motion sensor clear for the *Motion off delay* (180 s) | room on, no light changed within the off delay, **no manual change** within *Off delay after a manual change* | **off** |
| Same, checked every minute | room on, motion clear for the off delay, no light changed within *Off delay after a manual change* (15 min) | **off** |
| Front door unlocked or opened | as without motion sensors (dark, house empty or just occupied, room off, Nattläge off) | current mode's scene; motion takes over once someone is inside, and if nobody comes in the room turns off after the off delay |
| House occupied, sunset, global mode changes | — | **nothing**: an empty room stays dark |
| Sunrise | *Turn off at sunrise* on | off, as without motion sensors |

- **Dark** means the sun is down, or any of the *Light sensors* reads below *Dark below* (10 lx).
  The readings are only used while the room is off: once the lights are on they raise the
  reading. Without light sensors (or none with a number), only the sun counts.
- **Relighting**: for 5 minutes after this automation turned the room off, motion relights it
  without asking the light sensors, which may still report the level from when the lights were
  on (they report every few minutes).
- **Manual change**: a light that is on and was changed by anything other than this automation
  (a Hue remote, the app, a script), recognised by timing: our own changes come within 20 s after
  this automation's last run (light groups lose the parent context, as in
  [Room lights](room_lights.md)). After a manual change the room stays on until the lights have
  been unchanged for the longer delay *and* there's been no motion for the off delay.
- **Manual off** (v0.8.1): when the room was turned off by anything other than this automation
  (the Hue remote, the app, `script.lampor`), motion doesn't turn it on again for *Off delay
  after a manual change* (15 min). Before, someone switching the hallway off with the remote
  while standing in it had it relit by the PIR within seconds (6 Dec 2026: twice, 2 and 5 s
  after the remote's off). If they walk through again within the 15 minutes, the room stays
  dark until the remote turns it on. Recognised by timing like a manual change, so a light that
  comes back from `unavailable` as off (or an HA restart) also counts as a manual off.
- **Unavailable motion sensor**: counts as "not clear", so the room stays on rather than turning
  off on someone. A dead battery shows up as a light that doesn't turn off (and on the *Enheter*
  tab).
- **No occupancy check for motion**: motion means someone is there, so the house occupied sensor
  isn't asked (the phones may not have arrived yet). There's no robot vacuum in the house to
  trigger the PIRs.
- The automation runs in `queued` mode, so a motion event isn't dropped while a turn-off runs.

## Which scene is applied

The blueprint uses the same mode/variant logic as [Hue Remote V2](hue_remote_v2.md), so the
result is exactly what pressing **On** on the room's remote would give:

1. The room mode helper is set to the default from the global mode helper
   (`Dag`/`Natt` as-is, `Morgon`/`Kväll` → `Twilight`, anything else → `Dag`).
2. The room variant helper is set to *Variant to apply* (default 1).
3. The scene is the *n*-th `scene.*` in the area with the mode's label (Twilight uses the global mode's
   label when it is `Morgon` or `Kväll`, otherwise `Morgon` 06:00–11:59 and `Kväll` the rest of
   the day), applied with `scene.turn_on`.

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
| Front door lock | `lock`, optional | none | `lock.huvudentre` |
| Front door contact | `binary_sensor` (door), optional | none | `binary_sensor.huvudentre_dorr` |
| Arrival window | minutes (0–30) | 5 | 5 |
| Motion sensors | `binary_sensor`, optional, several | none | `binary_sensor.hallen_uppe_hallen_uppe_pir_1_belaggning`, `binary_sensor.hallen_uppe_pir_2_belaggning`, `binary_sensor.sensor_hallen_nere_rorelsevakt_trappen_occupancy` (stairwell, sees the platform) |
| Motion off delay | seconds (30–1800) | 180 | 180 |
| Off delay after a manual change | minutes (1–240) | 15 | 15 |
| Light sensors | `sensor` (illuminance), optional, several | none | none: the hallway's readings can't tell day from night, see [Setup](#setup-for-hallen-uppe) |
| Dark below | lx | 10 | not used |
| Light up in the morning | boolean | on | **off** |
| Sunset offset | `HH:MM:SS`, may be negative | `00:00:00` | `00:00:00` |
| Turn off at sunrise | boolean | on | **off** (motion turns the room off when it's empty) |
| Sunrise offset | `HH:MM:SS`, may be negative | `00:00:00` | `00:00:00` |
| Sunrise fade-out | seconds (0–1800) | 900 | 900 |
| Scene transition | seconds | 2 | 2 |

## Setup for Hallen uppe

- **Motion sensors** (Dec 2026): two IKEA MYGGSPRAY (Matter over Thread) PIRs. PIR 1 high on
  the wall east of the living room arch, facing the front door, so it doesn't see through the
  open kitchen and living room arches. PIR 2 in the corner where the bathroom wall meets the east
  wall, facing northwest along the corridor, angled away from the kitchen arch at the far end.
  Both look along the stairwell railings rather than over them, so they don't see into Hallen
  nere. The stairwell PIR (Hallen nere, aimed at the platform) is included so the light comes on
  before someone reaches the top of the stairs; it also belongs to *Rumsbelysning - Hallen nere*.
- PIR 2's entities were renamed from the model name (`*_myggspray_wrlss_mtn_sensor_*`) to
  `*.hallen_uppe_pir_2_*` on 6 Dec 2026; `sensor.senaste_rorelse` and `sensor.enhetshalsa`
  (in `configuration.yaml`) track both PIRs with a 48 h limit, see
  [device health](../presence-and-modes.md).
- **No light sensors: dark = sun down.** The PIRs' light sensors (`sensor.hallen_uppe_hallen_uppe_pir_1_belysningsstyrka`,
  `sensor.hallen_uppe_pir_2_belysningsstyrka`) were tried with *Dark below* 10 lx on 6 Dec 2026
  and removed the same day: the hallway gets little daylight and the sensors report in coarse
  steps at the low end, so night and a sunny day read the same.

  | Lights off | PIR 1 | PIR 2 |
  |---|---|---|
  | Night (23:23–09:58) | – (paired 10:29) | 1 lx throughout |
  | Daylight, sun up (10:00–11:20) | 1–7 lx | 1–8 lx |
  | Lights on, for comparison | 20 lx | 57 lx |

  No threshold separates night from day, so 10 lx lit the hallway on a sunny morning. Motion now
  lights it from sunset to sunrise only. If the hallway is wanted lit on gloomy days, a sun
  elevation threshold would be more reliable here than lux (not implemented).

- The automation keeps its last **50 runs** (`trace: stored_traces: 50`, set in YAML next to
  `use_blueprint`; the default is 5; raised from 20 on 6 Dec 2026). With motion sensors every
  motion event is a run (most stop at the condition because the room is already on), so the
  trace list covers hours rather than days.

- `light.hallen_uppe_taklampor` is **not** in `scene.kvallsbelysning_inne`: this blueprint is the
  only automation turning the hallway on.
- `light.hallen_uppe_taklampor` is in **no** scene labelled Kvällsbelysning or Nattbelysning
  (see [scene labels](../presence-and-modes.md#scene-labels)): this blueprint turns it off at
  sunrise, and the house's all-off (`script.lampor`) turns it off in Nattläge and when the house
  is left.
- Each mode needs a working scene in the area: `scene.01_hallen_uppe_daglage` (Dag),
  `scene.01_hallen_uppe_morgon` (Morgon), `scene.01_hallen_uppe_kvallslage_default` /
  `scene.02_hallen_uppe_mysigare_ljus` (Kväll), `scene.01_hallen_uppe_nattlage_default` (Natt,
  remote only).

## Notes

- **Front door:** the lock and contact (`lock.huvudentre`, `binary_sensor.huvudentre_dorr`) run
  on the lock's batteries. In early Dec 2026 they were at 8 %: the contact reported no openings for
  days and both were unavailable for hours, so the door trigger only helps with fresh batteries.
  The phones' arrival trigger still works without it. Unlocking from inside while the house
  counts as empty (someone home without a tracked phone, guest mode off) also lights the room;
  harmless in the dark.

- **Sunset vs. global mode:** the scene follows `input_select.hemmalage`, which *Hemläge* sets to
  Kväll 30 min before sunset, so the sunset trigger always gets the Kväll scene.
- **Arrival timing** depends on the phone's presence detection; lights may come on shortly
  before reaching the door.
- **One owner:** if another automation or scene also turns the hallway on (as
  `scene.kvallsbelysning_inne` did at sunset), this blueprint sees the light as already on and
  skips, so the room's mode/variant helpers aren't reset and the remote continues from a stale
  mode. Keep the hallway out of other automations.
- **Hallen uppe's six bulbs are Matter over Thread.** HA's Matter integration has no group
  support, so `light.hallen_uppe_taklampor` (an HA group) still sends one command per bulb. That
  traffic goes over Thread, a separate radio network, and doesn't load Zigbee.
- **Groups:** HA groups list their members in `entity_id`, Zigbee2MQTT groups in
  `group_entities`. Both are read (Z2M since v0.5.1), so an area can hold a group and its bulbs
  and the sunrise turn-off still sends one command per lamp.
- The `default_mode` and `scenes_by_mode` templates are duplicated from `hue_remote_v2.yaml`;
  change both blueprints together.

## Updating

Re-import the blueprint, then open the automation and save it once.

From **v0.1.0**: the *People* and *Guest mode* inputs no longer exist; remove them (⋮ → *Edit in
YAML*) and save. The *House occupied sensor* defaults to `binary_sensor.huset_ar_besatt`.

From **v0.2.0** or **v0.3.0**: nothing to change. (v0.3.0's *Delay before the Natt scene* input
is gone; if you set it, remove the `night_delay` line.)

From **v0.4.0**: nothing to change; the sunrise inputs default to on, 00:00:00 and 900 s. Keep
`light.hallen_uppe_taklampor` out of the Kvällsbelysning and Nattbelysning scenes, so the room
isn't also turned off by *Turn off lights at sunrise*.

From **v0.5.0**: nothing to change.

From **v0.8.0**: nothing to change; a manual turn-off now pauses motion for *Off delay after a
manual change*.

From **v0.7.x**: nothing changes until *Motion sensors* is set. For Hallen uppe, set *Motion
sensors*, *Light sensors* and *Turn off at sunrise* off (see [Inputs](#inputs)).

From **v0.6.0**: nothing to change; the front door inputs are empty by default (no door
trigger). For Hallen uppe, set *Front door lock* and *Front door contact*.

From **v0.5.x**: nothing to change; *Light up in the morning* defaults to on (the old behaviour).
Hallen uppe sets it off.

## Changelog

- **v0.8.1**: After the room was turned off by hand (remote, app, script), motion leaves it off
  for *Off delay after a manual change* (15 min), so the PIR no longer relights it seconds after
  someone switched it off.

- **v0.8.0**: Optional motion sensors. When set, the room is lit only while someone is in it:
  motion applies the current mode's scene when it's dark (sun down, or a light sensor below
  *Dark below*) outside Nattläge, and the room turns off when every sensor has been clear for the
  off delay (180 s), or after a manual change once the lights have been unchanged for the longer
  delay (15 min). Arrival, sunset and mode changes then no longer light the room; the front door
  still does. New inputs *Motion sensors*, *Motion off delay*, *Off delay after a manual change*,
  *Light sensors*, *Dark below*. "Dark" now also counts the light sensors when set. Mode `single`
  → `queued`.

- **v0.7.1**: Twilight picks Morgon/Kväll scenes from the global mode when it is Morgon or Kväll
  (the clock only otherwise), in sync with [Hue Remote V2](hue_remote_v2.md) v0.6.0. No visible
  change here: this blueprint only applies Twilight when the global mode is Morgon or Kväll, and
  with *Morgon från* at 06:00 the clock gave the same label.

- **v0.7.0**: Optional front door trigger: the lock being unlocked or the door contact opening
  counts as an arrival while it's dark and the house is empty or became occupied within the
  *Arrival window* (default 5 min). Usually faster than the phones' presence.

- **v0.6.0**: New input *Light up in the morning* (default on). Off: a change of the global mode
  to Morgon does nothing, so Nattläge ending (e.g. from a phone's Focus) doesn't light the room
  while someone is still asleep. Arrival after dark, sunset and Natt → Kväll are unchanged.

- **v0.5.1**: The sunrise turn-off also skips members of Zigbee2MQTT groups (`group_entities`), so a
  Z2M group and its bulbs in the same area get one command, not two. No change for Hallen uppe
  (HA group of Matter bulbs).

- **v0.5.0**: Turns the room off at sunrise (optional, with offset and fade-out), so the room
  needs no Kvällslampor label. Only the outermost lights that are on get the command, so each bulb
  gets one command.

- **v0.4.0**: The room stays **off in Nattläge** (only Nattlampor are on at night): the Natt
  trigger and its delay input are removed, and mode changes are ignored while night mode is on.
  Leaving Natt in the dark still applies the Morgon/Kväll scene.

- **v0.3.0**: Keeps the room lit through the whole dark period. New trigger on the global mode:
  Natt → Natt scene (after a delay, also if the room is on); leaving Natt in the dark → the new
  mode's scene (Morgon); other mode changes in the dark → the new scene if the room is off.
  Sunrise turn-off is left to the house's sunrise automation (Kvällslampor label).

- **v0.2.0**: Presence from one sensor (`binary_sensor.huset_ar_besatt`, residents + guests)
  instead of a list of people, so people are managed in one place. Arrival = house goes from
  empty to occupied. Guest mode no longer blocks the lights; guests are treated like residents.

- **v0.1.0**: First version: arrival after dark, sunset when someone is home; skips when lights
  are on or guest/night mode is on.
