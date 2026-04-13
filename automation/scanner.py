"""Element scanner — enumerate UI elements and build indexed lists."""

from dataclasses import dataclass, field
from typing import Any

from pywinauto import Desktop

from automation.windows import get_current_window, _get_window_position


@dataclass
class Element:
    """A UI element with its properties and window-relative coordinates."""
    index: int               # Position in the scanned list
    control_type: str        # 'Button', 'Edit', 'Text', 'CheckBox', etc.
    name: str                # Display name (may be empty string)
    automation_id: str       # Stable ID (may be empty string)
    rect: tuple              # (x, y, width, height) RELATIVE TO WINDOW
    raw: Any = field(repr=False)  # The pywinauto wrapper for advanced use


def scan(control_types=None):
    """Scan the current window and return an indexed list of all elements.

    Each element has window-relative coordinates in its rect field:
    (x, y, width, height) where (x, y) is the top-left relative to the window.

    Args:
        control_types: Optional list of types to include, e.g. ['Button', 'Edit'].
                       If None, all elements are included.

    Returns:
        list[Element]
    """
    window = get_current_window()
    win_rect = window.rectangle()
    win_left, win_top = win_rect.left, win_rect.top

    elements = []
    index = 0
    for child in window.descendants():
        try:
            info = child.element_info
            ctrl_type = info.control_type or ''
            name = info.name or ''
            auto_id = info.automation_id or ''
            r = child.rectangle()
            # Convert screen-absolute to window-relative
            x = r.left - win_left
            y = r.top - win_top
            w = r.right - r.left
            h = r.bottom - r.top
        except Exception:
            continue

        if control_types and ctrl_type not in control_types:
            continue

        elements.append(Element(
            index=index,
            control_type=ctrl_type,
            name=name,
            automation_id=auto_id,
            rect=(x, y, w, h),
            raw=child,
        ))
        index += 1

    return elements


def scan_ids():
    """Scan the current window and return a dict keyed by AutomationId.

    Elements without an AutomationId are skipped. Use this for stable tests
    where you reference elements by their IDs.

    Returns:
        dict[str, Element] — {automation_id: Element}
    """
    all_elements = scan()
    return {
        el.automation_id: el
        for el in all_elements
        if el.automation_id
    }


def _verify_element(item):
    """Spot-check that the element at the stored coordinates matches expectations.

    Uses ElementFromPoint (a single O(1) API call, no tree walk) to check that
    the element currently at the expected screen coordinates has the same
    control_type as the stored element.

    Returns True if match, False if mismatch or error.
    """
    try:
        win_x, win_y = _get_window_position()
        screen_x = win_x + item.rect[0] + item.rect[2] // 2
        screen_y = win_y + item.rect[1] + item.rect[3] // 2
        found = Desktop(backend='uia').from_point(screen_x, screen_y)
        return found.element_info.control_type == item.control_type
    except Exception:
        return False


def print_items(items, filter=None):
    """Pretty-print elements as a table.

    Args:
        items: list[Element] or dict[str, Element] (from scan_ids).
        filter: Optional control type string to show only matching elements.
    """
    if isinstance(items, dict):
        element_list = sorted(items.values(), key=lambda e: e.index)
    else:
        element_list = items

    if filter:
        element_list = [e for e in element_list if e.control_type == filter]

    # Header
    print(f"  {'Index':<6}| {'Type':<12}| {'Name':<20}| {'Position':<16}| {'Size':<10}| AutomationId")
    print(f"  {'------':<6}|{'-' * 13}|{'-' * 21}|{'-' * 17}|{'-' * 11}|{'-' * 20}")

    for el in element_list:
        pos = f"({el.rect[0]}, {el.rect[1]})"
        size = f"{el.rect[2]} x {el.rect[3]}"
        name = el.name if el.name else ''
        print(f"  {el.index:<6}| {el.control_type:<12}| {name:<20}| {pos:<16}| {size:<10}| {el.automation_id}")
