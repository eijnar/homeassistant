#!/usr/bin/env python3
"""Generate the "Hem" dashboard (dashboards/hem.yaml) for Bubble Card 3.4.x + Mushroom 5.x.

Edit the FLOORS / HOUSE_ACTIONS tables, then run from the repo root:
    python3 dashboards/build_hem.py
and paste dashboards/hem.yaml into the dashboard's raw configuration editor
(or ask Claude to write it through ha-mcp). See docs/dashboards.md.
"""
import json
import pathlib

import yaml

THEME = "Glöd"
ACCENT = "#E8A33D"
ACCENT_BG = "rgba(232, 163, 61, 0.20)"
# Lit room tile: amber glow over the normal tile colour
ACCENT_TILE = ("linear-gradient(135deg, rgba(232, 163, 61, 0.26), rgba(232, 163, 61, 0.06)), "
               "var(--bubble-main-background-color)")
OUTDOOR_TEMP = "sensor.sensor_outdoor_temp_temperature_2"
# Template sensor helper "Tända lampor" (created in the HA UI / by Claude): number of ALL_LAMPS
# that are on. Its template is printed by `python3 dashboards/build_hem.py --sensor-template`.
LIT_SENSOR = "sensor.tanda_lampor"
# Trigger-based template sensor in configuration.yaml: which room scene is active. Attribute
# `rooms` = {room_key: {scene, since}}. Printed by `build_hem.py --active-scene-template`.
ACTIVE_SCENES = "sensor.aktiva_scener"
SCENE_GRACE = 20        # seconds after a scene during which light updates are its own fade-in
# Trigger-based template sensor in configuration.yaml (see docs/dashboards.md): state = today's
# mean so far, attribute `days` = [{date, max, min, mean}] for the last 7 days, refreshed every 15 min.
TEMP_DAYS_SENSOR = "sensor.utetemperatur_per_dygn"
# Graph colours by temperature: cold blue -> amber -> warm red
TEMP_COLORS = [
    {"value": -10, "color": "#4FA3F7"},
    {"value": 0, "color": "#8CC8F5"},
    {"value": 10, "color": "#E8A33D"},
    {"value": 20, "color": "#E8613D"},
]

# Indoor climate. INDOOR_TEMP is the Min/Max helper "Innetemperatur": the mean of the living
# rooms below (not Tvättstugan or Fermenteringsrummet, which run warm/cold on purpose).
INDOOR_TEMP = "sensor.innetemperatur"
# (room, temperature, humidity or None) for the Inomhus pop-up
INDOOR = [
    ("Sovrummet", "sensor.sovrummet_luftrenare_sovrummet_temperatur",
     "sensor.wellbeing_sovrummet_luftrenare_humidity"),
    ("Hallen nere", "sensor.hallen_nere_temperatur", "sensor.hallen_nere_luftfuktighet"),
    ("Badrummet", "sensor.badrummet_temperatur", "sensor.badrummet_luftfuktighet"),
    ("Datarummet", "sensor.datarummet_bluetooth_living_room_temperature", None),
    ("Tvättstugan", "sensor.sensor_tvattstugan_temp_fukt_temperature",
     "sensor.sensor_tvattstugan_temp_fukt_humidity"),
    ("Fermenteringsrummet", "sensor.sensor_fermenteringsrummet_temp_fukt_temperature",
     "sensor.sensor_fermenteringsrummet_temp_fukt_humidity"),
]
CLIMATE = {name: (t, h) for name, t, h in INDOOR}
INDOOR_COLORS = ["#E8A33D", "#4FA3F7", "#7BC67B", "#C792EA", "#E8613D", "#8CC8F5"]


def fmt_temp(entity):
    """Jinja: '20,4°' or '–'."""
    return (f"{{% set t = states('{entity}') %}}"
            "{{ (t | float | round(1) | string | replace('.', ',')) ~ '°' if is_number(t) else '–' }}")


def temp_color(entity):
    """Mushroom colour by indoor temperature: cold blue, comfortable green, warm orange/red."""
    return (f"{{% set t = states('{entity}') | float(none) %}}"
            "{{ 'disabled' if t is none else 'blue' if t < 18 else 'green' if t < 23 "
            "else 'orange' if t < 26 else 'red' }}")


# Front door: lock (no "open" feature), door contact, lock battery
LOCK = "lock.huvudentre"
DOOR = "binary_sensor.huvudentre_dorr"          # on = open
LOCK_BATTERY = "sensor.huvudentre_batteri"      # %
LOCK_BATTERY_LOW = 15

# Appliances
POWER = "sensor.tibber_pulse_sjugardsvagen_10_effekt"            # whole house, W
# Tibber Pulse, whole house. Day values restart at midnight, hour values every hour.
TIBBER = "sensor.tibber_pulse_sjugardsvagen_10_"
ENERGY_TODAY = TIBBER + "ackumulerad_forbrukning"                       # kWh today
ENERGY_HOUR = TIBBER + "ackumulerad_forbrukning_under_aktuell_timme"    # kWh this hour
ENERGY_HOUR_EST = TIBBER + "beraknad_forbrukning_aktuell_timme"         # kWh, estimate for the hour
POWER_MAX = TIBBER + "max_effekt"                                       # W, highest today
# House power graph colours (W): green, amber from 2 kW, red from 5 kW
POWER_COLORS = [
    {"value": 0, "color": "#7BC67B"},
    {"value": 2000, "color": "#E8A33D"},
    {"value": 5000, "color": "#E8613D"},
]
# Threshold helpers (Settings > Helpers > Threshold) on each plug's power, see docs/dashboards.md
WASHER = dict(name="Tvättmaskinen", icon="mdi:washing-machine", hash="tvattstugan",
              running="binary_sensor.tvattstugan_uttag_tvattstugan_tvattmaskinen_tvattmaskinen_kor",
              power="sensor.uttag_tvattstugan_tvattmaskinen_power")
DISHWASHER = dict(name="Diskmaskinen", icon="mdi:dishwasher", hash="koket",
                  running="binary_sensor.koket_diskmaskinen_kor",
                  power="sensor.koket_diskmaskinen_effekt")
PURIFIER = "fan.wellbeing_sovrummet_luftrenare_fanspeed"
PURIFIER_FILTER = "sensor.wellbeing_sovrummet_luftrenare_filterlife"   # %
ECO2 = "sensor.wellbeing_sovrummet_luftrenare_eco2"                    # ppm
PM25 = "sensor.wellbeing_sovrummet_luftrenare_pm2_5"                   # µg/m³
PURIFIER_MODE = "sensor.wellbeing_sovrummet_luftrenare_workmode"       # Auto / Manual
PURIFIER_STEPS = 9   # the unit's fixed fan steps (percentage_step 11.1)
FILTER_LOW = 10      # % left: "Byt filter"
# Trigger-based template sensor in configuration.yaml (docs/presence-and-modes.md#device-health):
# state = number of problems; attributes offline, low, stale, batteries, motion, report.
# Refreshed every 15 min; the daily check automation sends its `report`.
HEALTH = "sensor.enhetshalsa"
HEALTH_VIEW = "/dashboard-hem/enheter"
# Battery colours in the Enheter tab: red below BATTERY_LOW (and offline), amber below
# BATTERY_WARN, green above; grey when the device reports no level.
BATTERY_LOW = 20        # same limit as the daily check
BATTERY_WARN = 40
BATTERY_COLORS = {"low": "#E8613D", "warn": "#E8A33D", "ok": "#7BC67B", "none": "#8A8A8A"}
ECO2_BAD = 1000      # ppm: "Dålig luft"
PM25_BAD = 25        # µg/m³
APPLE_TV = ("media_player.vardagsrummet_2", "remote.vardagsrummet")


