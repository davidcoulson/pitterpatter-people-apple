"""Whether an iPhone, iPad or Mac is in use, and whether an Apple Watch is unlocked, for automations: on the thing's PitterPatter device."""
import time
from datetime import UTC, datetime, timedelta

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import callback
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.event import async_track_time_interval

from . import engine, watch_adverts
from .const import DOMAIN, PARENT

PARALLEL_UPDATES = 0  # nothing here is polled

_CHECK = timedelta(seconds=5)
# PitterPatter asks every cycle while the thing is someone's and of a class that has the bit; an older PitterPatter not while a phone is not placed.
_ASKED_FOR = 900.0
# kind -> its icon, and its bit in [status, action, flags].
KINDS = {"in_use": ("mdi:cellphone", lambda ni: bool(ni[0] & watch_adverts.IN_USE)),
         "unlocked": ("mdi:watch", lambda ni: bool(ni[2] & watch_adverts.WORN))}


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    """The sensors there were, and one more for each thing whose bit is seen set: a model that never sets it would be off for good."""
    sensors = {}

    def add(keys) -> None:
        registry, parents = dr.async_get(hass), hass.config_entries.async_entries(PARENT, include_ignore=False, include_disabled=False)
        new = {}
        for kind, thing in keys:
            device = next((found for parent in parents if (found := registry.async_get_device_by_identifier((PARENT, thing), parent.entry_id))), None)
            if device is not None:
                sensor = new[kind, thing] = AppleSensor(kind, thing)
                # Not device_info: a device belongs to one config entry, so that would make a second one.
                sensor.device_entry = device
                sensor.read(hass)
        if new:
            sensors.update(new)
            async_add_entities(list(new.values()))

    def kept() -> list:
        return [key for known in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id) for kind in KINDS
                if known.unique_id.endswith(f"_{kind}") and (key := (kind, known.unique_id.removesuffix(f"_{kind}"))) not in sensors]

    add(kept())

    @callback
    def check(_now) -> None:
        registry = er.async_get(hass)
        for key in [k for k, s in sensors.items() if registry.async_get_entity_id("binary_sensor", DOMAIN, s._attr_unique_id) is None]:
            del sensors[key]   # PitterPatter took it with its thing, which may come back
        for sensor in sensors.values():
            if sensor.hass is not None and sensor.enabled and sensor.read(hass):   # none: it was disabled when it was added
                sensor.async_write_ha_state()
        add(kept())   # its thing's device may come after this add-on
        add([(kind, thing) for kind, thing in engine.asked if (kind, thing) not in sensors
             and (heard := _heard(hass, kind, thing)) and KINDS[kind][1](heard[0])])

    entry.async_on_unload(async_track_time_interval(hass, check, _CHECK))


def _heard(hass, kind, thing):
    """([status, action, flags], time.monotonic() of the advert) of what the thing said last, or None."""
    tracker, asked = engine.asked.get((kind, thing), (None, None))
    if asked is None or time.monotonic() - asked > _ASKED_FOR:
        return None
    data, at = watch_adverts.newest(hass, thing, watch_adverts.BIT_AGE, tracker) or (None, None)
    said = watch_adverts.nearby_info(data) if data else None
    return said and (said, at)


class AppleSensor(BinarySensorEntity):
    """One bit. Unknown once the device was not heard for BIT_AGE; its attributes are of when it last changed."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, kind, thing):
        self._kind, self._thing = kind, thing
        self.entity_id = f"binary_sensor.{thing}_pitterpatter_{kind}"
        self._attr_unique_id, self._attr_translation_key = f"{thing}_{kind}", kind
        self._attr_icon = KINDS[kind][0]
        self._on, self._said = None, {}

    @property
    def is_on(self):
        return self._on

    @property
    def extra_state_attributes(self) -> dict:
        return self._said

    def read(self, hass) -> bool:
        """Whether the bit is another than it was."""
        heard, was = _heard(hass, self._kind, self._thing), self._on
        self._on = KINDS[self._kind][1](heard[0]) if heard else None
        if heard and self._on != was:
            (status, action, flags), at = heard
            self._said = {"status_byte": f"0x{status << 4 | action:02x}", "flags_byte": f"0x{flags:02x}",
                          "last_heard": datetime.fromtimestamp(time.time() - (time.monotonic() - at), UTC).isoformat(timespec="seconds")}
        return self._on != was
