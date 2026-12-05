# Roadmap

Planned improvements, roughly in priority order. Move an item to **Done** (with the date and
a link to its docs or PR) when it ships, and keep the details in the docs page it belongs to.

Not on the list: **backups.** The HA VM is backed up twice a day outside HA, in addition to
HA's own nightly automatic backup (local only).

## Next

### 1. Appliance "done" notifications

The washing machine and dishwasher have *running* helpers
([Appliance helpers](dashboards.md#appliance-helpers)), but nothing tells anyone when a run ends.

- An automation that sends a phone notification when `…_tvattmaskinen_kor` or
  `binary_sensor.koket_diskmaskinen_kor` has been off for 3 min after a run of at least 10 min
  (ignores the short off/on blips at the start of a program, and HA restarts).
- Later: a "Tvätten är klar" / "Disken är klar" tile on the Hem dashboard, set by the same
  automation and cleared when the door is opened or after a few hours (needs a helper per
  appliance; see the note under [Hem (start page)](dashboards.md#hem-start-page)).
- Both helpers worked on 5 Dec 2026 (washer 13:36–16:13, dishwasher 13:27–15:13 and
  19:18–21:02), so the thresholds hold.

### 2. Warn about silent devices and low batteries

The Toaletten nere PIR stopped reporting on 2 Dec 2026 and nobody noticed for three days; the
Serverrummet PIR went offline the same day. Nothing in HA warns about this today.

- A daily check (e.g. 09:00) that lists battery devices that haven't reported for more than
  24 h, or report below ~20 %, and sends the list to a phone (or a dashboard card).
- Zigbee2MQTT replays the last battery value after a restart, so "last reported" matters more
  than the percentage. Z2M's *last seen* (or its availability feature) is the reliable source.

### 3. Fix devices that are unavailable

77 entities were unavailable on 5 Dec 2026. Real faults among them:

| Device | Entity | Note |
|---|---|---|
| Toaletten nere PIR (VALLHORN) | `binary_sensor.sensor_toaletten_nere_rorelsevakt_occupancy` | silent since 2 Dec; new batteries, else re-pair |
| Serverrummet PIR | `binary_sensor.sensor_serverrummet_rorelsevakt_serverrack_occupancy` | offline since 2 Dec |
| Hallen nere Taklampa grovingång | `light.lampa_hallen_nere_taklampa_grovingang` | lamp unavailable |
| Curtain remote, Sovrummet | `knapp-sovrummet-gardinkontroll` | unavailable |
| Sonos, Sovrummet | `media_player.sovrummet` | unavailable |
| Datarummet climate (Bluetooth) | `sensor.datarummet_bluetooth_living_room_temperature` | offline |

The rest is clutter: iPhone and MacBook app sensors, and Powercalc entities for lamps that no
longer exist. Hide or remove them so lists and searches stay readable.

### 4. Bedroom bedside button

Check whether *knapp-sovrummet-nattduksbord* is bound directly to the ceiling in Zigbee2MQTT,
like the door button was. If so, unbind it and handle it in HA
([Bedroom ceiling button](presence-and-modes.md#bedroom-ceiling-button)).

## Later

- **Toaletten nere door sensor:** with door + motion, Room lights can use wasp-in-a-box, so the
  light stays on while someone sits still ([Room lights](blueprints/room_lights.md)).
- **Gillestugan and Relax motion sensors:** both rooms are door-only today.
- **`script.notify_household_when_home`** lists `person.johan_andersson` and one phone, which
  goes against the presence rule in [CLAUDE.md](../CLAUDE.md) (no `person.*` lists). Rework it
  (or drop it) when building the notifications above.
- **Presence dot on the dashboard:** show `binary_sensor.sovrummet_narvaro` on the bedroom tile.
- **Yale lock:** review its setup (parked on 5 Dec 2026).

## Cleanup

Each needs an OK (and the backup question) before deleting in HA:

- `automation.sovrummet` (*Sovrum - Närvarostyrd scen*, off): replaced by
  [*Sovrummet - Kvällsmys vid närvaro*](presence-and-modes.md#bedroom-presence); delete after a
  few evenings.
- Sunset leftovers: `automation.utomhuslampor_vid_solnedgang`, `scene.nattlage`,
  `scene.koket_nattlage`, and the labels `nightlight` / `kvallslampor`.

## Done

- 5 Dec 2026: bedroom presence automation on the re-paired FP2, ceiling button through HA,
  active scene on the dashboard ([presence-and-modes.md](presence-and-modes.md#bedroom-presence),
  [dashboards.md](dashboards.md#active-scene-sensor)).
