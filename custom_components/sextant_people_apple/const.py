"""Names and versions; imports nothing, so the config flow loads quickly."""
DOMAIN = "sextant_people_apple"

# The integration this one adds to, and the oldest release and the interface versions (its api.py) it works with.
PARENT = "sextant"
PARENT_NAME = "Sextant"
PARENT_URL = "https://github.com/davidcoulson/sextant"
# shortcut: a guess at the release that yields the Apple group; set it to that release before publishing.
MIN_SEXTANT = "2026.12.29.1"
INTERFACES = (1,)
# The add-on this one adds to, which must be loaded too.
PEOPLE = "sextant_people"
PEOPLE_NAME = "Sextant: People"
PEOPLE_URL = "https://github.com/davidcoulson/sextant-people"
# shortcut: a guess at its first release; set it to that before publishing.
MIN_PEOPLE = "2026.12.29.1"
