"""Shows Windows notifications through the notification area, with nothing but Windows' own functions.

Windows only shows a notification that belongs to an icon near the clock, and hides it together
with the icon. So the icon appears with a message and goes away a little later.
"""
import logging
import queue
import sys
import threading
import time
from typing import Optional

logger = logging.getLogger(__name__)

TITLE = "Steam in GOG Galaxy"
SHOW_SECONDS = 12
MIN_SECONDS_PER_MESSAGE = 5

_NIM_ADD, _NIM_MODIFY, _NIM_DELETE = 0, 1, 2
_NIF_ICON, _NIF_TIP, _NIF_INFO = 0x2, 0x4, 0x10
_NIIF_INFO, _NIIF_WARNING, _NIIF_NOSOUND, _NIIF_RESPECT_QUIET_TIME = 0x1, 0x2, 0x10, 0x80
_IDI_INFORMATION = 32516
_PM_REMOVE = 1


def is_supported() -> bool:
    return sys.platform == "win32"


def shorten(text: str, limit: int) -> str:
    """Cut a text to the size of a Windows field, which counts in UTF-16 units and ends with a zero."""
    if len(text.encode("utf-16-le")) // 2 < limit:
        return text
    return text.encode("utf-16-le")[:(limit - 2) * 2].decode("utf-16-le", errors="ignore") + "…"


class WindowsNotifier:
    def __init__(self):
        self._messages: queue.Queue = queue.Queue()
        self._thread: Optional[threading.Thread] = None

    def show(self, text: str, warning: bool = False):
        """Returns at once. The messages are shown by a thread of their own."""
        if not is_supported():
            return
        if self._thread is None:
            self._thread = threading.Thread(target=self._run, name="notifications", daemon=True)
            self._thread.start()
        self._messages.put((text, warning))

    def close(self):
        """Take the icon away before the plugin ends. Otherwise it stays until the mouse touches it."""
        if self._thread is not None:
            self._messages.put(None)
            self._thread.join(2)
            self._thread = None

    def _run(self):
        while (message := self._messages.get()) is not None:
            try:
                if not self._show_burst(message):
                    return
            except Exception:
                logger.exception("Cannot show a notification")

    def _show_burst(self, message) -> bool:
        """Show a message and those that follow while the icon is there. False means that it's time to end."""
        icon = _TrayIcon()
        try:
            while True:
                icon.show(*message)
                shown_at = time.monotonic()
                message = None
                while time.monotonic() - shown_at < SHOW_SECONDS:
                    icon.handle_window_messages()
                    if message is None:
                        try:
                            message = self._messages.get(timeout=0.1)
                        except queue.Empty:
                            continue
                        if message is None:
                            return False
                    if time.monotonic() - shown_at >= MIN_SECONDS_PER_MESSAGE:
                        break
                    if self._closing():
                        return False
                    time.sleep(0.1)
                if message is None:
                    return True
        finally:
            icon.close()

    def _closing(self) -> bool:
        with self._messages.mutex:
            return None in self._messages.queue


class _TrayIcon:
    def __init__(self):
        import ctypes
        from ctypes import wintypes

        class Guid(ctypes.Structure):
            _fields_ = [("data", ctypes.c_byte * 16)]

        class NotifyIconData(ctypes.Structure):
            _fields_ = [
                ("cbSize", wintypes.DWORD), ("hWnd", wintypes.HWND), ("uID", wintypes.UINT), ("uFlags", wintypes.UINT),
                ("uCallbackMessage", wintypes.UINT), ("hIcon", wintypes.HICON), ("szTip", wintypes.WCHAR * 128),
                ("dwState", wintypes.DWORD), ("dwStateMask", wintypes.DWORD), ("szInfo", wintypes.WCHAR * 256),
                ("uVersion", wintypes.UINT), ("szInfoTitle", wintypes.WCHAR * 64), ("dwInfoFlags", wintypes.DWORD),
                ("guidItem", Guid), ("hBalloonIcon", wintypes.HICON),
            ]

        self._byref = ctypes.byref
        self._get_last_error = ctypes.get_last_error
        self._user32 = user32 = ctypes.WinDLL("user32", use_last_error=True)
        user32.CreateWindowExW.restype = wintypes.HWND
        user32.CreateWindowExW.argtypes = [
            wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD, *[ctypes.c_int] * 4,
            wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID]
        user32.DestroyWindow.argtypes = [wintypes.HWND]
        user32.LoadIconW.restype = wintypes.HICON
        user32.LoadIconW.argtypes = [wintypes.HINSTANCE, wintypes.LPVOID]
        user32.PeekMessageW.argtypes = [
            ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT, wintypes.UINT]
        user32.DispatchMessageW.argtypes = [ctypes.POINTER(wintypes.MSG)]
        user32.DispatchMessageW.restype = ctypes.c_ssize_t
        self._notify_icon = ctypes.WinDLL("shell32", use_last_error=True).Shell_NotifyIconW
        self._notify_icon.restype = wintypes.BOOL
        self._notify_icon.argtypes = [wintypes.DWORD, ctypes.POINTER(NotifyIconData)]

        self._message = wintypes.MSG()
        self._added = False
        # An invisible window, because every icon has to belong to one.
        self._window = user32.CreateWindowExW(0, "STATIC", TITLE, 0, 0, 0, 0, 0, None, None, None, None)
        if not self._window:
            raise OSError(f"CreateWindowExW failed with error {ctypes.get_last_error()}")
        self._data = NotifyIconData(cbSize=ctypes.sizeof(NotifyIconData), hWnd=self._window, uID=1)
        self._data.hIcon = user32.LoadIconW(None, _IDI_INFORMATION)
        self._data.szTip = TITLE

    def show(self, text: str, warning: bool):
        self._data.uFlags = _NIF_ICON | _NIF_TIP | _NIF_INFO
        self._data.szInfoTitle = TITLE
        self._data.szInfo = shorten(text, 256)
        self._data.dwInfoFlags = _NIIF_RESPECT_QUIET_TIME | (_NIIF_WARNING if warning else _NIIF_INFO | _NIIF_NOSOUND)
        if not self._notify_icon(_NIM_MODIFY if self._added else _NIM_ADD, self._byref(self._data)):
            raise OSError(f"Shell_NotifyIconW failed with error {self._get_last_error()}")
        self._added = True

    def handle_window_messages(self):
        while self._user32.PeekMessageW(self._byref(self._message), None, 0, 0, _PM_REMOVE):
            self._user32.DispatchMessageW(self._byref(self._message))

    def close(self):
        if self._added:
            self._notify_icon(_NIM_DELETE, self._byref(self._data))
            self._added = False
        if self._window:
            self._user32.DestroyWindow(self._window)
            self._window = None
