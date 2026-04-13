"""Physical input actions — click, type, keypress via pyautogui."""

import time

import pyautogui

from automation.windows import _get_window_position
from automation.scanner import _verify_element

# Disable pyautogui's fail-safe pause for automation speed
pyautogui.PAUSE = 0.05


def _element_screen_center(item):
    """Convert an element's window-relative rect to screen-absolute center coords."""
    win_x, win_y = _get_window_position()
    screen_x = win_x + item.rect[0] + item.rect[2] // 2
    screen_y = win_y + item.rect[1] + item.rect[3] // 2
    return screen_x, screen_y


def _check_element(item):
    """Run spot-check and print warning if element doesn't match."""
    if not _verify_element(item):
        print(
            f"WARNING: Expected {item.control_type} at "
            f"({item.rect[0]}, {item.rect[1]}) but found different element "
            f"— list may be stale, consider re-scanning"
        )


def click(item):
    """Physical click at the center of an element.

    Verifies the element is still at the expected position (prints warning if not)
    then clicks using pyautogui.
    """
    _check_element(item)
    x, y = _element_screen_center(item)
    pyautogui.click(x, y)


def click_at(rel_x, rel_y):
    """Physical click at window-relative coordinates (no element needed)."""
    win_x, win_y = _get_window_position()
    pyautogui.click(win_x + rel_x, win_y + rel_y)


def double_click(item):
    """Physical double-click at the center of an element."""
    _check_element(item)
    x, y = _element_screen_center(item)
    pyautogui.doubleClick(x, y)


def right_click(item):
    """Physical right-click at the center of an element."""
    _check_element(item)
    x, y = _element_screen_center(item)
    pyautogui.rightClick(x, y)


def type_text(item, text):
    """Click an element to focus it, then type text character by character."""
    _check_element(item)
    x, y = _element_screen_center(item)
    pyautogui.click(x, y)
    time.sleep(0.1)
    pyautogui.write(text, interval=0.02)


def press_key(key):
    """Press a keyboard key (e.g., 'enter', 'tab', 'escape')."""
    pyautogui.press(key)


def wait(seconds):
    """Wait for the specified number of seconds."""
    time.sleep(seconds)


def screenshot(filename):
    """Save a screenshot to the specified file."""
    pyautogui.screenshot(filename)


def get_text(item):
    """Get text content of an element (if available).

    Tries window_text() first, falls back to get_value().
    """
    try:
        text = item.raw.window_text()
        if text:
            return text
    except Exception:
        pass
    try:
        return item.raw.get_value()
    except Exception:
        return ''
