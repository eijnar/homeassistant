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
        ], scenes=[]),
        dict(hash="vardagsrummet", name="Vardagsrummet", icon="mdi:sofa", lights=[
            L("light.lampa_vardagsrummet_taket", "Taklampa", "mdi:ceiling-light"),
        ], scenes=[
            S("scene.tv_lage", "TV", "mdi:television"),
        ]),
        dict(hash="sovrummet", name="Sovrummet", icon="mdi:bed", lights=[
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
        ]),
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
        dict(hash="datarummet", name="Datarummet", icon="mdi:desktop-classic", lights=[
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
        dict(hash="hallen-nere", name="Hallen nere", icon="mdi:coat-rack", lights=[
            L("light.lampor_hallen_nere_tak", "Taklampor", "mdi:ceiling-light-multiple"),
        ], scenes=[
            S("scene.hallen_nere_daglage", "Dag", "mdi:white-balance-sunny"),
            S("scene.hallen_nere_kvallslage", "Kväll", "mdi:weather-sunset-down"),
            S("scene.hallen_nere_nattlage", "Natt", "mdi:weather-night"),
        ]),
        dict(hash="relax", name="Relax", icon="mdi:spa", lights=[
            L("light.lampa_relaxen_taklampa", "Taklampa", "mdi:ceiling-light"),
        ], scenes=[]),
        dict(hash="ovriga-rum", name="Övriga rum", icon="mdi:door-closed", lights=[
            L("light.lampa_garderoben_taklampa", "Garderoben", "mdi:hanger"),
            L("light.lampa_tvattstugan_taklampa", "Tvättstugan", "mdi:washing-machine"),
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


def room_button(room):
    ents = [l["entity"] for l in room["lights"]]
    count = (f"{{% set n = {jinja_list(ents)} | select('is_state', 'on') | list | count %}}"
             "{{ (n ~ ' tänd' ~ ('a' if n > 1 else '')) if n > 0 else 'Släckt' }}")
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


def room_popup(room):
    ents = [l["entity"] for l in room["lights"]]
    cards = []
    if room["scenes"]:
        cards.append(separator("Scener", "mdi:palette-outline"))
        cards += [name_button(s["name"], s["icon"], scene_action(s["entity"]), columns=6)
                  for s in room["scenes"]]
    cards.append(separator("Lampor", "mdi:lightbulb-group-outline"))
    cards += [slider(l) for l in room["lights"]]
    off = {"name": "Släck", "show_name": True, "icon": "mdi:lightbulb-off-outline",
           "tap_action": room_off_action(ents)}
    return popup(room["hash"], room["name"], room["icon"], cards, sub_buttons=[off])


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


def header_cards():
    count = "{% set n = states(entity) | int(0) %}"
    # show_name only hides the text; the empty name box still takes the width, so hide it too
    icon_only = {"show_name": False,
                 "styles": (".bubble-name-container { display: none !important; }\n"
                            ".bubble-wrapper { justify-content: center !important; }\n")}
    return [
        {
            "type": "custom:mushroom-title-card",
            "title": ("{% set h = now().hour %}"
                      "{% if 5 <= h < 10 %}God morgon{% elif 10 <= h < 18 %}God dag"
                      "{% elif 18 <= h < 23 %}God kväll{% else %}God natt{% endif %}, {{ user }}"),
        },
        {
            "type": "custom:mushroom-chips-card",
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
                    "entity": LIT_SENSOR,
                    "icon": "mdi:lightbulb-group",
                    "icon_color": count + "{{ 'amber' if n > 0 else 'disabled' }}",
                    "content": count + "{{ n }} {{ 'lampa' if n == 1 else 'lampor' }} tända",
                    "tap_action": nav("tanda"),
                    "hold_action": {"action": "none"},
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
                    "content": "Nattläge {{ 'på' if is_state(entity, 'on') else 'av' }}",
                    "tap_action": {"action": "toggle"},
                    "hold_action": {"action": "more-info"},
                },
            ],
        },
        separator("Huset", "mdi:home-lightbulb-outline"),
        *[name_button(a["name"], a["icon"], a["action"], columns=4, extra=icon_only)
          for a in HOUSE_ACTIONS],
    ]


def temp_day_chip(key, label, icon, color):
    """A chip with today's value of `key` (max/min/mean) from TEMP_DAYS_SENSOR."""
    return {
        "type": "template",
        "entity": TEMP_DAYS_SENSOR,
        "icon": icon,
        "icon_color": color,
        "content": ("{% set d = (state_attr(entity, 'days') or []) | last %}"
                    f"{label} {{{{ (d.{key} | string | replace('.', ',')) ~ '°' if d else '–' }}}}"),
        "tap_action": {"action": "none"},
        "hold_action": {"action": "none"},
    }


def temp_table():
    """Markdown table of the last 7 days from TEMP_DAYS_SENSOR, newest first."""
    fmt = lambda k: f"{{{{ d.{k} | string | replace('.', ',') }}}}°"
    return (
        f"{{% set days = state_attr('{TEMP_DAYS_SENSOR}', 'days') or [] %}}"
        "{% set wd = ['mån', 'tis', 'ons', 'tor', 'fre', 'lör', 'sön'] %}"
        "| Dag | Högst | Lägst | Snitt |\n|:--|--:|--:|--:|\n"
        "{% for d in days | reverse %}{% set t = as_datetime(d.date) %}"
        "| {{ 'Idag' if d.date == now().date() | string "
        "else wd[t.weekday()] ~ ' ' ~ t.day ~ '/' ~ t.month }} "
        f"| {fmt('max')} | {fmt('min')} | {fmt('mean')} |\n"
        "{% endfor %}"
    )


def temp_popup():
    """'Utetemperatur': today's high/low/average, 24 h graph, week graph and a 7-day table."""
    graph = {
        "type": "custom:mini-graph-card",
        "decimals": 1,
        "hour24": True,
        "line_width": 3,
        "animate": True,
        "grid_options": {"columns": 12},
    }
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
        {
            **graph,
            "name": "Senaste dygnet",
            "icon": "mdi:thermometer",
            "entities": [{"entity": OUTDOOR_TEMP, "name": "Ute"}],
            "hours_to_show": 24,
            "points_per_hour": 4,
            "color_thresholds": TEMP_COLORS,
            "show": {"fill": "fade", "extrema": True, "average": True,
                     "labels": "hover", "points": "hover"},
        },
        {
            **graph,
            "name": "Senaste veckan",
            "icon": "mdi:calendar-week",
            "entities": [
                {"entity": OUTDOOR_TEMP, "name": "Högst", "aggregate_func": "max", "color": "#E8613D"},
                {"entity": OUTDOOR_TEMP, "name": "Snitt", "aggregate_func": "avg", "color": "#E8A33D"},
                {"entity": OUTDOOR_TEMP, "name": "Lägst", "aggregate_func": "min", "color": "#4FA3F7"},
            ],
            "hours_to_show": 168,
            "group_by": "date",
            "show": {"state": False, "fill": False, "legend": True,
                     "labels": "hover", "points": True},
        },
        {"type": "markdown", "content": temp_table(), "grid_options": {"columns": 12}},
    ]
    return popup("ute-temp", "Utetemperatur", "mdi:thermometer", cards)


def home_view():
    sections = [{"type": "grid", "cards": header_cards() + [lit_popup(), temp_popup()]}]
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
            cards += [name_button(s["name"], s["icon"], scene_action(s["entity"]), columns=6)
                      for s in r["scenes"]]
        sections.append({"type": "grid", "cards": cards})
    return {"title": "Scener", "path": "scener", "icon": "mdi:palette-outline", "type": "sections",
            "max_columns": 3, "theme": THEME, "sections": sections}


config = {"views": [home_view(), lights_view(), scenes_view()]}

if __name__ == "__main__":
    import sys

    if "--sensor-template" in sys.argv:
        print(lit_sensor_template())
        sys.exit()

    class Dumper(yaml.SafeDumper):
        pass

    Dumper.add_representer(
        str, lambda d, v: d.represent_scalar("tag:yaml.org,2002:str", v, style="|" if "\n" in v else None))
    out = pathlib.Path(__file__).with_name("hem.yaml")
    out.write_text("# Generated by dashboards/build_hem.py; edit that script, not this file.\n"
                   + yaml.dump(config, Dumper=Dumper, allow_unicode=True, sort_keys=False, width=110))
    print(f"{out}: {len(config['views'])} views, {len(ALL_LAMPS)} lamps, {len(json.dumps(config))} bytes")
