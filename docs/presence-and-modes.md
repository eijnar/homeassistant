# Presence, guests and house modes

How the house knows **who is home** and **what mode it is in**. Everything else (room lights,
hallway, remotes, night lights) only *reads* this state. These helpers live in the HA UI, not in
this repo; this page is their documentation. Update it whenever one of them changes.

```
person.* (Settings → People) ──► binary_sensor.anvandare_hemma ──┐
input_boolean.gastlage (manual) ─────────────────────────────────┴──► binary_sensor.huset_ar_besatt

sun + input_boolean.nattlage ──► Hemläge ──► input_select.hemmalage (Morgon/Dag/Kväll/Natt)
```

## Presence

**Rule:** people are managed in exactly one place, *Settings → People*. Automations and blueprints
never list `person.*` entities; they use the sensors below.

| Entity | Type | Definition | Meaning |
|---|---|---|---|
| `binary_sensor.anvandare_hemma` ("Användare hemma") | template helper | `{{ states.person \| selectattr('state','eq','home') \| list \| count > 0 }}` | At least one resident is home. New people are included automatically. |
| `input_boolean.gastlage` ("Gästläge") | toggle, manual | — | Guests are in the house. |
| `binary_sensor.huset_ar_besatt` ("Huset är besatt") | template helper | `is_state('binary_sensor.anvandare_hemma','on') or is_state('input_boolean.gastlage','on')` | **Someone is home: residents or guests.** The main presence signal. |

Guests are treated like residents: with Gästläge on, the house counts as occupied and everything
runs as normal even if no resident is home.

**Service accounts** are people too: `person.ha_mcp` is the HA-MCP login (see
[MCP setup](mcp-setup.md)). It has no device tracker, so its state is `unknown` and it never counts
as home. Never give a service account a device tracker.

### Used by

| Consumer | How |
|---|---|
| *Lämna hemmet* | `huset_ar_besatt` on → off for 10 s → lock the front door; run `script.lampor` once there's no indoor activity (see below) |
| *Komma hem* | `huset_ar_besatt` off → on while `sun.sun` is below the horizon → turn on `light.lampor_altanen_overhang` (transition 5 s). The hallway is left to the welcome lights. |
| *Sovrum - Närvarostyrd scen* | condition `huset_ar_besatt` on |
| [Hallway welcome lights](blueprints/hallway_welcome_lights.md) | arrival = `huset_ar_besatt` off → on; sunset and Morgon scenes only if on |

## Indoor activity (safety net)

Gästläge is manual and can be forgotten. To avoid turning off all lights on guests nobody told
the house about, *Lämna hemmet* also looks at **indoor activity**.

| Entity | Type | Meaning |
|---|---|---|
| Label **Aktivitet** (ID `aktivitet`) | label | Sensors that show **people, not pets**. Only this label decides what counts. |
| `binary_sensor.aktivitet_inomhus` ("Aktivitet inomhus") | template helper, occupancy | On when a labelled sensor changed within the last 15 min, or a labelled motion/presence sensor is on. |

Template:

```jinja
{% set ns = namespace(active=false) %}
{% for s in expand(label_entities('aktivitet')) %}
  {% if s.domain == 'binary_sensor' and s.state in ['on', 'off'] %}
    {% if (s.state == 'on' and s.attributes.get('device_class') in ['motion', 'occupancy', 'presence'])
          or (now() - s.last_changed) < timedelta(minutes=15) %}
      {% set ns.active = true %}
    {% endif %}
  {% endif %}
{% endfor %}
{{ ns.active }}
```

- **Labelled today:** the nine interior doors (Gillestugan, Relax, Badrummet, Pannrummet,
  Serverrummet, Garderoben, Fermenteringsrummet, Sovrummet, Sovrummet altandörr).
- **Not labelled:** motion/presence sensors (the pets trigger them), the front door (opening it
  is how you leave), the doorbell, the air purifier's filter door.