# One look for every chart (mini-graph-card): line, fill, points, labels, height, animation
GRAPH_SHOW = {"fill": "fade", "points": "hover", "labels": "hover", "extrema": True,
              "average": True, "legend": True}


def graph(name, icon, entities, hours, decimals, show=None, **extra):
    """A mini-graph-card in the shared style; `show` overrides parts of GRAPH_SHOW."""
    return {
        "type": "custom:mini-graph-card",
        "name": name,
        "icon": icon,
        "entities": entities,
        "hours_to_show": hours,
        "decimals": decimals,
        "line_width": 3,
        "height": 120,
        "hour24": True,
        "animate": True,
        "show": {**GRAPH_SHOW, **(show or {})},
        **extra,
        "grid_options": {"columns": 12},
    }


def L(entity, name, icon):
    """A lamp: outermost light only (a group, not its members)."""
    return {"entity": entity, "name": name, "icon": icon}


def S(entity, name, icon):
    """A scene button."""
    return {"entity": entity, "name": name, "icon": icon}

# Rooms: hash, name, icon, lights (outermost lamps only), scenes
FLOORS = [
    ("Markplan", "mdi:home-floor-1", [
        dict(hash="koket", name="Köket", icon="mdi:countertop", lights=[
            L("light.koket_fonsterlampor", "Fönsterlampor", "mdi:lamp"),
            L("light.lampa_koket_koks_bordet", "Köksbordet", "mdi:ceiling-light"),
        ], scenes=[], extras=lambda: [*machine_cards(DISHWASHER),
                                      *media_cards("media_player.unnamed_room_2")]),
        dict(hash="vardagsrummet", name="Vardagsrummet", icon="mdi:sofa", lights=[
            L("light.lampa_vardagsrummet_taket", "Taklampa", "mdi:ceiling-light"),
        ], scenes=[
            S("scene.tv_lage", "TV", "mdi:television"),
        ], extras=lambda: apple_tv_cards()),
        dict(hash="sovrummet", name="Sovrummet", icon="mdi:bed", temp=CLIMATE["Sovrummet"][0], lights=[
            L("light.lampor_sovrummet_tak", "Taklampa", "mdi:ceiling-light"),
            L("light.sovrummet_sanglampa", "Sänglampa", "mdi:lamp"),
            L("light.sovrummet_fonsterlampa", "Fönsterlampa", "mdi:lamp"),
        ], scenes=[
            S("scene.sovrummet_godmorgon_2", "Godmorgon", "mdi:weather-sunset-up"),
            S("scene.sovrummet_daglage", "Dag", "mdi:white-balance-sunny"),
            S("scene.kvallsmys", "Kvällsmys", "mdi:candle"),
            S("scene.sovrummet_kvallsmys", "Säxxy tajm", "mdi:heart"),
            S("scene.sovrummet_kvallslage_tomt", "Kväll (tomt)", "mdi:bed-empty"),
            S("scene.sovrummet_godnatt", "Godnatt", "mdi:weather-night"),
            S("scene.sovrummet_taklampa", "Tak", "mdi:ceiling-light"),
            S("scene.sovrummet_taklampa_natt", "Tak natt", "mdi:ceiling-light-outline"),
        ], extras=lambda: [*curtain_cards("cover.gardin_sovrummet_fonstret"), *purifier_cards(),
                           *media_cards("media_player.sovrummet")]),
        dict(hash="hallen-uppe", name="Hallen uppe", icon="mdi:door", lights=[
            L("light.hallen_uppe_taklampor", "Taklampor", "mdi:ceiling-light-multiple"),
        ], scenes=[
            S("scene.01_hallen_uppe_morgon", "Morgon", "mdi:weather-sunset-up"),
            S("scene.01_hallen_uppe_daglage", "Dag", "mdi:white-balance-sunny"),
            S("scene.01_hallen_uppe_kvallslage_default", "Kväll", "mdi:weather-sunset-down"),
            S("scene.02_hallen_uppe_mysigare_ljus", "Kväll mys", "mdi:candle"),
            S("scene.01_hallen_uppe_nattlage_default", "Natt", "mdi:weather-night"),
        ]),
        dict(hash="trappen", name="Trappen", icon="mdi:stairs", lights=[
            L("light.lampor_trappen_vaggbelysning", "Vägglampor", "mdi:wall-sconce"),
        ], scenes=[]),
    ]),
    ("Suteräng", "mdi:home-floor-negative-1", [
        dict(hash="datarummet", name="Datarummet", icon="mdi:desktop-classic",
             temp=CLIMATE["Datarummet"][0], climate=["Datarummet"], lights=[
            L("light.lampa_datarummet_taklampa", "Taklampa", "mdi:ceiling-light"),
            L("light.lampa_datarummet_formak", "Förmak", "mdi:ceiling-light"),
            L("light.lampa_datarummet_bakom_skarmarna", "Bakom skärmarna", "mdi:led-strip-variant"),
        ], scenes=[
            S("scene.full_arbete", "Fullt arbete", "mdi:desk-lamp-on"),
            S("scene.lugn_kvall", "Lugn kväll", "mdi:weather-sunset-down"),
            S("scene.off", "Släckt", "mdi:lightbulb-off-outline"),
        ]),
        dict(hash="gillestugan", name="Gillestugan", icon="mdi:gamepad-square", lights=[
            L("light.lampor_gillestuga_tak", "Taklampor", "mdi:ceiling-light-multiple"),
            L("light.lampor_gillestuga_tak_farg", "Färglampor", "mdi:palette"),
        ], scenes=[]),
        dict(hash="hallen-nere", name="Hallen nere", icon="mdi:coat-rack",
             temp=CLIMATE["Hallen nere"][0], climate=["Hallen nere"], lights=[
            L("light.lampor_hallen_nere_tak", "Taklampor", "mdi:ceiling-light-multiple"),
        ], scenes=[
            S("scene.hallen_nere_daglage", "Dag", "mdi:white-balance-sunny"),
            S("scene.hallen_nere_kvallslage", "Kväll", "mdi:weather-sunset-down"),
            S("scene.hallen_nere_nattlage", "Natt", "mdi:weather-night"),
        ]),
        dict(hash="relax", name="Relax", icon="mdi:spa", lights=[
            L("light.lampa_relaxen_taklampa", "Taklampa", "mdi:ceiling-light"),
        ], scenes=[]),
        dict(hash="tvattstugan", name="Tvättstugan", icon="mdi:washing-machine",
             temp=CLIMATE["Tvättstugan"][0], climate=["Tvättstugan"], lights=[
            L("light.lampa_tvattstugan_taklampa", "Taklampa", "mdi:ceiling-light"),
        ], scenes=[], extras=lambda: [*machine_cards(WASHER),
                                      *media_cards("media_player.tvattstugan")]),
        dict(hash="ovriga-rum", name="Övriga rum", icon="mdi:door-closed",
             climate=["Fermenteringsrummet"], lights=[
            L("light.lampa_garderoben_taklampa", "Garderoben", "mdi:hanger"),
            L("light.lampa_toeletten_nere_taklampa", "Toaletten nere", "mdi:toilet"),
            L("light.lampa_pannrummet_taket", "Pannrummet", "mdi:fire"),
            L("light.lampa_fermenteringsrummet_taklampa", "Fermenteringsrummet", "mdi:glass-mug-variant"),
            L("light.lampa_serverrummet_taklampa_rack", "Serverrummet", "mdi:server"),
        ], scenes=[]),
    ]),
    ("Ute", "mdi:pine-tree", [
        dict(hash="ute", name="Ute", icon="mdi:outdoor-lamp", lights=[
            L("light.lampor_utomhus_fasadbelysning", "Fasaden", "mdi:outdoor-lamp"),
            L("light.lampor_balkongen_overhang", "Balkongen", "mdi:balcony"),
            L("light.lampor_altanen_overhang", "Altanen", "mdi:door-sliding-open"),
        ], scenes=[
            S("scene.kvallsbelysning_ute", "Kvällsbelysning ute", "mdi:weather-sunset-down"),
        ]),
    ]),
]

