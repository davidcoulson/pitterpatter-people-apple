"""Names and versions; imports nothing, so the config flow loads quickly."""
DOMAIN = "pitterpatter_people_apple"

# The integration this one adds to, and the oldest release and the interface versions (its api.py) it works with.
PARENT = "pitterpatter"
PARENT_NAME = "PitterPatter"
PARENT_URL = "https://github.com/davidcoulson/pitterpatter"
# shortcut: a guess at the release that yields the Apple group; set it to that release before publishing.
MIN_PITTERPATTER = "2026.12.29.1"
INTERFACES = (1,)
# The add-on this one adds to, which must be loaded too.
PEOPLE = "pitterpatter_people"
PEOPLE_NAME = "PitterPatter: People"
PEOPLE_URL = "https://github.com/davidcoulson/pitterpatter-people"
# shortcut: a guess at its first release; set it to that before publishing.
MIN_PEOPLE = "2026.12.29.1"
