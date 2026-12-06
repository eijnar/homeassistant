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
| [*Sovrummet - Kvällsmys vid närvaro*](#bedroom-presence) | condition `huset_ar_besatt` on |
| [Hallway welcome lights](blueprints/hallway_welcome_lights.md) | front door unlocked/opened while `huset_ar_besatt` is off (or turned on < 5 min ago). Since v0.8.0 Hallen uppe runs on motion sensors, so arrival and sunset no longer light it, and motion doesn't ask `huset_ar_besatt`. |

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
  Toaletten nere, Garderoben, Fermenteringsrummet, Sovrummet, Sovrummet altandörr). Serverrummet's
  sensor moved to Toaletten nere on 6 Dec 2026 and kept its label.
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
- [`script.lampor`](#all-off-scriptlampor) (the "turn everything off" script, run by
  *Lampor - Nattläge* and *Lämna hemmet*) skips, while Gästläge is on, every light with the label
  or in an area with the label:

  ```jinja
  {% set guest = (label_entities('guest')
                  + (label_areas('guest') | map('area_entities') | sum(start=[])))
                 if is_state('input_boolean.gastlage', 'on') else [] %}
  ```

With Gästläge off, guest rooms are treated like any other room.

## Other labels used by automations

| Label (ID) | Used by | Meaning |
|---|---|---|
| Auto (`auto`) | `script.lampor` | Lights controlled by their own automation; never turned off by "all off". (Sunrise only turns off Auto lights that are in a Kvällsbelysning scene, e.g. the outdoor lights.) |
| Kvällsbelysning (`kvallsbelysning`) | *Kvällsbelysning*, *Turn off lights at sunrise* | **On scenes.** Turned on at sunset; their lights are turned off at sunrise. See [scene labels](#scene-labels). |
| Nattbelysning (`nattbelysning`) | *Lampor - Nattläge*, `script.lampor`, *Turn off lights at sunrise* | **On scenes.** Turned on when the house goes to Natt; their lights are left on by "all off" and turned off at sunrise. |
| Gäster (`guest`) | `script.lampor` | Guest rooms/lights, see above. |
| Aktivitet (`aktivitet`) | `binary_sensor.aktivitet_inomhus` | Sensors that show people, not pets, see above. |
| Dag / Morgon / Kväll / Natt | [Hue Remote V2](blueprints/hue_remote_v2.md), [welcome lights](blueprints/hallway_welcome_lights.md) | Scene labels per mode. |
| Nattlampor (`nightlight`), Kvällslampor (`kvallslampor`) | — | No longer read; replaced by the scene labels. To be removed (step 3 below). |
| Utomhus, Semester | — | Not read by any automation today. |

## Scenes and automations

**Scenes decide how the house looks; automations decide when.** To change a level or colour,
edit the scene in the scene editor and test it there. Automations only pick which scene to apply.

| What | When (automation) | Look (scene) |
|---|---|---|
| Evening | *Kvällsbelysning*, at sunset (100 s fade-in) | every scene labelled **Kvällsbelysning**: `scene.kvallsbelysning_inne` (**mood lights only**: kitchen and bedroom window lamps, stairwell) and `scene.kvallsbelysning_ute` (facade, balcony and patio overhangs, 100 %) |
| Night | *Lampor - Nattläge*, when `hemmalage` becomes Natt | [`script.lampor`](#all-off-scriptlampor) turns everything off, then every scene labelled **Nattbelysning**: `scene.nattbelysning` (stairwell, kitchen window lamps, dimmed) |
| Morning | *Turn off lights at sunrise* | fades out the lights in both labels' scenes, see [Sunrise](#sunrise-automationturn_off_lights_at_sunrise) |
| Hallway (Hallen uppe) | [Hallway welcome lights](blueprints/hallway_welcome_lights.md), on motion while the sun is down, off 3 min after the last motion; turned off by hand, motion leaves it off for 15 min | the hallway's labelled scenes (Dag, Morgon, Kväll, Natt), the same ones its Hue remote uses |
| Rooms with a Hue remote | [Hue Remote V2](blueprints/hue_remote_v2.md) | the room's labelled scenes |
| Bedroom (Sovrummet) | [*Sovrummet - Kvällsmys vid närvaro*](#bedroom-presence), on presence in Kväll and at Natt | `scene.kvallsmys`, `scene.sovrummet_godnatt` |
| Bedroom ceiling (Sovrummet) | [*Sovrummet - Takknapp vid dörren*](#bedroom-ceiling-button), the button by the door | `scene.sovrummet_taklampa` (80 %), `scene.sovrummet_taklampa_natt` (30 %) |

Exception: [Room lights](blueprints/room_lights.md) in utility rooms set brightness from the
global helpers, because a scene per room and mode would be overkill for one ceiling light.

Lights that aren't mood lights (e.g. the hallway ceiling) are kept out of
`scene.kvallsbelysning_inne`, so each light has one automation that turns it on.

### Bedroom presence

Sensor: an **Aqara FP2** (mmWave) on the HomeKit Controller integration, re-paired 5 Dec 2026
after a move. It covers the **whole room as one zone** (no bed/floor zones; the room is too small
for them), so someone asleep in bed counts as present all night and "got out of bed" can't be
detected.

| Entity | What |
|---|---|
| `binary_sensor.sovrummet_narvaro` (*Sovrummet FP2 Närvaro*) | someone in the room |
| `sensor.sovrummet_ljusniva` (*Sovrummet FP2 Ljusnivå*) | light level, lx (not used yet) |

Automation *Sovrummet - Kvällsmys vid närvaro* (`automation.sovrummet_kvallsmys_vid_narvaro`),
only while `huset_ar_besatt` is on and Tyst läge is off:

| When | Does |
|---|---|
| Kväll, someone enters, bed lamp and ceiling off, and no active scene in the room other than *Kvällsläge (tomt)* ([active scene sensor](dashboards.md#active-scene-sensor)) | `scene.kvallsmys`: bed lamp and window lamp 70 % (no fade) |
| No presence for 1 min, any Hemläge, whoever turned the lamps on | Kväll with the window lamp on: `scene.sovrummet_kvallslage_tomt` (bed lamp and ceiling off, window lamp 50 % as in *Kvällsbelysning*). Otherwise: bed lamp and ceiling off, window lamp untouched |
| `hemmalage` becomes Natt | `scene.sovrummet_godnatt` (all off, curtain closed) |
| Morning or daytime, someone enters; Hemläge changes while someone is there | nothing |

- **Never overrides a choice while someone is there:** a scene picked by hand (Säxxy tajm,
  Godnatt, …) or lamps adjusted by hand clear or change the active scene, so walking in doesn't
  replace them.
- **An empty room goes dark:** after 1 min without presence the bed lamp and ceiling go off
  whatever turned them on. The FP2 detects people who sit or lie still, so this is safe enough;
  if it ever loses someone, moving brings *Kvällsmys* back in Kväll (other times: turn the lamps
  on again).
- **No morning scene:** presence can't tell asleep from awake, so *Godmorgon* stays manual
  (dashboard, remote).
- **The window lamp follows *Kvällsbelysning*:** *Kvällsmys* raises it to 70 % while someone is
  in the room; when the room empties in Kväll, *Kvällsläge (tomt)* puts it back to 50 %, the same
  level as `scene.kvallsbelysning_inne` (keep the two equal). A window lamp switched off by hand
  stays off.
- Stores 20 traces.

### Bedroom ceiling button

The IKEA RODRET by the door (*knapp-sovrummet-dörren*, Zigbee2MQTT) controls the ceiling
(`light.lampor_sovrummet_tak`, a Z2M group of three TRÅDFRI GU10) through HA. It used to be
bound directly to the bulbs, but then they came on at their last level: the IKEA bulbs have no
*On level* setting (only *Current level startup*, which applies after a power cut), so a direct
bind can't give a level per Hemläge.

Automation *Sovrummet - Takknapp vid dörren* (`automation.sovrummet_takknapp_vid_dorren`),
`mode: restart`, MQTT triggers on `zigbee2mqtt/knapp-sovrummet-dörren/action`:

| Press | Does |
|---|---|
| On | Natt: `scene.sovrummet_taklampa_natt` (30 %); Morgon, Dag, Kväll: `scene.sovrummet_taklampa` (80 %). Both 2202 K |
| Off | ceiling off (no fade) |
| Hold up / down | ±10 % every 0.3 s, at most 10 steps; letting go (`brightness_stop`) restarts the automation, which ends the loop |

- **Setup in Zigbee2MQTT:** the remote's *Bind* tab must not list the ceiling group or bulbs, and
  must list the Coordinator, otherwise the presses never reach HA. A battery remote picks up a
  bind change only when it wakes, so press it once after changing the bind.
- **No fades when turning the ceiling off:** Z2M fades out by dimming to the bottom and then
  switching off, so the bulbs remember a level of 1/255. That used to make the bound button turn
  the ceiling on almost dark.
- The presence automation still turns the ceiling off when the room is empty; this is the only
  automation that turns it on.

### Scene labels

The labels **Kvällsbelysning** and **Nattbelysning** go on **scenes**, not on lights. The scenes are
the single list of which lights belong to evening and night lighting, and how they look:

- **Add a light to the evening lighting:** add it to a Kvällsbelysning scene, or create a scene
  (e.g. per room) and give it the label. No automation needs changing.
- **Night lights:** a light in a Nattbelysning scene is turned on at Natt, kept on by "all off"
  (also when leaving home), and turned off at sunrise.
- **In a scene, list the group, not its bulbs** (e.g. `light.koket_fonsterlampor`,
  `light.lampor_trappen_vaggbelysning`). "All off" sends to the outermost group, so a bulb listed
  on its own inside a group that is in an area would be turned off with that group.
- *Kvällsbelysning* and *Lampor - Nattläge* target the label (`scene.turn_on` with `label_id`), so
  a new labelled scene is picked up at once.

### All off (`script.lampor`)

Run by *Lampor - Nattläge* and *Lämna hemmet*. Turns off every light that is on, except:
- lights labelled **Auto** (their own automation handles them);
- the lights in **Nattbelysning** scenes, and their group members;
- guest rooms while Gästläge is on (see [Guest rooms](#guest-rooms)).

What counts as a lamp, to send as few commands as possible:
- **A lamp is a light entity with an area.** Group member bulbs without an area (bedroom ceiling,
  stair lamps, outdoor bulbs) are reached through their group.
- **Only the outermost group gets the command.** A light that is a member of another area light is
  skipped: HA groups list members in `entity_id`, Z2M groups in `group_entities`. So Gillestugan's
  bulbs, which have an area, are turned off with 2 Z2M group commands instead of 10.
- Only lights that are on, one at a time with 250 ms between them.

Today that is at most 15 commands, against 48 lights with an area.

### Light networks

| Network | Lights | Groups |
|---|---|---|
| **Matter over Thread** (12) | Hallen uppe ceiling ×6, kitchen window bulbs ×4, bedroom bedside and window lamps | None in HA; HA groups send one command per bulb. Doesn't load Zigbee. |
| **Zigbee** via Zigbee2MQTT (44) | everything else (stairwell, stair lamps, bedroom ceiling, Room lights rooms, outdoor) | Z2M groups: one message reaches every bulb in the group. |

To keep Zigbee traffic low, send commands to Z2M groups rather than to their bulbs one by one,
and don't send to lights that are already in the target state.

**Matter over Thread:**
- **No groups:** Matter has multicast groups, but HA's Matter integration doesn't support them
  (as of HA 2026.12). An HA light group sends one command per bulb, all at once; on a healthy
  mesh all six Hallen uppe bulbs answer within 0.1–0.4 s.
- **Every bulb is a Thread router** and carries traffic for its neighbours. **Don't cut power to a
  Thread bulb** (wall or cord switch): the mesh then re-routes for a few minutes, nearby bulbs
  answer slowly (seconds, with retries), and a bulb that depended on it can drop out and miss
  commands. On 6 Dec 2026 cutting the bedroom bedside lamp took the bedroom window lamp offline
  (its best link was the bedside lamp), so it missed *Godnatt*, and Hallen uppe took up to 10 s
  to react.
- **One border router:** the Apple device *Vardagsrummet* is the only Thread border router. The
  bedroom lamps and the hallway bulbs on the bedroom side reach it only weakly (-85 to -90 dBm).
  A second Apple border router (Apple TV, HomePod mini) upstairs would give redundancy and a
  shorter path. The network map: *Settings → Devices & services → Matter* (or the
  `matter/network_topology` command).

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
| *Lampor - Nattläge* | [`script.lampor`](#all-off-scriptlampor) (all off except Auto, Nattbelysning lights and guest rooms), then the scenes labelled Nattbelysning |
| [*Sovrummet - Kvällsmys vid närvaro*](#bedroom-presence) | `scene.sovrummet_godnatt` |
| *Luftrenaren* | air purifier to night speed (23 %); back to Auto when leaving Natt |
| [Hallway welcome lights](blueprints/hallway_welcome_lights.md) | nothing: Hallen uppe stays off (turned off by `script.lampor`) and motion is ignored in Nattläge. When Natt ends it stays dark until someone walks through it (motion, since v0.8.0). |
| Room lights, Hue remotes | Natt brightness / scenes |

### Sunrise (`automation.turn_off_lights_at_sunrise`)

Alias *Turn off lights at sunrise*, shown in HA as *Släck kvälls- och nattbelysning vid
soluppgång* (renamed 5 Dec 2026 from *Släck inomhuslampor vid soluppgång*, since it now also turns
off the outdoor lights; the entity ID is unchanged).

At sunrise: fade out (15 min) every light that is on and is in a scene labelled
**Kvällsbelysning** or **Nattbelysning** (today: kitchen and bedroom window lamps, stairwell, and
the facade, balcony and patio overhangs); then turn Nattläge off. All other lights are left alone,
including rooms people use (living room, bedroom ceiling, computer room, Gillestugan).

```jinja
{{ (label_entities('kvallsbelysning') + label_entities('nattbelysning'))
   | select('match', '^scene\.')
   | map('state_attr', 'entity_id') | select | sum(start=[])
   | select('match', '^light\.') | unique
   | select('is_state', 'on') | list }}
```

Whatever turns a light on in the evening or at night also turns it off in the morning: to add a
light, add it to one of the labelled scenes.

Consequences:
- The **Hallen uppe ceiling** is not handled here: the [welcome lights](blueprints/hallway_welcome_lights.md)
  turn it on at motion while it's dark and off when the hallway is empty (since v0.8.0).
- **Auto rooms** are not turned off at sunrise as a fallback; [Room lights](blueprints/room_lights.md)'
  periodic check turns off a light its room automation missed.
- The outdoor lights fade out over 15 min (the old *Utomhuslampor vid solnedgång* turned them off at
  once).

### How the Hue remotes use it

[Hue Remote V2](blueprints/hue_remote_v2.md) v0.6.0 starts from `hemmalage` when **On** turns
a room on, unless the room's own choice (Up/Down/Hue) was made after `hemmalage` last changed;
then it keeps that choice. Morgon and Kväll map to the room mode *Twilight*, whose scenes carry
the Morgon or Kväll label as `hemmalage` says:

| Time (winter) | `hemmalage` | On gives (no newer room choice) |
|---|---|---|
| sunset −30 min – 05:59 | Kväll | Kväll scenes |
| 06:00 – sunrise +30 min | Morgon | Morgon scenes |
| sunrise +30 min – sunset −30 min | Dag | Dag scenes |
| Nattläge on (after 30 s) | Natt | Natt scenes |

Twilight chosen by hand while `hemmalage` is Dag or Natt uses the clock (06:00–11:59 Morgon,
otherwise Kväll).

## Global tuning helpers

| Entity | Value | Used by |
|---|---|---|
| `input_datetime.morgon_fran` ("Morgon från") | 06:00 (time only) | *Hemläge*: end of the night's Kväll, start of Morgon |
| `input_number.ljusstyrka_morgon` ("Ljusstyrka Morgon") | 70 % | [Room lights](blueprints/room_lights.md) v1.1: brightness in Morgon |
| `input_number.ljusstyrka_dag` ("Ljusstyrka Dag") | 100 % | Room lights: brightness in Dag (and without a house mode) |
| `input_number.ljusstyrka_kvall` ("Ljusstyrka Kväll") | 50 % | Room lights: brightness in Kväll |
| `input_number.ljusstyrka_natt` ("Ljusstyrka Natt") | 20 % | Room lights: brightness in Natt / Nattläge |

Room-specific helpers (e.g. `input_select.hallen_uppe_mode`, `input_number.hallen_uppe_variant`)
are documented with the blueprint or automation that uses them. The old `door_activated_lights`
helpers (`input_number.day_brightness`, `night_brightness`, `door_open_timeout`,
`presence_timeout`) and `timer.hallen_nere_manuell_paus` were deleted on 5 Dec 2026.

## Device health

The check lives in one place, the template sensor `sensor.enhetshalsa` (*Enhetshälsa*, below).
The automation *System - Daglig enhetskontroll* (`automation.system_daglig_enhetskontroll`) sends
its `report` every day at **18:00**, and the Hem dashboard's
[Enheter tab](dashboards.md#enheter) shows its lists. If the report has anything, the automation creates an HA notification
("Enhetskontroll", `notification_id: enhetskontroll`, the bell in the sidebar) and pushes the same
text to the phones that are home (the same lookup as the
[appliance notifications](dashboards.md#appliance-notifications)). If all is well it sends nothing
and clears the previous day's notification.

| Line | Finds | Source |
|---|---|---|
| Offline | battery devices whose battery sensor is `unavailable` | Zigbee2MQTT's availability marks a battery device offline after about 25 h without contact; no list, new devices are covered |
| Lågt batteri | battery sensors below 20 %, and battery binary sensors that are on | every `device_class: battery` entity, except phones and computers (`mobile_app`) |
| Ingen rörelse | motion sensors without motion for longer than their limit | `sensor.senaste_rorelse`, below |

**Why not "last reported":** every HA or Zigbee2MQTT restart rewrites all states, so
`last_reported` / `last_changed` look fresh after each restart (both restarted twice on
5 Dec 2026). A sensor that still talks to Z2M but no longer detects anything (Toaletten nere,
Dec 2026) is only caught by the motion check.

**`sensor.senaste_rorelse`** (*Senaste rörelse*) is a trigger-based template sensor in
`configuration.yaml` (under `template:`). It fires when a listed motion sensor goes `off` → `on`.
State: the time of the last motion anywhere. Attributes: `sensors` (`{entity_id: time}`) and
`started` (when it first fired; a sensor that has never fired counts from then). Trigger-based
template sensors keep their state across restarts.

**`sensor.enhetshalsa`** (*Enhetshälsa*) is a trigger-based template sensor in
`configuration.yaml`, recomputed every 15 minutes and at HA start. State: the number of problems
(offline + low battery + no motion). Attributes:

| Attribute | Content |
|---|---|
| `offline`, `low`, `stale` | lists of device names with problems, one per report line |
| `report` | the text the automation sends (empty when all is well) |
| `batteries` | every battery device: `name`, `area`, `level` (-1 without a reading), `state`; lowest first |
| `motion` | every tracked motion sensor: `name`, `last` (time of last motion, or none), `limit` (h), `stale`, `state` |

So the report the 18:00 automation sends can be up to 15 minutes old.

Limits (`max_hours` in `sensor.enhetshalsa`):

| Motion sensor | Limit |
|---|---|
| Toaletten nere PIR, Hallen nere trappen / gillestugan PIRs, Hallen uppe PIR 1 / PIR 2 (`binary_sensor.hallen_uppe_hallen_uppe_pir_1_belaggning`, `binary_sensor.hallen_uppe_pir_2_belaggning`), Sovrummet FP2 | 48 h |
| Tvättstugan mmWave (`binary_sensor.presence_sensor_1_presence`) | 96 h |
| Pannrummet PIR | 7 days |
| Serverrummet PIR | 14 days |

- **A new motion sensor goes in two places:** the trigger list of `sensor.senaste_rorelse` and
  `max_hours` in `sensor.enhetshalsa`.
- An offline motion sensor is listed under *Offline*, not *Ingen rörelse*.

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
| ✔ – | Nattläge ended at 07:20 from a phone's Focus (*StrumpTelefon*) while someone was still asleep, and the welcome lights put the Morgon scene on in Hallen uppe; one bulb shines into the bedroom. | Done (5 Dec 2026): welcome lights v0.6.0 with *Light up in the morning* off for Hallen uppe; the hallway stays dark in the morning until someone turns it on (Hue remote, dashboard). |
| ✔ – | The Hallen uppe Natt and Morgon scenes referenced light entities that no longer existed, so they lit nothing (also from the Hue remote). | Done: re-saved with `light.hallen_uppe_taklampor`. |
| ✔ – | Two lists described the same lights: the Nattlampor/Kvällslampor labels (what the all-off leaves on, what sunrise turns off) and the scenes (how they look), and they drifted. The all-off also sent to a Z2M group and its bulbs (bedroom ceiling: 4 Zigbee commands for one lamp; Gillestugan: 12). Outdoor lights had their own sunset/sunrise automation. | Done (5 Dec 2026): [scene labels](#scene-labels) Kvällsbelysning and Nattbelysning; new `scene.kvallsbelysning_ute`; *Kvällsbelysning* (renamed from *Kvällsbelysning inomhus*) and *Lampor - Nattläge* target the labels; `script.lampor` keeps Nattbelysning lights on and sends only to the outermost group (HA and Z2M); sunrise reads the scenes. *Utomhuslampor vid solnedgång* switched off. |
| – | Leftovers from the scene labels. | Step 3, after one full sunset → Natt → sunrise cycle: delete *Utomhuslampor vid solnedgång*, `scene.nattlage` and `scene.koket_nattlage`; remove the Nattlampor and Kvällslampor labels. |
| ✔ – | *Sovrum - Närvarostyrd scen* turned on `light.sovrum_kvallampa` and `light.lampa_sovrummet_fonster` (20 %), which don't exist, so that step did nothing. Four bedroom scenes (Dagläge, Godmorgon på riktigt, Godnatt, Kvällsmys) also pointed at the old `light.lampa_sovrummet_sanglampa` / `light.lampa_sovrummet_fonster`, so they skipped those lamps. | Done (5 Dec 2026): the scenes use `light.sovrummet_sanglampa` / `light.sovrummet_fonsterlampa` (same levels); `scene.sovrummet_kvallslage_tomt` also turns the bed lamp off. In Kväll the automation applies that scene whenever the room is empty (instead of the missing lamp), and after 3 min without presence (instead of all off + the missing window lamp). |
| – | *Sovrum - Närvarostyrd scen* (off since at least 2 Dec) put a scene on every time presence or Hemläge changed: it replaced scenes picked by hand, applied Dagläge (all off) when someone walked in by day, and lit *Godmorgon* on a sleeping person when Nattläge ended. It also set the window lamp to 20 % when the room was empty, against *Kvällsbelysning*'s 50 %. | 5 Dec 2026: replaced by [*Sovrummet - Kvällsmys vid närvaro*](#bedroom-presence) on the re-paired FP2. Delete the old automation after a few evenings with the new one. |
| ✔ – | *Lampor - Nattläge* had a `godmorgon` trigger with no action. | Done: removed with the scene labels. |
| ✔ – | Pets trigger the motion/presence sensors (Hallen nere, Tvättstugan mmWave, Sovrummet FP2), so they may turn lights on, e.g. at night. | Closed (5 Dec 2026): not a problem in practice. Pets only reach some areas, and at night the lights come on at the low Natt level. |
