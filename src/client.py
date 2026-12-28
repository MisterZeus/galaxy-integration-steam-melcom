import glob
import itertools
import logging
import os
import enum
import platform
from importlib import import_module
from typing import Iterable, Optional, Dict, Any

import vdf
from galaxy.api.types import LocalGame, LocalGameState


logger = logging.getLogger(__name__)


# Steam exposes legacy duplicate app ids for GTA classics in some license sets.
# Normalize them so Galaxy receives one canonical source entry per game.
CANONICAL_APP_ID_ALIASES = {
    "12230": "12100",  # Grand Theft Auto III
    "12240": "12110",  # Grand Theft Auto: Vice City
    "12250": "12120",  # Grand Theft Auto: San Andreas
}


def normalize_app_id(app_id: str) -> str:
    return CANONICAL_APP_ID_ALIASES.get(str(app_id), str(app_id))


class StateFlags(enum.Flag):
    """StateFlags from appmanifest.acf file"""
    Invalid = 0
    Uninstalled = 1
    UpdateRequired = 2
    FullyInstalled = 4
    Encrypted = 8
    Locked = 16
    FilesMissing = 32
    AppRunning = 64
    FilesCorrupt = 128
    UpdateRunning = 256
    UpdatePaused = 512
    UpdateStarted = 1024
    Uninstalling = 2048
    BackupRunning = 4096
    Reconfiguring = 65536
    Validating = 131072
    AddingFiles = 262144
    Preallocating = 524288
    Downloading = 1048576
    Staging = 2097152
    Committing = 4194304
    UpdateStopping = 8388608


class CaseInsensitiveDict(dict):
    def __setitem__(self, key, value):
        super().__setitem__(key.lower(), value)

    def __getitem__(self, key):
        return super().__getitem__(key.lower())


def load_vdf(path: str) -> Dict[str, Any]:
    with open(path, encoding="utf-8", errors="replace") as file:
        return vdf.load(file, mapper=CaseInsensitiveDict)


winreg: Any = None

if platform.system() == "Windows":
    winreg = import_module("winreg")


    def registry_apps_as_dict():
        try:
            apps = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam\Apps")
        except OSError as e:
            logger.info("Steam Apps registry cannot be read: %s", str(e))
            return {}

        apps_dict = dict()
        sub_key_index = 0

        while True:
            try:
                sub_key_name = winreg.EnumKey(apps, sub_key_index)
            except OSError:
                # OSError marks the end of the enumeration: https://docs.python.org/3/library/winreg.html#winreg.EnumKey
                break
            try:
                sub_key_dict = dict()
                with winreg.OpenKey(apps, sub_key_name) as sub_key:
                    value_index = 0
                    while True:
                        try:
                            v = winreg.EnumValue(sub_key, value_index)
                            sub_key_dict[v[0]] = v[1]
                            value_index += 1
                        except OSError:
                            break
                apps_dict[sub_key_name] = sub_key_dict
                sub_key_index += 1
            except OSError:
                logger.exception("Failed to parse Steam registry")
                break

        winreg.CloseKey(apps)

        return apps_dict


elif platform.system().lower() == "darwin":
    # macOS registry emulation via registry.vdf.
    def registry_apps_as_dict():
        try:
            registry = load_vdf(os.path.expanduser("~/Library/Application Support/Steam/registry.vdf"))
        except OSError:
            logger.exception("Failed to read Steam registry")
            return {}

        try:
            return registry["Registry"]["HKCU"]["Software"]["Valve"]["Steam"]["Apps"]
        except KeyError:
            logger.exception("Failed to parse Steam registry")
            return {}

# Fallback for other systems.
else:
    def registry_apps_as_dict():
        return {}