- A door stuck open doesn't count; only a change does. Unavailable sensors are ignored. For 15 min
  after an HA restart every sensor looks freshly changed, so the sensor is on.
- A motion sensor pets can't reach (or a pet-immune one) can be given the label later; it then
  counts while it detects motion.

### Lämna hemmet

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.huset_ar_besatt
    from: "on"
    to: "off"
    for: { seconds: 10 }
actions:
  - action: lock.lock                       # always, immediately
    target: { entity_id: lock.huvudentre }
  - wait_template: "{{ is_state('binary_sensor.aktivitet_inomhus', 'off') }}"
    timeout: "04:00:00"                     # 4 h of door activity = people live here: give up
    continue_on_timeout: false
  - condition: state                        # someone came back meanwhile: do nothing
    entity_id: binary_sensor.huset_ar_besatt
    state: "off"
  - action: script.lampor
mode: restart                               # leaving again while waiting locks again
```

Because you usually open or close a door just before leaving, "all off" typically happens about
15 min after leaving. No notification is sent: activity while away may be the pets.

## Guest rooms

Guest rooms are protected from house-wide turn-off while Gästläge is on.

- Mark a guest room by giving its **area** the label **Gäster** (ID `guest`). A single light
  elsewhere can also get the label directly.
- Current guest rooms: **Gillestugan**.
- `script.lampor` (the "turn everything off" script, run by *Lampor - Nattläge* and
  *Lämna hemmet*) skips, while Gästläge is on, every light with the label or in an area with the
  label:

  ```yaml
  exclude_guest: >
    {% if is_state('input_boolean.gastlage', 'on') %}
      {{ (label_entities('guest')
          + (label_areas('guest') | map('area_entities') | sum(start=[])))
         | select('match', '^light\.') | unique | list }}
    {% else %}
      []
    {% endif %}
  ```

With Gästläge off, guest rooms are treated like any other room.

## Other labels used by automations

| Label (ID) | Used by | Meaning |
|---|---|---|
| Auto (`auto`) | `script.lampor`, *Turn off lights at sunrise* | Lights controlled by their own automation; never turned off by "all off" or at sunrise. |
| Nattlampor (`nightlight`) | `script.lampor`, *Turn off lights at sunrise* | Night lights; left on by "all off", turned off at sunrise. |
| Gäster (`guest`) | `script.lampor` | Guest rooms/lights, see above. |
| Aktivitet (`aktivitet`) | `binary_sensor.aktivitet_inomhus` | Sensors that show people, not pets, see above. |
| Dag / Morgon / Kväll / Natt | [Hue Remote V2](blueprints/hue_remote_v2.md), [welcome lights](blueprints/hallway_welcome_lights.md) | Scene labels per mode. |
| Kvällslampor (`kvallslampor`) | *Turn off lights at sunrise* | Lights the house turns off at sunrise: the mood lights (stair wall lights, kitchen window lamps, bedroom window lamp). To be replaced by the scenes (see planned steps). |
| Utomhus, Semester | — | Not read by any automation today. |

## Scenes and automations

**Scenes decide how the house looks; automations decide when.** To change a level or colour,
edit the scene in the scene editor and test it there. Automations only pick which scene to apply.

| What | When (automation) | Look (scene) |
|---|---|---|
| Evening mood lighting | *Kvällsbelysning inomhus*, at sunset | `scene.kvallsbelysning_inne`: **mood lights only**, the window lights and the stairwell |
| Night | *Lampor - Nattläge*, when `hemmalage` becomes Natt | `script.lampor` turns everything off except Auto, Nattlampor and guest rooms; then `scene.nattlage` (stairwell) and `scene.koket_nattlage` (kitchen windows) |
| Hallway (Hallen uppe) | [Hallway welcome lights](blueprints/hallway_welcome_lights.md) | the hallway's labelled scenes (Dag, Morgon, Kväll, Natt), the same ones its Hue remote uses |
| Rooms with a Hue remote | [Hue Remote V2](blueprints/hue_remote_v2.md) | the room's labelled scenes |

Exception: [Room lights](blueprints/room_lights.md) in utility rooms set brightness from the
global helpers, because a scene per room and mode would be overkill for one ceiling light.

Lights that aren't mood lights (e.g. the hallway ceiling) are kept out of
`scene.kvallsbelysning_inne`, so each light has one automation that turns it on.

### Light networks

| Network | Lights | Groups |
|---|---|---|
| **Matter over Thread** (12) | Hallen uppe ceiling ×6, kitchen window bulbs ×4, bedroom bedside and window lamps | None in HA; HA groups send one command per bulb. Doesn't load Zigbee. |
| **Zigbee** via Zigbee2MQTT (44) | everything else (stairwell, stair lamps, bedroom ceiling, Room lights rooms, outdoor) | Z2M groups: one message reaches every bulb in the group. |

To keep Zigbee traffic low, send commands to Z2M groups rather than to their bulbs one by one,
and don't send to lights that are already in the target state.

## House mode

**Rule:** every helper has one automation that writes it (plus manual changes). Everything else
only reads it.

| Entity | Options / type | Written by |
|---|---|---|
| `input_select.hemmalage` ("Hemmaläge") | Morgon, Dag, Kväll, Natt | *Hemläge* only |
| `input_boolean.nattlage` ("Nattläge") | toggle | manual (your intention); turned **off** in the morning by *StrumpTelefon* and *Turn off lights at sunrise* |
| `input_boolean.tyst_lage` ("Tyst läge") | toggle | *Tyst läge*: on when Annika comes home, off when she leaves |

### Hemläge (`automation.hemlage`)

The only writer of `hemmalage`. Recalculates at HA start, when Nattläge has been on for 30 s,
when Nattläge turns off, at sunset −30 min, at *Morgon från* (`input_datetime.morgon_fran`,
06:00) and at sunrise +30 min:

1. Nattläge on **for 30 s** (the grace period: switching it off again within 30 s does nothing)
   → **Natt**, at any time of day. After an HA restart Natt is kept without a new grace period,
   so a restart at night doesn't flip the mode and re-run *Lampor - Nattläge*.
2. Otherwise, from 30 min before sunset until *Morgon från* (or sunrise +30 min, if that comes
   first) → **Kväll**. Kväll lasts through the night.
3. Otherwise, from *Morgon från* until 30 min after sunrise → **Morgon**.
4. Otherwise → **Dag**.

**Natt is never set automatically**, only via Nattläge. The grace period comes from the trigger
(`for: 30 s`), so no timer helper is needed.

| Example | Kväll | Morgon | Dag |
|---|---|---|---|
| Winter (sunset 14:58, sunrise 08:48) | 14:28 – 06:00 | 06:00 – 09:18 | 09:18 – 14:28 |
| Summer (sunset 22:10, sunrise 03:30) | 21:40 – 04:00 | — (sunrise +30 min is before 06:00) | 04:00 – 21:40 |

### What Natt means

Natt means **the house is going to sleep**, not just "it's night". These react when `hemmalage`
becomes Natt, which is why it is only ever set by Nattläge:

| Automation | On Natt |
|---|---|
| *Lampor - Nattläge* | `script.lampor` (all off except Auto, Nattlampor and guest rooms), then `scene.koket_nattlage` and `scene.nattlage` |
| *Sovrum - Närvarostyrd scen* | `scene.sovrummet_godnatt`; then ignores presence |
| *Luftrenaren* | air purifier to night speed (23 %); back to Auto when leaving Natt |
| [Hallway welcome lights](blueprints/hallway_welcome_lights.md) | nothing: Hallen uppe stays off (turned off by `script.lampor`). Morgon scene when Natt ends in the dark. |
| Room lights, Hue remotes | Natt brightness / scenes |

### Sunrise (`automation.turn_off_lights_at_sunrise`)

At sunrise: fade out (15 min) every light that is on and labelled **Kvällslampor** or
**Nattlampor**, except lights labelled **Auto** (their own automations handle them); then turn
Nattläge off. All other lights are left alone, including rooms people use (living room, bedroom
ceiling, computer room, Gillestugan).

```jinja
{{ (label_entities('kvallslampor') + label_entities('nightlight'))
   | select('match', '^light\.')
   | reject('in', label_entities('auto'))
   | select('is_state', 'on')
   | unique | list }}
