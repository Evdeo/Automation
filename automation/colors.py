"""Pixel color reading and comparison."""

import pyautogui

from automation.windows import _get_window_position


def _parse_hex(color):
    """Parse a hex color string like '#FF00AA' into (R, G, B)."""
    color = color.lstrip('#')
    return (int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16))


def get_color(item):
    """Get the hex color at the center pixel of an element.

    Returns a string like '#FF0000'.
    """
    win_x, win_y = _get_window_position()
    screen_x = win_x + item.rect[0] + item.rect[2] // 2
    screen_y = win_y + item.rect[1] + item.rect[3] // 2
    img = pyautogui.screenshot(region=(screen_x, screen_y, 1, 1))
    r, g, b = img.getpixel((0, 0))[:3]
    return f'#{r:02X}{g:02X}{b:02X}'


def get_color_at(rel_x, rel_y):
    """Get the hex color at a window-relative coordinate.

    Returns a string like '#FF0000'.
    """
    win_x, win_y = _get_window_position()
    screen_x = win_x + rel_x
    screen_y = win_y + rel_y
    img = pyautogui.screenshot(region=(screen_x, screen_y, 1, 1))
    r, g, b = img.getpixel((0, 0))[:3]
    return f'#{r:02X}{g:02X}{b:02X}'


def color_matches(actual, expected, tolerance=30):
    """Compare two hex colors with per-channel RGB tolerance.

    Returns True if each channel (R, G, B) differs by at most `tolerance`.
    """
    r1, g1, b1 = _parse_hex(actual)
    r2, g2, b2 = _parse_hex(expected)
    return (abs(r1 - r2) <= tolerance
            and abs(g1 - g2) <= tolerance
            and abs(b1 - b2) <= tolerance)