HOUSE_ACTIONS = [
    dict(name="Kvällsbelysning", icon="mdi:weather-sunset-down",
         action={"action": "perform-action", "perform_action": "scene.turn_on",
                 "target": {"label_id": "kvallsbelysning"}, "data": {"transition": 2}}),
    dict(name="Nattbelysning", icon="mdi:weather-night",
         action={"action": "perform-action", "perform_action": "scene.turn_on",
                 "target": {"entity_id": "scene.nattbelysning"}, "data": {"transition": 2}}),
    dict(name="Släck allt", icon="mdi:lightbulb-group-off-outline",
         action={"action": "perform-action", "perform_action": "script.turn_on",
                 "target": {"entity_id": "script.lampor"},
                 "confirmation": {"text": "Släcka alla lampor utom nattbelysning, Auto-lampor och gästrum?"}}),
]

ALL_LAMPS = [l["entity"] for _, _, rooms in FLOORS for r in rooms for l in r["lights"]]


def jinja_list(ents):
    return "[" + ", ".join(f"'{e}'" for e in ents) + "]"


def js_list(ents):
    return "[" + ", ".join(f"'{e}'" for e in ents) + "]"


def name_button(name, icon, action, columns=6, extra=None):
    """A Bubble 'name' button where both icon and body run the same action."""
    card = {
        "type": "custom:bubble-card",
        "card_type": "button",
        "button_type": "name",
        "name": name,
        "icon": icon,
        "tap_action": action,
        "button_action": {"tap_action": action},
        "grid_options": {"columns": columns},
    }
    if extra:
        card.update(extra)
    return card


def nav(hash_):
    return {"action": "navigate", "navigation_path": f"#{hash_}"}


def scene_action(entity):
    return {"action": "perform-action", "perform_action": "scene.turn_on",
            "target": {"entity_id": entity}}


def scene_button(room, scene):
    """Scene button; highlighted like a lit room while ACTIVE_SCENES says it's the room's scene."""
    active = (f"hass.states['{ACTIVE_SCENES}']?.attributes?.rooms?.['{room_key(room)}']?.scene "
              f"=== '{scene['entity']}'")
    styles = (
        f".bubble-container {{ background: ${{{active} ? '{ACCENT_TILE}' : ''}} !important; }}\n"
        f".bubble-icon-container {{ background-color: ${{{active} ? '{ACCENT_BG}' : ''}} !important; }}\n"
        f".bubble-icon {{ color: ${{{active} ? '{ACCENT}' : ''}} !important; }}\n"
    )
    return name_button(scene["name"], scene["icon"], scene_action(scene["entity"]), columns=6,
                       extra={"styles": styles})


def room_button(room):
    ents = [l["entity"] for l in room["lights"]]
    count = (f"{{% set n = {jinja_list(ents)} | select('is_state', 'on') | list | count %}}"
             "{{ (n ~ ' tänd' ~ ('a' if n > 1 else '')) if n > 0 else 'Släckt' }}")
    if room["scenes"]:
        # The active scene's name replaces the lamp count
        names = "{" + ", ".join(f"'{x['entity']}': '{x['name']}'" for x in room["scenes"]) + "}"
        count = (f"{{% set a = ((state_attr('{ACTIVE_SCENES}', 'rooms') or {{}})"
                 f".get('{room_key(room)}') or {{}}).get('scene') %}}"
                 f"{{% set names = {names} %}}"
                 f"{{% if a in names %}}{{{{ names[a] }}}}{{% else %}}{count}{{% endif %}}")
    if room.get("temp"):
        # ' · 20,4°' only while the sensor has a value
        count += (f"{{% set t = states('{room['temp']}') %}}"
                  "{{ (' · ' ~ (t | float | round(1) | string | replace('.', ',')) ~ '°') "
                  "if is_number(t) else '' }}")
    on_expr = f"{js_list(ents)}.some(e => hass.states[e]?.state === 'on')"
    styles = (
        f".bubble-container {{ background: ${{{on_expr} ? '{ACCENT_TILE}' : ''}} !important; }}\n"
        f".bubble-icon-container {{ background-color: ${{{on_expr} ? '{ACCENT_BG}' : ''}} !important; }}\n"
        f".bubble-icon {{ color: ${{{on_expr} ? '{ACCENT}' : ''}} !important; }}\n"
    )
    return name_button(room["name"], room["icon"], nav(room["hash"]), columns=6,
                       extra={"state_content": count, "styles": styles})


def separator(name, icon):
    return {"type": "custom:bubble-card", "card_type": "separator", "name": name, "icon": icon}


def slider(light, columns=12, visibility=None):
    card = {
        "type": "custom:bubble-card",
        "card_type": "button",
        "button_type": "slider",
        "entity": light["entity"],
        "name": light["name"],
        "icon": light["icon"],
        "light_transition": True,
        "light_transition_time": 400,
        "grid_options": {"columns": columns},
    }
    if visibility:
        card["visibility"] = visibility
    return card


def room_off_action(ents):
    return {"action": "perform-action", "perform_action": "light.turn_off",
            "target": {"entity_id": ents}}


def popup(hash_, name, icon, cards, sub_buttons=None):
    p = {
        "type": "custom:bubble-card",
        "card_type": "pop-up",
        "hash": f"#{hash_}",
        "name": name,
        "icon": icon,
        "button_type": "name",
        "slide_to_close": "header",
        "cards": cards,
    }
    if sub_buttons:
        p["sub_button"] = {"main": sub_buttons}
    return p


# Indoor temperature colours for graphs, same scale as temp_color(): blue, green, orange, red
INDOOR_TEMP_COLORS = [
    {"value": -50, "color": "#4FA3F7"},
    {"value": 18, "color": "#7BC67B"},
    {"value": 23, "color": "#E8A33D"},
    {"value": 26, "color": "#E8613D"},
]


def climate_graph(name):
    """24 h temperature (coloured by INDOOR_TEMP_COLORS) and humidity on a second axis."""
    t, h = CLIMATE[name]
    lines = [{"entity": t, "name": "Temperatur"}]
    if h:
        lines.append({"entity": h, "name": "Luftfuktighet", "color": "#4FA3F7",
                      "y_axis": "secondary", "show_fill": False})
    return graph("Senaste dygnet", "mdi:home-thermometer", lines, 24, 1,
                 show={"labels_secondary": "hover"}, points_per_hour=2,
                 color_thresholds=INDOOR_TEMP_COLORS)


