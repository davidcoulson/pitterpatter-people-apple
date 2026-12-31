"""PitterPatter: Apple Devices, an add-on to PitterPatter that also needs PitterPatter: People.

It imports nothing from either: link.py asks the object in hass.data["pitterpatter"]["api"], fetched anew each time,
so a reload of PitterPatter's code never leaves it holding the old one.
"""
import asyncio
import json
import logging
import sys
from pathlib import Path

from homeassistant.config_entries import SIGNAL_CONFIG_ENTRY_CHANGED, ConfigEntryChange, ConfigEntryState
from homeassistant.core import CoreState, callback
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from . import engine, link, requires, watch_adverts
from .const import (DOMAIN, INTERFACES, MIN_PEOPLE, MIN_PITTERPATTER, PARENT, PARENT_NAME, PARENT_URL, PEOPLE, PEOPLE_NAME,
                    PEOPLE_URL)
from .engine import SOURCE

# The version this module's code is, read at import (which runs in the import executor).
_CODE_VERSION = json.loads((Path(__file__).parent / "manifest.json").read_text())["version"]

_LOGGER = logging.getLogger(__name__)
_PLATFORMS = ["binary_sensor"]
_HALFWAY = (ConfigEntryState.SETUP_IN_PROGRESS, ConfigEntryState.UNLOAD_IN_PROGRESS)


def _entries(hass, domain) -> list:
    return hass.config_entries.async_entries(domain, include_ignore=False, include_disabled=False)


def _loaded(hass, domain) -> bool:
    return any(entry.state is ConfigEntryState.LOADED for entry in _entries(hass, domain))


def _not_running(on_disk, minimum) -> str:
    """The update is there but the old code still runs: updating again would not help."""
    have = requires.parse_version(on_disk)
    return "not_loaded" if have is not None and have >= requires.parse_version(minimum) else "too_old"


def _check_pitterpatter(hass, on_disk) -> bool:
    link.bind(hass)
    entries, api = _entries(hass, PARENT), link.api()
    if not entries:
        state = "missing"
    # By its state, not the flag "pitterpatter_reloading": that is still set when hot_reload fires.
    elif not _loaded(hass, PARENT):
        return False   # starting, or failed, which Home Assistant shows itself: the notice stays as it is
    elif api is not None and api.interface > max(INTERFACES):
        state = "too_new"
    elif (api is None or api.interface not in INTERFACES or requires.verdict(True, api.release, MIN_PITTERPATTER) != "ok"
          or not link.ready(api)):
        state = _not_running(on_disk, MIN_PITTERPATTER)
    else:
        state = "ok"
    return requires.report(hass, domain=DOMAIN, needs=PARENT, name=PARENT_NAME, url=PARENT_URL, state=state,
                           installed=on_disk if api is None else api.release, minimum=MIN_PITTERPATTER)


def _check_people(hass, on_disk) -> bool:
    entries = _entries(hass, PEOPLE)
    # In Home Assistant both are below custom_components.
    running = getattr(sys.modules.get(__name__.removesuffix(DOMAIN) + PEOPLE), "_CODE_VERSION", None)
    if not entries:
        state = "missing"
    elif not _loaded(hass, PEOPLE):
        states = {entry.state for entry in entries}
        # Its files are gone or do not import: Home Assistant never came to its entry, and will not.
        never = hass.state is CoreState.running and PEOPLE not in hass.config.components
        if (states & {*_HALFWAY} or ConfigEntryState.NOT_LOADED in states and not never
                or ConfigEntryState.SETUP_RETRY in states and not _loaded(hass, PARENT)):
            return False   # on its way, or waiting for PitterPatter itself: the notice stays as it is
        state = "not_unloaded" if ConfigEntryState.FAILED_UNLOAD in states else "not_running"
    elif requires.verdict(True, running, MIN_PEOPLE) != "ok":
        state = _not_running(on_disk, MIN_PEOPLE)
    else:
        state = "ok"
    return requires.report(hass, domain=DOMAIN, needs=PEOPLE, name=PEOPLE_NAME, url=PEOPLE_URL, state=state,
                           installed=running or on_disk, minimum=MIN_PEOPLE)


async def check_needs(hass) -> bool:
    """Whether a PitterPatter and a PitterPatter: People this add-on can use are running; when not, Repairs says what to do."""
    # Read first, so nothing changes between the verdicts and what the caller does with them.
    on_disk = [await hass.async_add_executor_job(
        requires.read_manifest_version, hass.config.path(f"custom_components/{domain}/manifest.json")) for domain in (PARENT, PEOPLE)]
    # Both, so that one who lacks both reads it at once.
    return all([_check_pitterpatter(hass, on_disk[0]), _check_people(hass, on_disk[1])])


def _clear_marketplace_restart(hass) -> None:
    """Drop Marketplace's "restart to finish the update" repair once that version runs: it cannot see reload_code."""
    for (domain, issue_id), issue in list(ir.async_get(hass).issues.items()):
        if (domain == "marketplace" and issue_id.startswith("restart_required_")
                and issue.issue_domain == DOMAIN and issue_id.endswith(f"/{_CODE_VERSION}")):
            ir.async_delete_issue(hass, domain, issue_id)


