# Room lights: door, motion, wasp-in-a-box and manual override

File: [`blueprints/automations/room_lights.yaml`](../../blueprints/automations/room_lights.yaml)
Current version: **v1.1.0**. Replaced the old `door_activated_lights` blueprint (removed 5 Dec 2026).

One blueprint for every automatically lit room, whatever sensors it has.

## Behaviour by sensor setup

| Setup | On | Off |
|---|---|---|
| **Door only** | door opens | door closes, or door left open past the timeout |
| **Motion only** (PIR / mmWave) | motion | no motion for *motion off delay* |
| **Door + motion** | door opens or motion | see wasp-in-a-box below; with the door open: no motion for *motion off delay* |

### Wasp in a box (door + motion)

A closed room with motion inside must contain someone, so it stays lit however still they are.

1. The door closes.
2. If motion is still detected (e.g. from walking out), wait for it to clear. If it never clears
   within 10 min, someone is moving inside: stay on.
3. Watch for **new** motion during the *occupancy check* window (default 30 s).
   - Motion: the room is occupied. The lights stay on until the door opens again; motion
     clearing while the door is closed is ignored.
   - No motion: the room is empty, so the lights turn off.
4. If someone inside was missed (sat completely still), any motion turns the lights back on and
   the room counts as occupied again.

### Door left open

After *door left open timeout* minutes with the door still open:
- motion currently detected: nothing yet; the lights turn off once motion has been clear for the off delay
- otherwise: send the notification (if configured) and turn the lights off

### Never overriding

- Lights are only turned **on** when they are all off. A level someone has set is never changed.
- **Manual hold:** if a light was changed by someone else (button, app, dashboard, another
  automation) within *manual hold* minutes, motion-based turn-off waits. Door-based turn-off
  (door closed with no one inside, door left open) still happens.
- A once-a-minute check turns the lights off when the hold has expired and the room has been empty
  for the off delay. It also catches a missed turn-off, e.g. after an HA restart.

How "someone else" is detected: the light's last change has no parent context (not from an
automation or script) **and** did not happen within 20 s after this automation's own last run.
The timing check is needed because light groups (HA groups and some Z2M groups) lose the parent
context. Known limitation: in a group, if this automation turned the light on and later ran
again without changing it, its own change can look manual, which delays the motion turn-off by
up to the hold time.

### Brightness

Brightness follows the house mode (`input_select.hemmalage`): Morgon / Dag / Kväll / Natt.
Night mode (`input_boolean.nattlage`) on → Natt. Without a house mode, Dag.

Each mode's brightness comes from, in order:
1. its **global helper**, if set and numeric: `input_number.ljusstyrka_morgon` / `_dag` / `_kvall`
   / `_natt`, the one place to tune all rooms (see
   [presence and modes](../presence-and-modes.md#global-tuning-helpers));
2. otherwise the room's **fixed value**.

Leave a mode's helper empty to give one room its own level for that mode (e.g. Hallen nere keeps
Kväll at 100 %). A missing or unavailable helper falls back to the fixed value.

An optional lux sensor stops the lights turning on when it's bright enough; an unavailable lux
sensor never blocks.

## Inputs

| Input | Default | Notes |
|---|---|---|
| Lights | — | One or more `light` entities (groups OK). |
| Door sensors | none | `on` = open. |
| Motion / presence sensors | none | PIR or mmWave. Unavailable sensors count as "no motion" for turning on/off, but never as "quiet" for the periodic check. |
| Motion off delay | 120 s | |
| Occupancy check after door closes | 30 s | Door + motion rooms only. |
| Door left open timeout | 15 min | |
| Notify service / message | none | e.g. `script.notify_household_when_home`. |
| House mode | none | `input_select.hemmalage`. |
| Night mode toggle | none | `input_boolean.nattlage`. |
| Brightness Morgon / Dag / Kväll / Natt: global helper | none | `input_number.ljusstyrka_*`. Overrides the fixed value. |
| Brightness Morgon / Dag / Kväll / Natt: fixed value | 70 / 100 / 60 / 10 % | Used when the helper is empty or unavailable. |
| Light level sensor / threshold | none / 30 lx | |
| Manual hold | 20 min | 0 disables. |
| Transition on / off | 1 s / 2 s | |

## Migration from the current automations

See [Migrating rooms to Room lights](../room-lights-migration.md): order, ready-to-paste YAML per
room, what changes, tests, and cleanup afterwards.

Door-only rooms (Gillestugan, Relax): closing the door from inside turns the light off, as before.
Press the room's button to turn it back on; the light then stays on until the door is opened and
closed again. Adding a motion sensor later makes the room wasp-in-a-box without other changes.

## Changelog

- **v1.1.0**: Optional global brightness helper per mode (`input_number.ljusstyrka_*`), overriding
  the fixed value; empty or unavailable helper → fixed value. Existing automations are unaffected
  (the new inputs default to empty).
- **v1.0.0**: First version. Replaces `door_activated_lights` (v0.9.x) with: wasp-in-a-box, motion-only
  rooms, a door-left-open turn-off that motion events can't cancel, manual hold, brightness per house
  mode, optional lux threshold, and a periodic safety-net check.
