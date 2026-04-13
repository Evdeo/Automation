"""Window management — find, focus, and track windows."""

import time

from pywinauto import Desktop

_current_window = None


class WindowNotFoundError(Exception):
    pass


def focus_window(title):
    """Find and focus a window by title (substring match, case-insensitive).

    Stores it as the current window for coordinate conversion and scanning.
    """
    global _current_window
    desktop = Desktop(backend='uia')
    for win in desktop.windows():
        try:
            win_title = win.window_text()
        except Exception:
            continue
        if title.lower() in win_title.lower():
            win.set_focus()
            _current_window = win
            return win
    raise WindowNotFoundError(f"No window found matching '{title}'")


def wait_for_window(title, timeout=10):
    """Wait for a window matching title to appear, then focus it.

    Polls every 0.5s. Raises TimeoutError if not found within timeout.
    """
    elapsed = 0.0
    while elapsed < timeout:
        try:
            return focus_window(title)
        except WindowNotFoundError:
            time.sleep(0.5)
            elapsed += 0.5
    raise TimeoutError(f"Window '{title}' did not appear within {timeout}s")


def list_windows():
    """Print all visible top-level window titles."""
    desktop = Desktop(backend='uia')
    for win in desktop.windows():
        try:
            title = win.window_text()
        except Exception:
            continue
        if title.strip():
            print(title)


def _get_window_position():
    """Return (x, y) of the current window's top-left corner on screen."""
    if _current_window is None:
        raise RuntimeError("No window focused. Call focus_window() first.")
    rect = _current_window.rectangle()
    return (rect.left, rect.top)


def get_current_window():
    """Return the current window wrapper (set by focus_window)."""
    if _current_window is None:
        raise RuntimeError("No window focused. Call focus_window() first.")
    return _current_window
