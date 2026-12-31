"""What Apple devices say of themselves in their advertisements, read by watch_adverts.py: a watch worn or locked, an iPhone,
iPad or Mac in use."""
import time
import types

from . import watch_adverts

_watch_worn: dict = {}      # watch ent -> [worn, since, partial, restored] (watch_adverts.since)
_phone_use: dict = {}       # phone ent -> [in use, since, partial, restored] (the same)


# Of the binary sensors: (kind, thing) -> (its tracker, None for one named after it; time.monotonic()) of when PitterPatter last asked.
asked: dict = {}


def _noted(kind, read):
    def ask(hass, thing, max_age, *tracker):
        asked[kind, thing] = tracker[0] if tracker else None, time.monotonic()
        return read(hass, thing, max_age, *tracker)
    return ask


def attributes(watches, phones, screens, now, before) -> dict:
    """The location sensor's attributes. ``before``: those it has now, or None."""
    return {"watches": watches, "phones": phones, "screens": screens,
            "watches_since": watch_adverts.since(_watch_worn, watches, now, before),
            # When each iPhone went into use or locked: "in use for 5 minutes" (a sleep rule) needs it.
            "phones_since": watch_adverts.since(_phone_use, phones, now, before, key="phones")}


def reset() -> None:
    """PitterPatter's sensors have the times from here on; these would be old ones at the next start."""
    _watch_worn.clear()
    _phone_use.clear()
    asked.clear()


# What PitterPatter asks (its api's ADVERT_CALLS). A thing not named after its tracker comes with that tracker, never with its id.
SOURCE = types.SimpleNamespace(worn=_noted("unlocked", watch_adverts.worn_now), in_use=_noted("in_use", watch_adverts.in_use_now), attributes=attributes)
