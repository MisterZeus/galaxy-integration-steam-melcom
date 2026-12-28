"""Protects the saved Steam login with DPAPI, the encryption service built into Windows.

Windows derives the key from the user's Windows account and never hands it to
the plugin, so no key has to be stored next to the data it protects. Another
Windows user, or someone who copies Galaxy's database to another computer,
cannot read the login. Programs run by the same Windows user still can.
"""
import base64
import json
import logging
import sys
from typing import Dict

logger = logging.getLogger(__name__)

FORMAT_VERSION_DPAPI = "dpapi_v1"
KEY_FORMAT_VERSION = "_format_version"
KEY_DATA = "data"

_ENTROPY = b"galaxy-integration-steam"
_CRYPTPROTECT_UI_FORBIDDEN = 0x1


class CredentialStorageError(Exception):
    pass


def is_supported() -> bool:
    return sys.platform == "win32"


def _dpapi(function_name: str, data: bytes) -> bytes:
    if not is_supported():
        raise CredentialStorageError("Saving the Steam login is only supported on Windows")

    import ctypes
    from ctypes import wintypes

    class DataBlob(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    def to_blob(value: bytes) -> DataBlob:
        buffer = ctypes.create_string_buffer(value, len(value))
        return DataBlob(len(value), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_char)))

    function = getattr(ctypes.WinDLL("crypt32", use_last_error=True), function_name)
    function.restype = wintypes.BOOL
    function.argtypes = [
        ctypes.POINTER(DataBlob), wintypes.LPVOID, ctypes.POINTER(DataBlob),
        wintypes.LPVOID, wintypes.LPVOID, wintypes.DWORD, ctypes.POINTER(DataBlob),
    ]
    local_free = ctypes.WinDLL("kernel32").LocalFree
    local_free.restype = wintypes.HLOCAL
    local_free.argtypes = [wintypes.HLOCAL]

    source, entropy, result = to_blob(data), to_blob(_ENTROPY), DataBlob()
    if not function(
        ctypes.byref(source), None, ctypes.byref(entropy), None, None,
        _CRYPTPROTECT_UI_FORBIDDEN, ctypes.byref(result),
    ):
        raise CredentialStorageError(f"{function_name} failed with error {ctypes.get_last_error()}")
    try:
        return ctypes.string_at(result.pbData, result.cbData)
    finally:
        local_free(ctypes.cast(result.pbData, ctypes.c_void_p))


def encrypt_credentials(credentials: Dict[str, str]) -> Dict[str, str]:
    protected = _dpapi("CryptProtectData", json.dumps(credentials).encode("utf-8"))
    return {
        KEY_FORMAT_VERSION: FORMAT_VERSION_DPAPI,
        KEY_DATA: base64.b64encode(protected).decode("ascii"),
    }


def decrypt_credentials(stored: Dict[str, str]) -> Dict[str, str]:
    if stored.get(KEY_FORMAT_VERSION) != FORMAT_VERSION_DPAPI:
        raise CredentialStorageError("The login was saved by another plugin version, please sign in again")
    try:
        return json.loads(_dpapi("CryptUnprotectData", base64.b64decode(stored[KEY_DATA])))
    except (KeyError, ValueError) as e:
        raise CredentialStorageError(f"The saved login is damaged: {e!r}") from e