def climate_chips(names):
    """Temperature and humidity chips; the room name is added when the pop-up isn't that room."""
    chips = []
    for name in names:
        t, h = CLIMATE[name]
        chips.append({"type": "template", "entity": t, "icon": "mdi:thermometer",
                      "icon_color": temp_color(t), "content": fmt_temp(t),
                      "tap_action": {"action": "more-info"}})
        if h:
            chips.append({"type": "template", "entity": h, "icon": "mdi:water-percent",
                          "icon_color": "blue",
                          "content": f"{{{{ states('{h}') | float(0) | round(0) | int }}}} %",
                          "tap_action": {"action": "more-info"}})
    return {"type": "custom:mushroom-chips-card", "alignment": "center", "chips": chips,
            "grid_options": {"columns": 12}}


def room_popup(room):
    ents = [l["entity"] for l in room["lights"]]
    cards = []
    if room["scenes"]:
        cards.append(separator("Scener", "mdi:palette-outline"))
        cards += [scene_button(room, s) for s in room["scenes"]]
    cards.append(separator("Lampor", "mdi:lightbulb-group-outline"))
    cards += [slider(l) for l in room["lights"]]
    if room.get("extras"):
        cards += room["extras"]()
    # Climate last: good to know, but lamps come first
    for name in room.get("climate", []):
        cards.append(separator("Klimat" if name == room["name"] else name, "mdi:thermometer"))
        cards.append(climate_chips([name]))
        cards.append(climate_graph(name))
    off = {"name": "Släck", "show_name": True, "icon": "mdi:lightbulb-off-outline",
           "tap_action": room_off_action(ents)}
    return popup(room["hash"], room["name"], room["icon"], cards, sub_buttons=[off])


# Shown on buttons that only carry an icon: show_name hides the text but the empty name box
# still takes the width, so hide it too
ICON_ONLY = {"show_name": False,
             "styles": (".bubble-name-container { display: none !important; }\n"
                        ".bubble-wrapper { justify-content: center !important; }\n")}


def action(service, target, **data):
    a = {"action": "perform-action", "perform_action": service, "target": target}
    if data:
        a["data"] = data
    return a


def template_tile(primary, secondary, icon, color, tap, columns=12, visibility=None):
    """A Mushroom template card (Jinja text and colour)."""
    card = {
        "type": "custom:mushroom-template-card",
        "primary": primary,
        "secondary": secondary,
        "icon": icon,
        "icon_color": color,
        "tap_action": tap,
        "hold_action": {"action": "more-info"},
        "grid_options": {"columns": columns},
    }
    if visibility:
        card["visibility"] = visibility
    return card


def running_text(m):
    """'Kör · 42 min · 1 950 W' while the machine runs, otherwise 'Av'."""
    return (f"{{% set r = states.{m['running']} %}}"
            "{% if r and r.state == 'on' %}"
            "Kör · {{ ((now() - r.last_changed).total_seconds() // 60) | int }} min · "
            f"{{{{ states('{m['power']}') | float(0) | round(0) | int }}}} W"
            "{% else %}Av{% endif %}")


def machine_cards(m):
    """A washing machine/dishwasher: status only. No on/off: the plug would cut a running program."""
    color = f"{{{{ 'amber' if is_state('{m['running']}', 'on') else 'disabled' }}}}"
    tile = template_tile(m["name"], running_text(m), m["icon"], color,
                         {"action": "more-info", "entity": m["power"]})
    chart = graph("Effekt, senaste dygnet", "mdi:flash",
                  [{"entity": m["power"], "name": m["name"], "color": "#E8A33D"}], 24, 0,
                  points_per_hour=4)
    return [separator(m["name"], m["icon"]), tile, chart]


def media_cards(entity, name="Högtalare"):
    return [
        separator("Media", "mdi:speaker"),
        {"type": "custom:bubble-card", "card_type": "media-player", "entity": entity,
         "name": name, "icon": "mdi:speaker", "cover_background": True,
         "hide": {"power_button": True}, "grid_options": {"columns": 12}},
    ]


def apple_tv_cards():
    player, remote = APPLE_TV
    pad = [("menu", "mdi:arrow-left"), ("up", "mdi:chevron-up"), ("home", "mdi:home-outline"),
           ("left", "mdi:chevron-left"), ("select", "mdi:circle-outline"), ("right", "mdi:chevron-right"),
           ("volume_down", "mdi:volume-minus"), ("down", "mdi:chevron-down"), ("volume_up", "mdi:volume-plus")]
    return [
        separator("TV", "mdi:television"),
        {"type": "custom:bubble-card", "card_type": "media-player", "entity": player,
         "name": "Apple TV", "icon": "mdi:apple", "cover_background": True,
         "grid_options": {"columns": 12}},
        *[name_button(cmd, icon, action("remote.send_command", {"entity_id": remote}, command=cmd),
                      columns=4, extra=ICON_ONLY) for cmd, icon in pad],
    ]


def purifier_controls():
    """Mode tile (shows Auto/Manuell/Av, tap toggles Auto <-> Manuell), power button, and
    - / + steps only in Manuell. A card's action can't depend on state, so each state gets its
    own card and visibility shows the one that matches."""
    preset = lambda p: action("fan.set_preset_mode", {"entity_id": PURIFIER}, preset_mode=p)
    on = {"condition": "state", "entity": PURIFIER, "state": "on"}
    not_on = {"condition": "state", "entity": PURIFIER, "state_not": "on"}
    mode = lambda m: {"condition": "state", "entity": PURIFIER_MODE, "state": m}
    step = (f"{{% set s = (state_attr('{PURIFIER}', 'percentage') | float(0) * {PURIFIER_STEPS} / 100)"
            " | round(0) | int %}")
    hold = {"action": "more-info", "entity": PURIFIER}

    def tile(text, icon, color, tap, vis):
        card = template_tile("Luftrenare", text, icon, color, tap, columns=9, visibility=vis)
        card["hold_action"] = hold
        return card

    def icon_button(icon, act, columns, vis):
        card = name_button("", icon, act, columns=columns, extra=ICON_ONLY)
        card["visibility"] = vis
        return card

    return [
        tile(step + f"Auto · steg {{{{ s }}}} av {PURIFIER_STEPS}", "mdi:fan-auto", "green",
             preset("Manual"), [on, mode("Auto")]),
        tile(step + f"Manuell · steg {{{{ s }}}} av {PURIFIER_STEPS}", "mdi:fan", "amber",
             preset("Auto"), [on, mode("Manual")]),
        tile(f"{{{{ 'Av' if is_state('{PURIFIER}', 'off') else 'Ej tillgänglig' }}}}",
             "mdi:fan-off", "disabled", preset("Auto"), [not_on]),
        icon_button("mdi:power", preset("PowerOff"), 3, [on]),
        icon_button("mdi:power", preset("Auto"), 3, [not_on]),
        icon_button("mdi:minus", action("fan.decrease_speed", {"entity_id": PURIFIER}), 3,
                    [on, mode("Manual")]),
        {**template_tile(step + f"{{{{ '▮' * s }}}}{{{{ '▯' * ({PURIFIER_STEPS} - s) }}}}",
                         step + f"Steg {{{{ s }}}} av {PURIFIER_STEPS}", "mdi:speedometer",
                         "amber", {"action": "none"}, columns=6, visibility=[on, mode("Manual")]),
         "hold_action": hold},
        icon_button("mdi:plus", action("fan.increase_speed", {"entity_id": PURIFIER}), 3,
                    [on, mode("Manual")]),
    ]


