# Sextant: Apple Devices

Reads what Apple devices say of themselves over Bluetooth, for
[Sextant](https://github.com/davidcoulson/sextant), which shows where people,
pets and things are, in Home Assistant.

- **Apple Watch:** whether it is worn and unlocked, or off the wrist. Sextant then
  knows which of a person's devices to follow.
- **iPhone, iPad and Mac:** whether it is in use.

Both are attributes of the person's Sextant location sensor. There are no entities
or settings of its own.

## What it needs

- Sextant 2026.12.29.1 or later, installed and set up.
- [Sextant: People](https://github.com/davidcoulson/sextant-people), installed and
  set up. If one of the two is missing or too old, this add-on waits and Repairs
  says what to do.
- Home Assistant 2026.10.0 or later.
- The devices set up in Home Assistant's Private BLE Device integration.

## Install

1. In the Home Assistant Marketplace, add
   `https://github.com/davidcoulson/sextant-people-apple` as a custom repository of
   the type Integration, and download it.
2. Restart Home Assistant.
3. Under Settings > Devices & services, add **Sextant: Apple Devices**. There is
   nothing to fill in.

## While it is not loaded

Sextant goes by what it last knew for five minutes. After that it does not know
whether a watch is worn or a phone is in use, and the rules that need to know stay
off: a watch left at home can then make its owner read home. Since when each was so is counted anew afterwards.

## The watch log

What the watches, phones, iPads and Macs send is kept for 48 hours in
`sextant_watch_log` in Home Assistant's configuration folder, on your own system.
It has their Bluetooth addresses, so look at it before you share it. Old files are
deleted only while the log is being written: if nothing writes it any more, delete
the folder yourself.

## Removing

Delete the **Sextant: Apple Devices** entry under Settings > Devices & services,
then remove the download in the Marketplace. Sextant then does this work itself
again. A later Sextant release will take its own part out; from then on, removing
this add-on ends it.

## Problems and source

Report problems at [Sextant's issues](https://github.com/davidcoulson/sextant/issues).
This repository is built from `addons/sextant_people_apple` in
[Sextant's](https://github.com/davidcoulson/sextant), so send changes there.
