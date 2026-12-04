# Presence, guests and house modes

How the house knows **who is home** and **what mode it is in**. Everything else (room lights,
hallway, remotes, night lights) only *reads* this state. These helpers live in the HA UI, not in
this repo; this page is their documentation. Update it whenever one of them changes.

```
person.* (Settings → People) ──► binary_sensor.anvandare_hemma ──┐
input_boolean.gastlage (manual) ─────────────────────────────────┴──► binary_sensor.huset_ar_besatt

sun + input_boolean.nattlage ──► Hemläge sync ──► input_select.hemmalage (Morgon/Dag/Kväll/Natt)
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

### Used by

| Consumer | How |
|---|---|
| *Lämna hemmet* | `huset_ar_besatt` off for 10 s → lock the front door, run `script.lampor` |
| *Komma hem* | `huset_ar_besatt` → on (see known issues) |
| *Sovrum - Närvarostyrd scen* | condition `huset_ar_besatt` on |
| [Hallway welcome lights](blueprints/hallway_welcome_lights.md) | arrival = `huset_ar_besatt` off → on; sunset only if on |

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
| Auto (`auto`) | `script.lampor` | Lights controlled by their own automation; never turned off by "all off". |
| Nattlampor (`nightlight`) | `script.lampor` | Night lights; left on by "all off". |
| Gäster (`guest`) | `script.lampor` | Guest rooms/lights, see above. |
| Dag / Morgon / Kväll / Natt | [Hue Remote V2](blueprints/hue_remote_v2.md), [welcome lights](blueprints/hallway_welcome_lights.md) | Scene labels per mode. |
| Utomhus, Semester, Kvällslampor | — | Not read by any automation today. |

## House mode

| Entity | Options / type | Written by |
|---|---|---|
| `input_select.hemmalage` ("Hemmaläge") | Morgon, Dag, Kväll, Natt | *Hemläge - Synca läge*, *Nattläge - Aktivera efter fördröjning* |
| `input_boolean.nattlage` ("Nattläge") | toggle | manual; turned **off** by *StrumpTelefon* and *Turn off lights at sunrise* |
| `input_boolean.tyst_lage` ("Tyst läge") | toggle | *Tyst läge*: on when Annika comes home, off when she leaves |
| `timer.nattlage_grace` | 30 s | *Nattläge - Fördröjning* |

**Hemläge - Synca läge** runs every 10 min, at HA start, when Nattläge changes, and at
sunrise +30 min / sunset −30 min:

1. Nattläge on → **Natt**.
2. Otherwise, from 30 min before sunset until midnight → **Kväll**.
3. Otherwise, from midnight until 30 min after sunrise → **Morgon**.
4. Otherwise → **Dag**.

**When hemmalage becomes Natt**, *Lampor - Nattläge* runs `script.lampor` and then activates
`scene.koket_nattlage` and `scene.nattlage`.

## Global tuning helpers

| Entity | Value | Used by |
|---|---|---|
| `input_number.day_brightness` | 100 % | `door_activated_lights` automations (deprecated) |
| `input_number.night_brightness` | 10 % | `door_activated_lights` automations (deprecated) |
| `input_number.door_open_timeout` | 15 min | `door_activated_lights` automations (deprecated) |
| `input_number.presence_timeout` | 5 | leftover input in two automations, not read |

Room-specific helpers (e.g. `input_select.hallen_uppe_mode`, `input_number.hallen_uppe_variant`,
`timer.hallen_nere_manuell_paus`) are documented with the blueprint or automation that uses them.

## Known issues and planned steps

Changes are made one step at a time. This page is updated as each is done.

| # | Issue | Plan |
|---|---|---|
| ✔ 1 | Guest protection had no effect (no entity had the `guest` label); `tillat_gastrumsautomationer` was unused. | Done: area label + `script.lampor` reads area labels; sensor deleted. |
| 3 | A forgotten Gästläge → *Lämna hemmet* locks and turns off all lights with guests inside. | Only turn off lights if no indoor motion for ~15 min; locking stays immediate. |
| 4 | *Hemläge sync* sets Natt immediately when Nattläge turns on, bypassing the 30 s grace timer; *Nattläge - Fördröjning* turns off `input_boolean.nattlage_aktivt`, which doesn't exist. | One automation owns Nattläge → grace → Natt. |
| 5 | *Komma hem* never runs: its condition (`huset_ar_besatt` off) contradicts its trigger. It also sets the hallway light. | Remove the condition and the hallway step. |
| 6 | *Turn off lights at sunrise* fades out occupied rooms. | Only turn off empty rooms. |
| 7 | Without Nattläge, hemmalage is **Morgon from midnight**, so rooms light at Morgon brightness at night (e.g. when only guests are home). | Automatic Natt at a set time when Nattläge isn't set. |
| 8 | [Room lights](blueprints/room_lights.md) sets brightness per automation instead of globally. | v1.1: optional global brightness helpers. |
| – | `scene.kvallsbelysning_inne` includes `light.hallen_uppe_taklampor` and races the welcome lights at sunset. | Remove the hallway from the scene. |
| – | *Lampor - Nattläge* has a `godmorgon` trigger with no action. | Remove the trigger. |
