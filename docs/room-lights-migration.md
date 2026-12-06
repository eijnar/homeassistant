# Migrating rooms to Room lights

How to move every automatically lit room from the old automations
(the old `door_activated_lights` blueprint, now removed, and hand-written ones) to
[Room lights](blueprints/room_lights.md) v1.1. One room at a time, with a test and a way back.

## Before you start

1. Room lights **v1.1.0** is imported: *Settings → Automations & scenes → Blueprints* → *Room lights* →
   ⋮ → *Re-import blueprint*. The name must end in `v1.1.0`.
2. The four global brightness helpers exist (see
   [presence and modes](presence-and-modes.md#global-tuning-helpers)): `input_number.ljusstyrka_morgon`
   (70 %), `_dag` (100 %), `_kvall` (50 %), `_natt` (20 %).

## Procedure per room

1. *Settings → Automations & scenes → Create automation → Create new automation* → ⋮ → *Edit in YAML*.
2. Paste the room's YAML from below and save.
3. **Disable** the room's old automation(s) (⋮ → *Disable*). Don't delete them yet. Two automations
   on the same light fight each other.
4. Run the room's test (see [Tests](#tests)).
5. After a day or two without surprises, delete the old automation(s).

**Way back:** disable the new automation and enable the old one again.

## What changes compared with today

| Change | Rooms | Why / how to opt out |
|---|---|---|
| Brightness follows the house mode: Morgon 70, Dag 100, Kväll 50, Natt 20 %. Before: 100 % (or a fixed level), 10 % in Nattläge. | all except Hallen nere | The global helpers. To keep a room at a fixed level in a mode, remove that mode's `*_helper` line and set the fixed value. |
| A door left open turns the light off after the timeout when no motion is seen. | door rooms | Door-only rooms can't see people, so Gillestugan and Relax get 240 min. |
| Door-left-open notification. | Garderoben, Pannrummet, Fermenteringsrummet, Serverrummet | New for Fermenteringsrummet and Serverrummet. Both doors have been open since 2 Dec: if they normally stay open, remove the `notify_service` line. |
| Manual hold: a light someone dims or turns on by hand isn't turned off by motion for 20 min. | motion rooms | Built in. Replaces Hallen nere's separate pause automation and timer. |
| Once-a-minute check turns off a light that should be off. | motion rooms | Catches the Toaletten nere case (light left on all day because its sensor didn't change). |

## Order

| # | Room | Sensors | Why this order |
|---|---|---|---|
| 1 | Toaletten nere | motion | Simplest; its old automation is broken. Visible test: the light turns off within a minute if no one is there. |
| 2 | Garderoben | door | Simple door-only room. |
| 3 | Fermenteringsrummet | door | Door-only. |
| 4 | Pannrummet | door + motion | First wasp-in-a-box room. |
| 5 | Tvättstugan | mmWave | Motion-only, short delay. |
| 6 | Relax | door | Living space: long door timeout, Dag 85 %. |
| 7 | Gillestugan | door | As Relax, Dag 80 %; guest room. |
| 8 | Hallen nere | 2 × motion | Replaces two automations and a timer. |
| 9 | Serverrummet | door (PIR later) | Door-only until the PIR is fixed. |

## Room YAML

Every room uses the same house-mode lines. They're repeated so each block can be pasted on its own.

### 1. Toaletten nere

Replaces *Toaletten nere Auto belysning*. Door + motion (wasp-in-a-box) since 6 Dec 2026: the
door sensor is the PARASOLL that used to be Serverrummet's. With the door closed and motion seen
inside, the light stays on however still someone sits. `wasp_window: 60` (default 30 s) because
someone on the toilet can easily sit still for 30 s after the PIR clears. With the door open, the
300 s off delay applies.

Until the door sensor has reported once (after pairing or a rename it is `unknown`), the room
counts as "door closed" and the light only turns off when the door closes.

```yaml
alias: Rumsbelysning - Toaletten nere
description: Room lights (eijnar/room_lights.yaml). See docs/room-lights-migration.md.
use_blueprint:
  path: eijnar/room_lights.yaml
  input:
    lights:
      - light.lampa_toeletten_nere_taklampa
    door_sensors:
      - binary_sensor.sensor_toaletten_nere_dorrsensor_contact
    wasp_window: 60
    motion_sensors:
      - binary_sensor.sensor_toaletten_nere_rorelsevakt_occupancy
    motion_off_delay: 300
    house_mode: input_select.hemmalage
    night_mode: input_boolean.nattlage
    brightness_morgon_helper: input_number.ljusstyrka_morgon
    brightness_dag_helper: input_number.ljusstyrka_dag
    brightness_kvall_helper: input_number.ljusstyrka_kvall
    brightness_natt_helper: input_number.ljusstyrka_natt
```

### 2. Garderoben

Replaces *Garderoben belysning*.

```yaml
alias: Rumsbelysning - Garderoben
description: Room lights (eijnar/room_lights.yaml). See docs/room-lights-migration.md.
use_blueprint:
  path: eijnar/room_lights.yaml
  input:
    lights:
      - light.lampa_garderoben_taklampa
    door_sensors:
      - binary_sensor.sensor_garderoben_dorrsensor_contact
    notify_service: script.notify_household_when_home
    notify_message: Garderobsdörren på övervåningen är fortfarande öppen.
    transition_on: 0
    house_mode: input_select.hemmalage
    night_mode: input_boolean.nattlage
    brightness_morgon_helper: input_number.ljusstyrka_morgon
    brightness_dag_helper: input_number.ljusstyrka_dag
    brightness_kvall_helper: input_number.ljusstyrka_kvall
    brightness_natt_helper: input_number.ljusstyrka_natt
```

### 3. Fermenteringsrummet

Replaces *Fermenteringsrummet taklampa*.

```yaml
alias: Rumsbelysning - Fermenteringsrummet
description: Room lights (eijnar/room_lights.yaml). See docs/room-lights-migration.md.
use_blueprint:
  path: eijnar/room_lights.yaml
  input:
    lights:
      - light.lampa_fermenteringsrummet_taklampa
    door_sensors:
      - binary_sensor.sensor_fermenteringsrummet_dorrsensor_contact
    notify_service: script.notify_household_when_home
    notify_message: Fermenteringsrumsdörren är öppen, stäng den tack.
    transition_on: 0
    house_mode: input_select.hemmalage
    night_mode: input_boolean.nattlage
    brightness_morgon_helper: input_number.ljusstyrka_morgon
    brightness_dag_helper: input_number.ljusstyrka_dag
    brightness_kvall_helper: input_number.ljusstyrka_kvall
    brightness_natt_helper: input_number.ljusstyrka_natt
```

### 4. Pannrummet

Replaces *Pannrummet belysning*.

```yaml
alias: Rumsbelysning - Pannrummet
description: Room lights (eijnar/room_lights.yaml). See docs/room-lights-migration.md.
use_blueprint:
  path: eijnar/room_lights.yaml
  input:
    lights:
      - light.lampa_pannrummet_taket
    door_sensors:
      - binary_sensor.sensor_pannrummet_dorrsensor_contact
    motion_sensors:
      - binary_sensor.sensor_pannrummet_rorelsevakt_dorren_occupancy
    motion_off_delay: 90
    notify_service: script.notify_household_when_home
    notify_message: Pannrumsdörren fortfarande öppen!
    transition_on: 0
    house_mode: input_select.hemmalage
    night_mode: input_boolean.nattlage
    brightness_morgon_helper: input_number.ljusstyrka_morgon
    brightness_dag_helper: input_number.ljusstyrka_dag
    brightness_kvall_helper: input_number.ljusstyrka_kvall
    brightness_natt_helper: input_number.ljusstyrka_natt
```

### 5. Tvättstugan

Replaces *Tvättstugan taklampa TEST*. The mmWave sensor sees people sitting still, so a short delay
is enough. It also sees pets.

```yaml
alias: Rumsbelysning - Tvättstugan
description: Room lights (eijnar/room_lights.yaml). See docs/room-lights-migration.md.
use_blueprint:
  path: eijnar/room_lights.yaml
  input:
    lights:
      - light.lampa_tvattstugan_taklampa
    motion_sensors:
      - binary_sensor.presence_sensor_1_presence
    motion_off_delay: 30
    house_mode: input_select.hemmalage
    night_mode: input_boolean.nattlage
    brightness_morgon_helper: input_number.ljusstyrka_morgon
    brightness_dag_helper: input_number.ljusstyrka_dag
    brightness_kvall_helper: input_number.ljusstyrka_kvall
    brightness_natt_helper: input_number.ljusstyrka_natt
```

### 6. Relax

Replaces *Dörrsensor Relax*. Dag stays at a fixed 85 % (no Dag helper). Closing the door from
inside turns the light off, as before; press the room's button to turn it back on.

```yaml
alias: Rumsbelysning - Relax
description: Room lights (eijnar/room_lights.yaml). See docs/room-lights-migration.md.
use_blueprint:
  path: eijnar/room_lights.yaml
  input:
    lights:
      - light.lampa_relaxen_taklampa
    door_sensors:
      - binary_sensor.relax_dorrsensor_dorr
    door_open_timeout: 240
    house_mode: input_select.hemmalage
    night_mode: input_boolean.nattlage
    brightness_morgon_helper: input_number.ljusstyrka_morgon
    brightness_dag: 85
    brightness_kvall_helper: input_number.ljusstyrka_kvall
    brightness_natt_helper: input_number.ljusstyrka_natt
```

### 7. Gillestugan

Replaces *Dörrsensor Gillestugan*. Dag stays at a fixed 80 %. When the planned sensors are installed,
add them under `motion_sensors` and lower `door_open_timeout` back to the default.

```yaml
alias: Rumsbelysning - Gillestugan
description: Room lights (eijnar/room_lights.yaml). See docs/room-lights-migration.md.
use_blueprint:
  path: eijnar/room_lights.yaml
  input:
    lights:
      - light.lampor_gillestuga_tak
    door_sensors:
      - binary_sensor.gillestugan_dorr_dorr
    door_open_timeout: 240
    house_mode: input_select.hemmalage
    night_mode: input_boolean.nattlage
    brightness_morgon_helper: input_number.ljusstyrka_morgon
    brightness_dag: 80
    brightness_kvall_helper: input_number.ljusstyrka_kvall
    brightness_natt_helper: input_number.ljusstyrka_natt
```

### 8. Hallen nere

Replaces *Hallen Nere automatiska lampor* **and** *Hallen nere - manuell ljusstyrka pausar rörelse*
(disable both). The hallway dims only in Nattläge, as today: Morgon, Dag and Kväll are a fixed
100 % and only Natt reads the global helper. If 20 % is brighter than the old night scene
(`scene.hallen_nere_nattlage`), replace the Natt helper line with `brightness_natt: <level>`.

```yaml
alias: Rumsbelysning - Hallen nere
description: Room lights (eijnar/room_lights.yaml). See docs/room-lights-migration.md.
use_blueprint:
  path: eijnar/room_lights.yaml
  input:
    lights:
      - light.lampor_hallen_nere_tak
    motion_sensors:
      - binary_sensor.sensor_hallen_nere_rorelsevakt_trappen_occupancy
      - binary_sensor.sensor_hallen_nere_rorelsevakt_gillestugan_occupancy
    motion_off_delay: 120
    manual_hold: 20
    transition_off: 10
    house_mode: input_select.hemmalage
    night_mode: input_boolean.nattlage
    brightness_morgon: 100
    brightness_dag: 100
    brightness_kvall: 100
    brightness_natt_helper: input_number.ljusstyrka_natt
```

Done: the two old automations and `timer.hallen_nere_manuell_paus` were deleted on 5 Dec 2026.

### 9. Serverrummet

Replaces *Serverrummet taklampa*. Set up door-only while the PIR
(`binary_sensor.sensor_serverrummet_rorelsevakt_serverrack_occupancy`) is unavailable. When it
works again, add it under `motion_sensors`.

**Disabled since 6 Dec 2026:** its door sensor moved to Toaletten nere (renamed in Zigbee2MQTT,
so HA renamed `binary_sensor.sensor_serverrummet_dorrsensor_dorren_contact` to
`binary_sensor.sensor_toaletten_nere_dorrsensor_contact`). With a new door sensor, put its
entity under `door_sensors` and enable the automation again.

```yaml
alias: Rumsbelysning - Serverrummet
description: Room lights (eijnar/room_lights.yaml). See docs/room-lights-migration.md.
use_blueprint:
  path: eijnar/room_lights.yaml
  input:
    lights:
      - light.lampa_serverrummet_taklampa_rack
    door_sensors:
      - binary_sensor.sensor_serverrummet_dorrsensor_dorren_contact
    notify_service: script.notify_household_when_home
    notify_message: Serverrumsdörren är öppen, stäng den gärna!
    house_mode: input_select.hemmalage
    night_mode: input_boolean.nattlage
    brightness_morgon_helper: input_number.ljusstyrka_morgon
    brightness_dag_helper: input_number.ljusstyrka_dag
    brightness_kvall_helper: input_number.ljusstyrka_kvall
    brightness_natt_helper: input_number.ljusstyrka_natt
```

## Tests

| Setup | Test |
|---|---|
| Motion only | Walk in: on at the mode's brightness. Leave: off after the delay. Dim by hand: stays for 20 min. |
| Door only | Open: on. Close: off. |
| Door + motion | Open, walk in, close the door behind you and stand still: stays on. Walk out and close: off about 30 s later. |

Claude can check a room through the `ha-mcp` MCP server (light and sensor history, the
automation's last run). Say which room and roughly when you tested.

## When every room is migrated

Done on 5 Dec 2026: the blueprint, the four helpers and the timer are deleted in HA, and the
blueprint, its docs page and its README row are removed from this repo.

1. Check that nothing uses the old blueprint: *Settings → Blueprints* shows no automations for
   *door_activated_lights*. Delete it there.
2. Delete the helpers only the old automations read: `input_number.day_brightness`,
   `input_number.night_brightness`, `input_number.door_open_timeout`, `input_number.presence_timeout`
   (and `timer.hallen_nere_manuell_paus`, if not already gone). Ask Claude to confirm nothing else
   uses them first.
3. Remove `door_activated_lights` from this repo (blueprint, docs page, README row) in its own PR.