def purifier_cards():
    chip = lambda e, icon: {"type": "entity", "entity": e, "icon": icon, "content_info": "state",
                            "tap_action": {"action": "more-info"}}
    return [
        separator("Luft", "mdi:air-purifier"),
        *purifier_controls(),
        template_tile("Byt filter",
                      f"Filtret har {{{{ states('{PURIFIER_FILTER}') }}}} % kvar",
                      "mdi:air-filter", "red", {"action": "more-info", "entity": PURIFIER_FILTER},
                      visibility=[{"condition": "numeric_state", "entity": PURIFIER_FILTER,
                                   "below": FILTER_LOW}]),
        {"type": "custom:mushroom-chips-card", "alignment": "center", "chips": [
            chip(PM25, "mdi:blur"),
            chip(ECO2, "mdi:molecule-co2"),
            chip("sensor.wellbeing_sovrummet_luftrenare_humidity", "mdi:water-percent"),
            chip("sensor.sovrummet_luftrenare_sovrummet_temperatur", "mdi:thermometer"),
        ], "grid_options": {"columns": 12}},
        graph("Koldioxid (eCO2)", "mdi:molecule-co2", [{"entity": ECO2, "name": "eCO2"}], 24, 0,
              points_per_hour=4,
              color_thresholds=[{"value": 600, "color": "#7BC67B"}, {"value": 900, "color": "#E8A33D"},
                                {"value": 1200, "color": "#E8613D"}]),
        climate_graph("Sovrummet"),
    ]


def curtain_cards(entity):
    return [
        separator("Gardin", "mdi:curtains"),
        {"type": "custom:bubble-card", "card_type": "cover", "entity": entity, "name": "Gardin",
         "icon_open": "mdi:curtains", "icon_close": "mdi:curtains-closed",
         "grid_options": {"columns": 12}},
    ]


def lamp_tile():
    """Full-width 'N lampor tända' tile under the chips; glows like a lit room."""
    text = ("{% set n = states('" + LIT_SENSOR + "') | int(0) %}"
            "{{ 'Inga tända' if n == 0 else n ~ (' tänd' if n == 1 else ' tända') }}")
    lit = f"(parseInt(hass.states['{LIT_SENSOR}']?.state) > 0)"
    styles = (
        f".bubble-container {{ background: ${{{lit} ? '{ACCENT_TILE}' : ''}} !important; }}\n"
        f".bubble-icon-container {{ background-color: ${{{lit} ? '{ACCENT_BG}' : ''}} !important; }}\n"
        f".bubble-icon {{ color: ${{{lit} ? '{ACCENT}' : ''}} !important; }}\n"
    )
    off = {"name": "Släck allt", "icon": "mdi:lightbulb-group-off-outline",
           "tap_action": HOUSE_ACTIONS[2]["action"],
           "visibility": [{"condition": "numeric_state", "entity": LIT_SENSOR, "above": 0}]}
    card = name_button("Lampor", "mdi:lightbulb-group", nav("tanda"), columns=12,
                       extra={"state_content": text, "styles": styles})
    card["sub_button"] = {"main": [off]}
    return card


def lock_tiles():
    """Front door, half width. One card per lock state, so tap does the right thing:
    locked -> unlock (asks first), unlocked -> lock, anything else (jammed, locking...) -> dialog."""
    door = (f"{{{{ ' · öppen' if is_state('{DOOR}', 'on') else ' · stängd' "
            f"if is_state('{DOOR}', 'off') else '' }}}}")
    door_color = f"{{{{ 'red' if is_state('{DOOR}', 'on') else '%s' }}}}"
    lock_action = lambda svc: action(f"lock.{svc}", {"entity_id": LOCK})
    unlock = lock_action("unlock")
    unlock["confirmation"] = {"text": "Lås upp ytterdörren?"}
    states = [
        ("locked", "Låst" + door, "mdi:lock", door_color % "green", unlock),
        ("unlocked", "Olåst" + door, "mdi:lock-open-variant", door_color % "orange",
         lock_action("lock")),
    ]
    cards = []
    for state, text, icon, color, tap in states:
        card = template_tile("Ytterdörren", text, icon, color, tap, columns=6,
                             visibility=[{"condition": "state", "entity": LOCK, "state": state}])
        card["hold_action"] = {"action": "more-info", "entity": LOCK}
        cards.append(card)
    other = template_tile("Ytterdörren",
                          f"{{{{ {{'jammed': 'Fastnat', 'locking': 'Låser…', 'unlocking': 'Låser upp…', "
                          f"'open': 'Öppen', 'opening': 'Öppnar…'}}.get(states('{LOCK}'), 'Ej tillgänglig') }}}}",
                          "mdi:lock-alert", "red", {"action": "more-info", "entity": LOCK}, columns=6,
                          visibility=[{"condition": "state", "entity": LOCK,
                                       "state_not": ["locked", "unlocked"]}])
    other["hold_action"] = {"action": "more-info", "entity": LOCK}
    return cards + [other]


def status_tiles():
    """Start page 'Status': front door and house power, plus tiles that only show when they matter."""
    kw = f"{{{{ (states('{POWER}') | float(0) / 1000) | round(1) | string | replace('.', ',') }}}} kW"
    power = template_tile(kw, "Effekt just nu", "mdi:flash", "amber", nav("energi"), columns=6)
    power["hold_action"] = {"action": "more-info", "entity": POWER}
    tiles = [*lock_tiles(), power]
    for m in (WASHER, DISHWASHER):
        tiles.append(template_tile(f"{m['name']} kör", running_text(m), m["icon"], "amber",
                                   nav(m["hash"]), columns=6,
                                   visibility=[{"condition": "state", "entity": m["running"],
                                                "state": "on"}]))
    tiles.append(template_tile("Byt batteri",
                               f"Låset · {{{{ states('{LOCK_BATTERY}') }}}} %",
                               "mdi:battery-alert-variant-outline", "red",
                               {"action": "more-info", "entity": LOCK_BATTERY}, columns=6,
                               visibility=[{"condition": "numeric_state", "entity": LOCK_BATTERY,
                                            "below": LOCK_BATTERY_LOW}]))
    tiles.append(template_tile("Enheter", f"{{{{ states('{HEALTH}') }}}} att åtgärda",
                               "mdi:heart-pulse", "red",
                               {"action": "navigate", "navigation_path": HEALTH_VIEW}, columns=6,
                               visibility=[{"condition": "numeric_state", "entity": HEALTH,
                                            "above": 0}]))
    tiles.append(template_tile("Byt filter", "Luftrenaren i sovrummet", "mdi:air-filter", "red",
                               nav("sovrummet"), columns=6,
                               visibility=[{"condition": "numeric_state", "entity": PURIFIER_FILTER,
                                            "below": FILTER_LOW}]))
    tiles.append(template_tile("Dålig luft", "Sovrummet",
                               "mdi:weather-windy", "orange", nav("sovrummet"), columns=6,
                               visibility=[{"condition": "or", "conditions": [
                                   {"condition": "numeric_state", "entity": ECO2, "above": ECO2_BAD},
                                   {"condition": "numeric_state", "entity": PM25, "above": PM25_BAD},
                               ]}]))
    return tiles


def lit_popup():
    """'Tända lampor': every lamp, shown only while it is on."""
    cards = [slider(dict(entity=e, name=n, icon=i),
                    visibility=[{"condition": "state", "entity": e, "state": "on"}])
             for (e, n, i) in [(l["entity"], f"{r['name']} · {l['name']}" if r['name'] not in ('Övriga rum', 'Ute') else l['name'], l["icon"])
                               for _, _, rooms in FLOORS for r in rooms for l in r["lights"]]]
    cards.append({
        "type": "markdown",
        "content": "Inga lampor är tända.",
        "text_only": True,
        "visibility": [{"condition": "numeric_state", "entity": LIT_SENSOR, "below": 1}],
    })
    off = {"name": "Släck allt", "show_name": True, "icon": "mdi:lightbulb-group-off-outline",
           "tap_action": HOUSE_ACTIONS[2]["action"]}
    return popup("tanda", "Tända lampor", "mdi:lightbulb-on-outline", cards, sub_buttons=[off])