def local_games_list():
    local_games = []
    try:
        library_folders = get_library_folders()
        logger.debug("Checking library folders: %s", str(library_folders))
        app_states = {}
        for game, game_data in registry_apps_as_dict().items():
            state = LocalGameState.None_
            for k, v in game_data.items():
                if k.lower() == "running" and str(v) == "1":
                    state |= LocalGameState.Running
                if k.lower() == "installed" and str(v) == "1":
                    state |= LocalGameState.Installed
            app_id = normalize_app_id(game)
            app_states[app_id] = app_states.get(app_id, LocalGameState.None_) | state
        # A dictionary, because two libraries can list the same game
        for app_id in dict.fromkeys(map(app_id_from_manifest_path, get_app_manifests(library_folders))):
            if app_id in app_states:
                local_games.append(LocalGame(app_id, app_states[app_id]))
    except:
        logger.exception("Failed to get local games list")
    return local_games


def get_state_changes(old_list, new_list):
    old_dict = {x.game_id: x.local_game_state for x in old_list}
    new_dict = {x.game_id: x.local_game_state for x in new_list}
    result = []
    # Games removed from the local registry state.
    result.extend(LocalGame(id, LocalGameState.None_) for id in old_dict.keys() - new_dict.keys())
    # Games newly added to the local registry state.
    result.extend(local_game for local_game in new_list if local_game.game_id in new_dict.keys() - old_dict.keys())
    # Games whose local state changed.
    result.extend(
        LocalGame(id, new_dict[id]) for id in new_dict.keys() & old_dict.keys() if new_dict[id] != old_dict[id])
    return result


def get_library_folders() -> Iterable[str]:
    if platform.system() == "Windows":
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
                configuration_folder = str(winreg.QueryValueEx(key, "SteamPath")[0])
        except OSError:
            logger.info("Steam not installed")
            return []
    elif platform.system().lower() == "darwin":
        configuration_folder = os.path.expanduser("~/Library/Application Support/Steam")
    else:
        raise RuntimeError("Not supported OS")
    if not configuration_folder:
        return []

    steam_apps_folder = os.path.join(configuration_folder, "steamapps")  # Steam stores the default library in the configuration folder.
    library_folders_config = os.path.join(steam_apps_folder, "libraryfolders.vdf")
    library_folders = []
    try:
        config = load_vdf(library_folders_config)["LibraryFolders"]
        for i in itertools.count(1):
            library_folder = config.get(str(i))
            if library_folder is None:
                break
            try:
                library_path = library_folder["path"]
            except TypeError:
                library_path = library_folder
            library_folders.append(os.path.join(library_path, "steamapps"))
    except (OSError, SyntaxError, KeyError):
        logger.exception("Failed to parse %s", library_folders_config)
        library_folders = []

    deduplicated = []
    seen_paths = set()
    for path in [steam_apps_folder] + library_folders:
        normalized = os.path.normcase(os.path.normpath(path))
        if normalized in seen_paths:
            continue
        seen_paths.add(normalized)
        deduplicated.append(path)
    return deduplicated


def get_client_executable() -> Optional[str]:
    if platform.system() == "Windows":
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
                return str(winreg.QueryValueEx(key, "SteamExe")[0])
        except OSError:
            logger.info("Steam not installed")
            return None
    elif platform.system() == "Darwin":
        return "/Applications/Steam.app/Contents/MacOS/steam_osx"
    else:
        raise RuntimeError("Not supported OS")


def get_app_manifests(library_folders: Iterable[str]) -> Iterable[str]:
    for library_folder in library_folders:
        escaped_path = glob.escape(library_folder)
        yield from glob.iglob(os.path.join(escaped_path, "*.acf"))


def app_id_from_manifest_path(path):
    app_id = os.path.basename(path)[len('appmanifest_'):-4]
    return normalize_app_id(app_id)


def get_local_sizes() -> Dict[str, Optional[int]]:
    """Read the size on disk of every installed or downloading game. None means that it cannot be read."""
    sizes: Dict[str, Optional[int]] = {}
    for path in get_app_manifests(get_library_folders()):
        size = None
        try:
            app_state = load_vdf(path)["AppState"]
            installed = StateFlags.FullyInstalled in StateFlags(int(app_state["StateFlags"]))
            size = int(app_state["SizeOnDisk" if installed else "BytesDownloaded"])
        except Exception as e:
            logger.warning("Cannot read the size in %s: %r", path, e)
        sizes[app_id_from_manifest_path(path)] = size
    return sizes