def _serve(hass) -> None:
    """Answer PitterPatter, and keep the watch log. The core does neither while this add-on has an entry."""
    removers = hass.data[DOMAIN] = []
    removers.append(link.api().register_hook(DOMAIN, "adverts", SOURCE))
    if stop_log := watch_adverts.setup(hass):   # None without Bluetooth
        removers.append(stop_log)


def _stop(hass) -> None:
    """Take both back; the log writes what it still has."""
    removers = hass.data.pop(DOMAIN, None) or []
    try:
        while removers:
            removers.pop(0)()
    finally:
        for remove in removers:   # one raised: the other still goes
            remove()
        engine.reset()


def _end_wait(hass) -> None:
    if stop := hass.data.pop(f"{DOMAIN}_waiting", None):
        stop()


def _wait(hass, entry) -> None:
    """Try again as soon as both run: Home Assistant's own next try, and so an old notice, may be 80 s away."""
    @callback
    def _on_entry_change(change, changed) -> None:
        if (changed.domain in (PARENT, PEOPLE) and entry.state is ConfigEntryState.SETUP_RETRY
                and _loaded(hass, PARENT) and _loaded(hass, PEOPLE)):
            _end_wait(hass)
            hass.config_entries.async_schedule_reload(entry.entry_id)

    # Not the entry's: Home Assistant takes those back as the setup is refused.
    hass.data[f"{DOMAIN}_waiting"] = async_dispatcher_connect(hass, SIGNAL_CONFIG_ENTRY_CHANGED, _on_entry_change)


async def async_setup_entry(hass, entry) -> bool:
    """Set up, or wait for PitterPatter and PitterPatter: People: Home Assistant tries again by itself."""
    _end_wait(hass)
    if not await check_needs(hass):
        _wait(hass, entry)
        raise ConfigEntryNotReady("Waiting for PitterPatter and PitterPatter: People in versions that this one can use; "
                                  "if both are running, see Repairs")
    await hass.data["pitterpatter"]["api"].take_over(DOMAIN, entry)   # an install from before the rename: its entry's devices and entities
    _clear_marketplace_restart(hass)

    async def _check_again() -> None:
        ok = await check_needs(hass)
        if ok and DOMAIN in hass.data:
            return
        # Halfway through a setup or unload there is no verdict yet, and its end is another change.
        if ok or not any(e.state in _HALFWAY for domain in (PARENT, PEOPLE) for e in _entries(hass, domain)):
            hass.config_entries.async_schedule_reload(entry.entry_id)   # that setup serves, or waits

    @callback
    def _on_entry_change(change, changed) -> None:
        """Any integration's config entry was added, removed or changed state."""
        if changed.domain not in (PARENT, PEOPLE):
            return
        if changed.domain == PEOPLE and not _loaded(hass, PEOPLE):
            _stop(hass)
        # An ordinary reload passes through these states; a disabled one stays there.
        if (change is not ConfigEntryChange.UPDATED or changed.disabled_by
                or changed.state not in (ConfigEntryState.NOT_LOADED, *_HALFWAY)):
            entry.async_create_background_task(hass, _check_again(), f"{DOMAIN} check {changed.domain}")

    @callback
    def _on_hot_reload(event) -> None:
        if (domain := event.data.get("domain")) in (PARENT, PEOPLE):
            entry.async_create_background_task(hass, _check_again(), f"{DOMAIN} check {domain}")

    # No wait between the check and these, so no change is missed.
    entry.async_on_unload(async_dispatcher_connect(hass, SIGNAL_CONFIG_ENTRY_CHANGED, _on_entry_change))
    entry.async_on_unload(hass.bus.async_listen("hot_reload", _on_hot_reload))
    forwarded = False
    try:
        _serve(hass)
        forwarded = True
        await hass.config_entries.async_forward_entry_setups(entry, _PLATFORMS)
    # A failed setup is never unloaded, so nothing may be left.
    except (Exception, asyncio.CancelledError):
        _stop(hass)
        if forwarded:
            try:
                await hass.config_entries.async_unload_platforms(entry, _PLATFORMS)   # or the next try finds it set up already
            except Exception:  # noqa: BLE001 - it was never set up
                _LOGGER.debug("The sensors' platform was not unloaded after a failed setup", exc_info=True)
        raise
    return True


async def async_unload_entry(hass, entry) -> bool:
    """What it adds to hass.data goes here, as reload_code leaves it to this unload."""
    # The platform first: when Home Assistant cannot unload it the entry stays loaded, and so the add-on stays at work.
    if not await hass.config_entries.async_unload_platforms(entry, _PLATFORMS):
        return False
    _stop(hass)
    return True


async def async_remove_entry(hass, entry) -> None:
    """Drop its notices, which one removed while it waited would leave until a restart."""
    _end_wait(hass)
    for needs in (PARENT, PEOPLE):
        ir.async_delete_issue(hass, DOMAIN, f"needs_{needs}")