def lit_sensor_template():
    """State template of the 'Tända lampor' helper (LIT_SENSOR)."""
    return f"{{{{ {jinja_list(ALL_LAMPS)} | select('is_state', 'on') | list | count }}}}"


def room_key(room):
    return room["hash"].replace("-", "_")


def active_scene_template():
    """YAML for the trigger-based template sensor ACTIVE_SCENES (paste under `template:`).

    A room's scene becomes active when it is activated (dashboard, remote, automation: the scene
    entity's state is its last activation time). It is cleared when, more than SCENE_GRACE
    seconds later, a room lamp turns on/off, changes brightness (> 8/255), colour temperature
    (> 150 K) or colour (> 10° hue / 10 % saturation), or all room lamps are off. Tolerances
    ignore the small late reports Hue and Matter bulbs send after a fade.
    """
    rooms = {room_key(r): {"scenes": [x["entity"] for x in r["scenes"]],
                           "lights": [l["entity"] for l in r["lights"]]}
             for _, _, rs in FLOORS for r in rs if r["scenes"]}
    scenes = sorted({e for v in rooms.values() for e in v["scenes"]})
    lights = sorted({e for v in rooms.values() for e in v["lights"]})
    rooms_jinja = "{" + ", ".join(
        f"'{k}': {{'scenes': {v['scenes']}, 'lights': {v['lights']}}}" for k, v in rooms.items()) + "}"
    compute = (
        f"{{%- set R = {rooms_jinja} -%}}\n"
        # `this` isn't available in a trigger-based template's actions; the sensor's own state
        # still holds the previous value while they run
        f"{{%- set prev = state_attr('{ACTIVE_SCENES}', 'rooms') or {{}} -%}}\n"
        "{%- set t = trigger.entity_id -%}\n"
        "{%- set f = trigger.from_state -%}\n"
        "{%- set s = trigger.to_state -%}\n"
        "{%- set fs = f.state if f else 'unknown' -%}\n"
        "{%- set ts = s.state if s else 'unknown' -%}\n"
        "{%- set bad = ['unknown', 'unavailable'] -%}\n"
        "{%- set ns = namespace(out={}, changed=false) -%}\n"
        "{%- if trigger.id == 'light' and fs not in bad and ts not in bad -%}\n"
        "  {%- if fs != ts -%}\n"
        "    {%- set ns.changed = true -%}\n"
        "  {%- elif ts == 'on' -%}\n"
        "    {%- set fa = f.attributes -%}\n"
        "    {%- set ta = s.attributes -%}\n"
        "    {%- set fh = fa.get('hs_color') or [0, 0] -%}\n"
        "    {%- set th = ta.get('hs_color') or [0, 0] -%}\n"
        "    {%- set dh = ((th[0] - fh[0]) | abs) -%}\n"
        "    {%- set ns.changed = ((ta.get('brightness') or 0) - (fa.get('brightness') or 0)) | abs > 8\n"
        "         or ((ta.get('color_temp_kelvin') or 0) - (fa.get('color_temp_kelvin') or 0)) | abs > 150\n"
        "         or [dh, 360 - dh] | min > 10 or ((th[1] - fh[1]) | abs) > 10 -%}\n"
        "  {%- endif -%}\n"
        "{%- endif -%}\n"
        "{%- for room, cfg in R.items() -%}\n"
        "  {%- set cur = prev.get(room) -%}\n"
        "  {%- if trigger.id == 'scene' and t in cfg.scenes -%}\n"
        "    {%- set cur = {'scene': t, 'since': ts} -%}\n"
        "  {%- elif trigger.id == 'light' and t in cfg.lights and cur -%}\n"
        f"    {{%- set settled = (now() - as_datetime(cur.since)).total_seconds() > {SCENE_GRACE} -%}}\n"
        "    {%- set all_off = cfg.lights | select('is_state', 'on') | list | count == 0 -%}\n"
        "    {%- if settled and (ns.changed or all_off) -%}\n"
        "      {%- set cur = none -%}\n"
        "    {%- endif -%}\n"
        "  {%- endif -%}\n"
        "  {%- if cur -%}\n"
        "    {%- set ns.out = dict(ns.out, **{room: cur}) -%}\n"
        "  {%- endif -%}\n"
        "{%- endfor -%}\n"
        "{{ ns.out }}"
    )
    block = [{
        "triggers": [
            {"trigger": "state", "entity_id": scenes, "not_from": ["unknown", "unavailable"],
             "not_to": ["unknown", "unavailable"], "id": "scene"},
            {"trigger": "state", "entity_id": lights, "id": "light"},
        ],
        "actions": [{"variables": {"rooms": compute}}],
        "sensor": [{
            "name": "Aktiva scener",
            "unique_id": "aktiva_scener",
            "icon": "mdi:palette-outline",
            "state": "{{ rooms | count }}",
            "attributes": {"rooms": "{{ rooms }}"},
        }],
    }]
    return block


def header_cards():
    # Lamps first (most used), then the chips. No greeting: it only took space.
    return [
        lamp_tile(),
        {
            "type": "custom:mushroom-chips-card",
            "alignment": "center",
            "chips": [
                {
                    "type": "template",
                    "entity": OUTDOOR_TEMP,
                    "icon": "mdi:thermometer",
                    "icon_color": ("{% set t = states(entity) | float(none) %}"
                                   "{{ 'disabled' if t is none else 'blue' if t < 0 "
                                   "else 'amber' if t < 20 else 'red' }}"),
                    "content": ("{% set t = states(entity) %}"
                                "{{ (t | float | round(1) | string | replace('.', ',')) ~ ' °C' "
                                "if is_number(t) else '–' }}"),
                    "tap_action": nav("ute-temp"),
                    "hold_action": {"action": "more-info"},
                },
                {
                    "type": "template",
                    "entity": INDOOR_TEMP,
                    "icon": "mdi:home-thermometer",
                    "icon_color": temp_color(INDOOR_TEMP),
                    "content": fmt_temp(INDOOR_TEMP),
                    "tap_action": nav("inomhus"),
                    "hold_action": {"action": "more-info"},
                },
                {
                    "type": "template",
                    "entity": "input_select.hemmalage",
                    "icon": ("{{ {'Morgon': 'mdi:weather-sunset-up', 'Dag': 'mdi:white-balance-sunny', "
                             "'Kväll': 'mdi:weather-sunset-down', 'Natt': 'mdi:weather-night'}"
                             ".get(states(entity), 'mdi:home') }}"),
                    "icon_color": ("{{ {'Morgon': 'orange', 'Dag': 'yellow', 'Kväll': 'deep-orange', "
                                   "'Natt': 'indigo'}.get(states(entity), 'grey') }}"),
                    "content": "{{ states(entity) }}",
                    "tap_action": {"action": "more-info"},
                    "hold_action": {"action": "none"},
                },
                {
                    "type": "template",
                    "entity": "input_boolean.nattlage",
                    "icon": "mdi:sleep",
                    "icon_color": "{{ 'indigo' if is_state(entity, 'on') else 'disabled' }}",
                    # On/off is shown by the icon colour alone (indigo = on)
                    "content": "Nattläge",
                    "tap_action": {"action": "toggle"},
                    "hold_action": {"action": "more-info"},
                },
            ],
        },
        *status_tiles(),
        separator("Huset", "mdi:home-lightbulb-outline"),
        *[name_button(a["name"], a["icon"], a["action"], columns=4, extra=ICON_ONLY)
          for a in HOUSE_ACTIONS],
    ]


