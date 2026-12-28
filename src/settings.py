"""Options the user can change in a text file, because Galaxy has no settings page for plugins.

The file lives outside the plugin's folder, so that updating the plugin keeps it.
"""
import configparser
import logging
import os
import pathlib
from typing import NamedTuple, Optional

logger = logging.getLogger(__name__)

SECTION = "steam"
TEMPLATE = """\
; Settings of the Steam plugin for GOG Galaxy.
; Save this file and restart Galaxy after changing it.

[steam]

; Also import demos and playtests: yes or no
import_demos = no
"""


class Settings(NamedTuple):
    import_demos: bool = False


def settings_path() -> Optional[pathlib.Path]:
    local_app_data = os.environ.get("LOCALAPPDATA")
    if not local_app_data:
        return None
    return pathlib.Path(local_app_data, "GOG.com", "Galaxy", "Configuration", "plugins", "steam", "settings.ini")


def load_settings() -> Settings:
    """Read the settings, and create the file with the defaults if it doesn't exist yet."""
    path = settings_path()
    if path is None:
        return Settings()
    try:
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(TEMPLATE, encoding="utf-8")
        parser = configparser.ConfigParser(interpolation=None)
        parser.read_string(path.read_text(encoding="utf-8-sig"))
        settings = Settings(import_demos=parser.getboolean(SECTION, "import_demos", fallback=False))
    except (OSError, ValueError, configparser.Error) as error:
        logger.warning("Cannot use the settings file, using the defaults: %s", type(error).__name__)
        return Settings()
    logger.info("Settings: %s", settings)
    return settings
