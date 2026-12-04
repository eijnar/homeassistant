# Room lights: door, night mode and optional occupancy

File: [`blueprints/automations/door_activated_lights.yaml`](../../blueprints/automations/door_activated_lights.yaml)

Turns a room's lights on when the door opens and off again when the room is left, for rooms
such as closets, storage rooms and bathrooms. Works with just a door sensor; occupancy sensors
(PIR/mmWave) can be added later to keep the lights on while someone is inside.

## Behaviour

| Event | Without occupancy sensors | With occupancy sensors |
|---|---|---|
| Door opens | Lights on at day/night brightness | Same |
| Door closes | Lights off immediately | Off as soon as all occupancy sensors are clear |
| Occupancy detected | n/a | Lights on (day/night brightness) |
| Occupancy clear for *delay* s, door closed | n/a | Lights off |
| Door left open past timeout | Notify (optional) + lights off | Waits until the room is empty, then notify + lights off, only if the door is still open |

Brightness is the *night* helper's value when the night-mode boolean is on, otherwise the *day*
helper's value. Fallbacks are 10 % (night) and 80 % (day) if a helper is unavailable.

The automation runs in `restart` mode, so a new door or occupancy event cancels a pending
door-left-open wait.

## Inputs

| Input | Type | Default | Notes |
|---|---|---|---|
| Door sensor | `binary_sensor` | — | `on` = open. |
| Lights to control | light target | — | |
| Occupancy sensors | `binary_sensor` (multiple) | none | Optional. |
| Occupancy off delay | seconds (0–600) | 30 | How long occupancy must be clear before lights off. |
| Night mode boolean | `input_boolean` | — | |
| Day brightness helper | `input_number` (%) | — | |
| Night brightness helper | `input_number` (%) | — | |
| Door open timeout | `input_number` (minutes) | — | Falls back to 5 if unavailable. |
| Light transition | seconds (0–10) | 1 | |
| Notify service | text | empty | e.g. `notify.mobile_app_phone` or a script. Empty disables. |
| Notification message | text | "Door is still open and the room is empty. Lights were turned off." | |