```

To let the house turn a lamp off in the morning, give it the Kvällslampor (or Nattlampor) label.

Consequences:
- The **Hallen uppe ceiling** is not handled here: the [welcome lights](blueprints/hallway_welcome_lights.md)
  turn it on while it's dark (also in the morning) and off at sunrise themselves.
- **Auto rooms** are no longer turned off at sunrise as a fallback. A room whose own automation
  fails to turn its light off (e.g. *Toaletten nere Auto belysning*, which only reacts to sensor
  changes) stays lit until it is migrated to [Room lights](blueprints/room_lights.md), whose
  periodic check catches this.

### How the Hue remotes use it

[Hue Remote V2](blueprints/hue_remote_v2.md) reads `hemmalage` for the scene **On** applies,
but maps Morgon and Kväll to *Twilight* and then picks Morgon or Kväll scenes **by the clock**
(06:00–11:59 Morgon, otherwise Kväll):

| Time (winter) | `hemmalage` | On gives |
|---|---|---|
| sunset −30 min – 05:59 | Kväll | Kväll scenes |
| 06:00 – sunrise +30 min | Morgon | Morgon scenes |
| sunrise +30 min – sunset −30 min | Dag | Dag scenes |
| Nattläge on (after 30 s) | Natt | Natt scenes |

With *Morgon från* at 06:00, the remote's clock rule and `hemmalage` agree.

## Global tuning helpers

| Entity | Value | Used by |
|---|---|---|
| `input_datetime.morgon_fran` ("Morgon från") | 06:00 (time only) | *Hemläge*: end of the night's Kväll, start of Morgon |
| `input_number.ljusstyrka_morgon` ("Ljusstyrka Morgon") | 70 % | [Room lights](blueprints/room_lights.md) v1.1: brightness in Morgon |
| `input_number.ljusstyrka_dag` ("Ljusstyrka Dag") | 100 % | Room lights: brightness in Dag (and without a house mode) |
| `input_number.ljusstyrka_kvall` ("Ljusstyrka Kväll") | 50 % | Room lights: brightness in Kväll |
| `input_number.ljusstyrka_natt` ("Ljusstyrka Natt") | 20 % | Room lights: brightness in Natt / Nattläge |
| `input_number.day_brightness` | 100 % | `door_activated_lights` automations (deprecated); delete when the last room is migrated |
| `input_number.night_brightness` | 10 % | `door_activated_lights` automations (deprecated); delete when the last room is migrated |
| `input_number.door_open_timeout` | 15 min | `door_activated_lights` automations (deprecated) |
| `input_number.presence_timeout` | 5 | leftover input in two automations, not read |

Room-specific helpers (e.g. `input_select.hallen_uppe_mode`, `input_number.hallen_uppe_variant`,
`timer.hallen_nere_manuell_paus`) are documented with the blueprint or automation that uses them.

## Known issues and planned steps

Changes are made one step at a time. This page is updated as each is done.

| # | Issue | Plan |
|---|---|---|
| ✔ 1 | Guest protection had no effect (no entity had the `guest` label); `tillat_gastrumsautomationer` was unused. | Done: area label + `script.lampor` reads area labels; sensor deleted. |
| ✔ 3 | A forgotten Gästläge → *Lämna hemmet* locks and turns off all lights with guests inside. | Done: `aktivitet_inomhus` (doors only, because of pets) delays "all off" until 15 min without activity; locking stays immediate; `from: on` and `mode: restart` added. |
| ✔ 4 | *Hemläge sync* set Natt immediately when Nattläge turned on, bypassing the 30 s grace timer; *Nattläge - Fördröjning* turned off `input_boolean.nattlage_aktivt`, which doesn't exist; two automations wrote `hemmalage` and disagreed in daylight. | Done: one automation *Hemläge* replaces *Hemläge - Synca läge*, *Nattläge - Fördröjning*, *Nattläge - Aktivera efter fördröjning* and `timer.nattlage_grace`. Natt at any time of day after 30 s grace. |
| ✔ 5 | *Komma hem* never ran (last in Feb): its condition (`huset_ar_besatt` off) contradicted its trigger, so e.g. the patio overhang stayed off after coming home after dark. It also set the hallway light. | Done: trigger `off → on`, condition removed, hallway step removed (welcome lights own it), new condition "only when dark". |
| ✔ 6 | *Turn off lights at sunrise* faded out every light in the lower floor, Garderob, Hallen uppe, kitchen, bedroom, living room and stairs, even in use. Context-based "only lights the house turned on" isn't possible: several lights lose the automation context. | Done: label-based, only Kvällslampor + Nattlampor (not Auto). Also catches two Nattlampor stair lamps the old area list missed. |
| ✔ 7 | Without Nattläge, hemmalage was **Morgon from midnight**, so rooms lit at Morgon brightness at night (e.g. when only guests are home). | Done: Kväll lasts until *Morgon från* (06:00, new helper). Automatic Natt was rejected: Natt triggers all-off, the bedroom's goodnight scene and the purifier, so it stays tied to Nattläge. The Hue remotes are unchanged. |
| ✔ 8 | [Room lights](blueprints/room_lights.md) set brightness per automation instead of globally. | Done: v1.1 reads the four `input_number.ljusstyrka_*` helpers; a room can keep a fixed value for a mode by leaving that helper empty. |
| ✔ – | `scene.kvallsbelysning_inne` included `light.hallen_uppe_taklampor` and raced the welcome lights at sunset. The hallway was also dark at night (Nattläge turned it off) and in the morning before sunrise. | Done: hallway removed from the scene; welcome lights v0.4 keep it lit while dark outside Nattläge (Kväll, Morgon); off in Nattläge; turned off at sunrise by the welcome lights themselves (v0.5). |
| ✔ – | The Hallen uppe Natt and Morgon scenes referenced light entities that no longer existed, so they lit nothing (also from the Hue remote). | Done: re-saved with `light.hallen_uppe_taklampor`. |
| – | Two lists describe the same lights: the Nattlampor/Kvällslampor labels (what the all-off leaves on, what sunrise turns off) and the scenes (how they look). They drift: `koket_fonsterlampa_syd_1/_2` aren't protected by the label (turned off, then on again by the night scene), and `lampa_trappen_vanster_new`/`_hoger_new` are labelled but in no scene. The all-off also sends to a Z2M group and its bulbs (bedroom ceiling: 4 Zigbee commands for one lamp); the hallway's 6 commands go over Thread (Matter has no groups in HA). | Planned: one **Nattbelysning** scene (replaces `scene.nattlage` + `scene.koket_nattlage`); the all-off leaves on the lights in Nattbelysning and sends to Z2M groups first; sunrise turns off the lights in Kvällsbelysning + Nattbelysning; then both labels are removed. Bedroom window lamp into Kvällsbelysning. |
| – | *Sovrum - Närvarostyrd scen* turns on `light.sovrum_kvallampa` and `light.lampa_sovrummet_fonster` (20 %), which don't exist, so that step does nothing. | Replace the step with a bedroom scene using the current lights. |
| – | *Lampor - Nattläge* has a `godmorgon` trigger with no action. | Remove the trigger. |
| – | Pets trigger the motion/presence sensors (Hallen nere, Tvättstugan mmWave, Sovrummet FP2), so they may turn lights on, e.g. at night. | Open question: is it a problem in practice? |
