import hashlib
import logging
import platform
import uuid

logger = logging.getLogger(__name__)


def _system_id() -> str:
    """An identifier that Windows creates when it is installed. Reading it is immediate."""
    if platform.system() != "Windows":
        return ""
    import winreg
    try:
        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography", 0,
            winreg.KEY_READ | winreg.KEY_WOW64_64KEY,
        ) as key:
            return str(winreg.QueryValueEx(key, "MachineGuid")[0])
    except OSError as e:
        logger.warning("Cannot read the Windows machine ID: %r", e)
        return ""


def machine_id() -> bytes:
    """The ID this computer reports to Steam. LocalMachineCache keeps it, so it is created only once."""
    return hashlib.sha256(f"{uuid.getnode()}|{_system_id()}".encode()).digest()