def temp_day_chip(key, label, icon, color):
    """A chip with today's value of `key` (max/min/mean) from TEMP_DAYS_SENSOR."""
    return {
        "type": "template",
        "entity": TEMP_DAYS_SENSOR,
        "icon": icon,
        "icon_color": color,
        # `last` fails on an empty list (right after a restart, before the sensor has data)
        "content": ("{% set days = state_attr(entity, 'days') or [] %}"
                    "{% set d = days[-1] if days else none %}"
                    f"{label} {{{{ (d.{key} | string | replace('.', ',')) ~ '°' if d else '–' }}}}"),
        "tap_action": {"action": "none"},
        "hold_action": {"action": "none"},
    }


def temp_table():
    """Table of the last 7 days from TEMP_DAYS_SENSOR, newest first. HTML rather than a
    Markdown table, which only takes the width of its text; `width` is an attribute HA's
    Markdown sanitizer keeps."""
    fmt = lambda k: f"<td align=\"right\">{{{{ d.{k} | string | replace('.', ',') }}}}°</td>"
    return (
        f"{{% set days = state_attr('{TEMP_DAYS_SENSOR}', 'days') or [] %}}"
        "{% set wd = ['mån', 'tis', 'ons', 'tor', 'fre', 'lör', 'sön'] %}"
        '<table width="100%"><tr><th align="left">Dag</th><th align="right">Högst</th>'
        '<th align="right">Lägst</th><th align="right">Snitt</th></tr>'
        "{% for d in days | reverse %}{% set t = as_datetime(d.date) %}"
        "<tr><td>{{ 'Idag' if d.date == now().date() | string "
        "else wd[t.weekday()] ~ ' ' ~ t.day ~ '/' ~ t.month }}</td>"
        f"{fmt('max')}{fmt('min')}{fmt('mean')}</tr>"
        "{% endfor %}</table>"
    )


def temp_popup():
    """'Utetemperatur': today's high/low/average, 24 h graph, week graph and a 7-day table."""
    cards = [
        {
            "type": "custom:mushroom-chips-card",
            "alignment": "center",
            "chips": [
                temp_day_chip("max", "Högst", "mdi:thermometer-chevron-up", "red"),
                temp_day_chip("min", "Lägst", "mdi:thermometer-chevron-down", "blue"),
                temp_day_chip("mean", "Snitt", "mdi:thermometer", "amber"),
            ],
            "grid_options": {"columns": 12},
        },
        graph("Senaste dygnet", "mdi:thermometer", [{"entity": OUTDOOR_TEMP, "name": "Ute"}], 24, 1,
              points_per_hour=4, color_thresholds=TEMP_COLORS),
        # Three series of daily values: no current state, high/low/average are the lines themselves
        graph("Senaste veckan", "mdi:calendar-week", [
                  {"entity": OUTDOOR_TEMP, "name": "Högst", "aggregate_func": "max", "color": "#E8613D"},
                  {"entity": OUTDOOR_TEMP, "name": "Snitt", "aggregate_func": "avg", "color": "#E8A33D"},
                  {"entity": OUTDOOR_TEMP, "name": "Lägst", "aggregate_func": "min", "color": "#4FA3F7"},
              ], 168, 1, show={"state": False, "extrema": False, "average": False},
              group_by="date"),
        {"type": "markdown", "content": temp_table(), "grid_options": {"columns": 12}},
    ]
    return popup("ute-temp", "Utetemperatur", "mdi:thermometer", cards)


def indoor_popup():
    """'Inomhus': one tile per room with a sensor, and a 24 h graph with a line per room."""
    tiles = []
    for name, t, h in INDOOR:
        text = fmt_temp(t)
        if h:
            text += f"{{{{ ' · ' ~ (states('{h}') | float(0) | round(0) | int) ~ ' %' if is_number(states('{h}')) else '' }}}}"
        tiles.append(template_tile(name, text, "mdi:thermometer", temp_color(t),
                                   {"action": "more-info", "entity": t}, columns=6))
    lines = [{"entity": t, "name": name, "color": c}
             for (name, t, _), c in zip(INDOOR, INDOOR_COLORS)]
    cards = tiles + [graph("Senaste dygnet", "mdi:home-thermometer", lines, 24, 1,
                           show={"state": False, "extrema": False, "average": False},
                           points_per_hour=2)]
    return popup("inomhus", "Inomhus", "mdi:home-thermometer", cards)


def kwh(entity):
    """Jinja: '30,8 kWh'."""
    return f"{{{{ states('{entity}') | float(0) | round(1) | string | replace('.', ',') }}}} kWh"


def kw(entity):
    """Jinja: W sensor as '1,5 kW'."""
    return (f"{{{{ (states('{entity}') | float(0) / 1000) | round(1) | string "
            "| replace('.', ',') }} kW")


def energy_popup():
    """'Energi' (from the Effekt tile): house power and consumption from the Tibber Pulse."""
    info = lambda e: {"action": "more-info", "entity": e}
    hour = (f"{{{{ states('{ENERGY_HOUR}') | float(0) | round(2) | string | replace('.', ',') }}}} kWh"
            f" · ca {{{{ states('{ENERGY_HOUR_EST}') | float(0) | round(1) | string "
            "| replace('.', ',') }} kWh")
    cards = [
        template_tile(kw(POWER), "Just nu", "mdi:flash", "amber", info(POWER), columns=6),
        template_tile(kwh(ENERGY_TODAY), "Idag", "mdi:lightning-bolt", "amber",
                      info(ENERGY_TODAY), columns=6),
        template_tile(hour, "Denna timme", "mdi:clock-outline", "amber", info(ENERGY_HOUR),
                      columns=6),
        template_tile(kw(POWER_MAX), "Högst idag", "mdi:arrow-up-bold", "orange",
                      info(POWER_MAX), columns=6),
        graph("Effekt, senaste dygnet", "mdi:flash", [{"entity": POWER, "name": "Effekt"}], 24, 0,
              points_per_hour=4, color_thresholds=POWER_COLORS),
        graph("Förbrukning per dag", "mdi:chart-bar",
              [{"entity": ENERGY_TODAY, "name": "kWh", "aggregate_func": "max",
                "color": "#E8A33D"}], 168, 1,
              show={"graph": "bar", "state": False, "extrema": False, "average": False},
              group_by="date", lower_bound=0),
    ]
    for c in cards[:4]:
        c["hold_action"] = c["tap_action"]
    return popup("energi", "Energi", "mdi:lightning-bolt", cards)


def home_view():
    sections = [{"type": "grid", "cards": header_cards() + [lit_popup(), temp_popup(),
                                                            indoor_popup(), energy_popup()]}]
    for floor, ficon, rooms in FLOORS:
        cards = [separator(floor, ficon)]
        cards += [room_button(r) for r in rooms]
        cards += [room_popup(r) for r in rooms]
        sections.append({"type": "grid", "cards": cards})
    return {"title": "Hem", "path": "hem", "icon": "mdi:home", "type": "sections",
            "max_columns": 3, "theme": THEME, "sections": sections}


