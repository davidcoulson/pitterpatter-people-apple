# PitterPatter: Apple Devices

Reads what Apple devices say of themselves over Bluetooth, for
[PitterPatter](https://github.com/davidcoulson/pitterpatter), which shows where people,
pets and things are, in Home Assistant.

- **Apple Watch:** whether it is worn and unlocked, or off the wrist. PitterPatter then
  knows which of a person's devices to follow.
- **iPhone, iPad and Mac:** whether it is in use.

Each device gets a binary sensor for it, and the person's PitterPatter location sensor
has it in its attributes. There are no settings. Without it the lock state of every watch is
unknown, and so is whether an iPhone is in use: movement and the charger sensors
decide which device speaks for a person ([People](https://github.com/davidcoulson/pitterpatter/blob/main/docs/things.md#people)).

## What it needs

- PitterPatter 2026.12.29.1 or later, installed and set up.
- [PitterPatter: People](https://github.com/davidcoulson/pitterpatter-people) 2026.12.29.1
  or later, installed and set up. If one of the two is missing or too old, this add-on waits and Repairs
  says what to do.
- Home Assistant 2026.10.0 or later.
- The devices set up in Home Assistant's Private BLE Device integration.

## Install

1. In the Home Assistant Marketplace, add
   `https://github.com/davidcoulson/pitterpatter-people-apple` as a custom repository of
   the type Integration, and download it.
2. Restart Home Assistant.
3. Under Settings > Devices & services, add **PitterPatter: Apple Devices**. There is
   nothing to fill in.

## What changes

**Apple Watch.** An Apple Watch says whether it is on a wrist and unlocked: a bit
in what it broadcasts, which clears when the watch locks, the moment it comes off
a wrist, and stays clear on a table or its charger. It is read for a watch added
through Private BLE Device (its tracker shows the address the watch uses now). A
watch put on but not yet unlocked counts as locked.

- A watch that says it is worn speaks for its owner, ahead of any phone, even one
  that just moved or is placed better.
- A watch that says it is locked does not place its owner, like one on its
  charger. If it is their only device, it can still keep them home: keep this in
  mind for departure automations.
- While your phone is within 5 m of the worn watch on the same floor
  (`together_m`), the phone places you: more proxies hear a phone, so its room
  holds steadier than the watch's. Once the two have been further apart for 15
  seconds (`together_wait_secs`) the phone was left behind and the watch places
  you. A phone left within 5 m of where you sit in the next room still places you
  in its own room; set `together_m` to 0 if that happens to you often.
- When the phone and the watch name rooms next to each other and the watch's is
  the room you were already in, the watch keeps you there until the two agree
  (`together_hold`): a phone fix just over the wall would otherwise move you to
  and fro.

Until you unlock a watch you have put on, your phone places you. While the lock
state is unknown (no Private BLE tracker for the watch, or nothing heard from it
within `stale_after_secs`), PitterPatter's usual rules and the charger sensor decide.

**iPhone.** An iPhone says the same kind of thing: a bit that is set while it is
unlocked and in use. A phone in use is in someone's hand, so it speaks for its
owner next, after a watch that says it is worn and ahead of everything else, even
when its charger sensor says it is charging (you are using it on its cable). The
bit shows an unlock at once but a lock up to a minute late, which is why a worn
watch still comes first.

The settings named here are
[PitterPatter's own](https://github.com/davidcoulson/pitterpatter/blob/main/docs/tuning.md#tuning-reference).

## Where you see it

- On the [Live](https://github.com/davidcoulson/pitterpatter/blob/main/docs/live.md) page a locked watch has a lock badge on its disc. A
  watch's details say whether it is on a wrist; with **Expert** on they say
  **Worn** or **Locked** and since when, and an iPhone's, iPad's or Mac's say
  **In use** or **Locked**. A person with a worn watch reads *watch on wrist*.
- While the phone and the watch place you together, both have a combined-shapes
  badge on the Live page (with Expert on) and your `with` attribute names the watch.
- In the map's Rooms list, a person's chip has a grey icon while a locked iPhone is
  what tracks them.
- On `sensor.<person>_pitterpatter_person_location`:

| Attribute | Value |
|---|---|
| `watches` | each of their watches whose lock state is known now: `true` on a wrist and unlocked, `false` locked |
| `phones` | the same for their iPhones: `true` in use, `false` locked |
| `screens` | the same for their iPads and Macs |
| `watches_since`, `phones_since` | for each, when it last changed, as `[time, partial]`: the time in seconds since 1970, and `partial` `true` when it was already so before then |

Its `considered` list, which names every thing that was in the running, also
shows `worn` for a watch and `in_use` for a phone when known. (`considered` can
be the snapshot from when a held place was set.)

For automations each device has a binary sensor, on its own PitterPatter device:

| Entity | On while |
|---|---|
| `binary_sensor.<thing>_pitterpatter_in_use` | the iPhone, iPad or Mac is unlocked and in use |
| `binary_sensor.<thing>_pitterpatter_unlocked` | the Apple Watch is on a wrist and unlocked |

- One appears the first time the device is heard saying so, so a device that never
  does has none. It has to belong to a person in PitterPatter.
- An unlock shows within seconds. A lock can show later: about a minute on an
  iPhone. A Mac was seen to show an unlock over two minutes late.
- It is `unknown` once the device has not been heard for two minutes.
- `status_byte`, `flags_byte` and `last_heard` are what the device sent, and when,
  at the last change. They are not updated in between.

## While it is not loaded

The attributes above are no longer published and the binary sensors are unavailable. PitterPatter goes by what it last knew
for five minutes. After that it does not know whether a watch is worn or a phone
is in use, and the rules that need to know stay off: a watch left at home can
then make its owner read home. Since when each was so is counted anew
afterwards.

## The watch log

What Apple devices send is kept for 48 hours, for trackers whose entity id starts
`device_tracker.private_ble_` and contains `watch`, `phone`, `ipad` or `macbook`
(a renamed one may not be), in
`.cache/pitterpatter/pitterpatter_watch_log` in Home Assistant's configuration folder, on your own system.
It has their Bluetooth addresses, so look at it before you share it. Old files are
deleted only while the log is being written: if nothing writes it any more, delete
the folder yourself.

## Removing

Delete the **PitterPatter: Apple Devices** entry under Settings > Devices & services,
then remove the download in the Marketplace. The reading ends with it: PitterPatter
then no longer knows whether a watch is worn or a phone, iPad or Mac is in use,
and goes by movement and the charger sensors alone.

## Problems and source

Report problems at [PitterPatter's issues](https://github.com/davidcoulson/pitterpatter/issues).
This repository is built from `addons/pitterpatter_people_apple` in
[PitterPatter's](https://github.com/davidcoulson/pitterpatter), so send changes there.