def lights_view():
    sections = []
    for floor, ficon, rooms in FLOORS:
        cards = [{"type": "heading", "heading": floor, "icon": ficon}]
        for r in rooms:
            cards.append(separator(r["name"], r["icon"]))
            cards += [slider(l, columns=6) for l in r["lights"]]
        sections.append({"type": "grid", "cards": cards})
    return {"title": "Lampor", "path": "lampor", "icon": "mdi:lightbulb-group", "type": "sections",
            "max_columns": 3, "theme": THEME, "sections": sections}


def scenes_view():
    house = [{"type": "heading", "heading": "Huset", "icon": "mdi:home-lightbulb-outline"}]
    house += [name_button(a["name"], a["icon"], a["action"], columns=6) for a in HOUSE_ACTIONS]
    sections = [{"type": "grid", "cards": house}]
    for floor, ficon, rooms in FLOORS:
        rooms_with = [r for r in rooms if r["scenes"]]
        if not rooms_with:
            continue
        cards = [{"type": "heading", "heading": floor, "icon": ficon}]
        for r in rooms_with:
            cards.append(separator(r["name"], r["icon"]))
            cards += [scene_button(r, s) for s in r["scenes"]]
        sections.append({"type": "grid", "cards": cards})
    return {"title": "Scener", "path": "scener", "icon": "mdi:palette-outline", "type": "sections",
            "max_columns": 3, "theme": THEME, "sections": sections}


def health_todo():
    """Markdown: what needs fixing (offline, low battery, no motion), or 'Allt ser bra ut'."""
    return (
        f"{{% set h = states.{HEALTH} %}}"
        "{% if h is none or h.state in ['unknown', 'unavailable'] %}Väntar på första kontrollen."
        "{% else %}{% set a = h.attributes %}"
        "{% if a.offline %}**<ha-icon icon=\"mdi:lan-disconnect\"></ha-icon> Offline**\n"
        "{% for n in a.offline %}- {{ n }}\n{% endfor %}\n{% endif %}"
        "{% if a.low %}**<ha-icon icon=\"mdi:battery-alert-variant-outline\"></ha-icon> Lågt batteri**\n"
        "{% for n in a.low %}- {{ n }}\n{% endfor %}\n{% endif %}"
        "{% if a.stale %}**<ha-icon icon=\"mdi:motion-sensor-off\"></ha-icon> Ingen rörelse**\n"
        "{% for n in a.stale %}- {{ n }}\n{% endfor %}\n{% endif %}"
        "{% if not (a.offline or a.low or a.stale) %}"
        "<ha-icon icon=\"mdi:check-circle-outline\"></ha-icon> Allt ser bra ut.\n\n{% endif %}"
        "<small>Kontrollerad {{ as_local(h.last_reported).strftime('%H:%M') }} · "
        "avisering varje dag 18:00</small>{% endif %}"
    )


def battery_table():
    """Markdown table of every battery device, lowest first; icon and level coloured by level.
    Colour uses <font color>, which HA's Markdown sanitiser keeps (it strips style=)."""
    c = BATTERY_COLORS
    return (
        f"{{% set b = state_attr('{HEALTH}', 'batteries') or [] %}}"
        "| | Enhet | Rum | Batteri |\n|---|---|---|---:|\n"
        "{% for x in b %}"
        "{% if x.level < 0 and x.state == 'unavailable' %}"
        f"{{% set i, c, t = 'mdi:battery-off-outline', '{c['low']}', 'offline' %}}"
        f"{{% elif x.level < 0 %}}{{% set i, c, t = 'mdi:battery-unknown', '{c['none']}', 'okänt' %}}"
        f"{{% elif x.level < {BATTERY_LOW} %}}"
        f"{{% set i, c, t = 'mdi:battery-alert-variant-outline', '{c['low']}', x.level ~ ' %' %}}"
        f"{{% elif x.level < {BATTERY_WARN} %}}"
        f"{{% set i, c, t = 'mdi:battery-' ~ ((x.level // 10) * 10), '{c['warn']}', x.level ~ ' %' %}}"
        f"{{% elif x.level >= 95 %}}{{% set i, c, t = 'mdi:battery', '{c['ok']}', x.level ~ ' %' %}}"
        f"{{% else %}}{{% set i, c, t = 'mdi:battery-' ~ ((x.level // 10) * 10), '{c['ok']}', x.level ~ ' %' %}}"
        "{% endif %}"
        "| <font color=\"{{ c }}\"><ha-icon icon=\"{{ i }}\"></ha-icon></font> | {{ x.name }} | {{ x.area }} | "
        "<font color=\"{{ c }}\">{{ t }}</font> |\n"
        "{% endfor %}"
    )


def motion_table():
    """Markdown table: when each motion sensor last saw motion, and its limit."""
    return (
        f"{{% set m = state_attr('{HEALTH}', 'motion') or [] %}}"
        "| Sensor | Senaste rörelse | Gräns |\n|---|---|---:|\n"
        "{% for x in m %}"
        "| {{ '<ha-icon icon=\"mdi:alert\"></ha-icon> ' if x.stale else '' }}{{ x.name }} | "
        "{% if x.state == 'unavailable' %}offline"
        "{% elif x.last %}{% set h = ((now() - as_datetime(x.last)).total_seconds() / 3600) | int %}"
        "{{ 'senaste timmen' if h < 1 else ((h ~ ' h sedan') if h < 48 else ((h // 24) ~ ' dygn sedan')) }}"
        "{% else %}ingen än{% endif %} | "
        "{{ (x.limit ~ ' h') if x.limit < 72 else ((x.limit // 24) ~ ' dygn') }} |\n"
        "{% endfor %}"
    )


def health_view():
    def md(content):
        return {"type": "markdown", "content": content, "grid_options": {"columns": 12}}
    sections = [
        {"type": "grid", "cards": [{"type": "heading", "heading": "Att åtgärda",
                                    "icon": "mdi:heart-pulse"}, md(health_todo())]},
        {"type": "grid", "cards": [{"type": "heading", "heading": "Rörelsesensorer",
                                    "icon": "mdi:motion-sensor"}, md(motion_table())]},
        {"type": "grid", "cards": [{"type": "heading", "heading": "Batterier",
                                    "icon": "mdi:battery-heart-variant"}, md(battery_table())]},
    ]
    return {"title": "Enheter", "path": "enheter", "icon": "mdi:heart-pulse", "type": "sections",
            "max_columns": 3, "theme": THEME, "sections": sections}


config = {"views": [home_view(), lights_view(), scenes_view(), health_view()]}

if __name__ == "__main__":
    import sys

    if "--sensor-template" in sys.argv:
        print(lit_sensor_template())
        sys.exit()
    if "--active-scene-template" in sys.argv:
        class D(yaml.SafeDumper):
            pass
        D.add_representer(str, lambda d, v: d.represent_scalar(
            "tag:yaml.org,2002:str", v, style="|" if "\n" in v else None))
        print(yaml.dump(active_scene_template(), Dumper=D, allow_unicode=True, sort_keys=False,
                        width=1000))
        sys.exit()

    class Dumper(yaml.SafeDumper):
        pass

    Dumper.add_representer(
        str, lambda d, v: d.represent_scalar("tag:yaml.org,2002:str", v, style="|" if "\n" in v else None))
    out = pathlib.Path(__file__).with_name("hem.yaml")
    out.write_text("# Generated by dashboards/build_hem.py; edit that script, not this file.\n"
                   + yaml.dump(config, Dumper=Dumper, allow_unicode=True, sort_keys=False, width=110))
    print(f"{out}: {len(config['views'])} views, {len(ALL_LAMPS)} lamps, {len(json.dumps(config))} bytes")
