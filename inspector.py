"""Interactive element inspector — browse and identify UI elements.

Usage: python inspector.py

Two modes:
  - List mode: scan a window and browse elements by index, filter, search
  - Point mode: press Ctrl+I to inspect the element under the cursor
"""

import sys
import threading

import pyautogui
from pynput import keyboard

from automation.windows import focus_window, _get_window_position
from automation.scanner import scan, scan_ids, print_items


def _find_nearest_element(elements, rel_x, rel_y):
    """Find the element whose center is nearest to the given window-relative point."""
    best = None
    best_dist = float('inf')
    for el in elements:
        cx = el.rect[0] + el.rect[2] // 2
        cy = el.rect[1] + el.rect[3] // 2
        dist = (cx - rel_x) ** 2 + (cy - rel_y) ** 2
        if dist < best_dist:
            best_dist = dist
            best = el
    return best


def _show_element_detail(el):
    """Print detailed info for a single element."""
    print(f"\n  Element #{el.index}:")
    print(f"    Type: {el.control_type}")
    print(f"    Name: {el.name if el.name else '(none)'}")
    print(f"    AutomationId: {el.automation_id if el.automation_id else '(none)'}")
    print(f"    Position: ({el.rect[0]}, {el.rect[1]}) — Size: {el.rect[2]} x {el.rect[3]}")
    print()
    print(f"    Script usage (index-based):")
    print(f"      items = scan()")
    print(f"      click(items[{el.index}])")
    if el.automation_id:
        print(f"    Script usage (ID-based):")
        print(f"      ids = scan_ids()")
        print(f"      click(ids['{el.automation_id}'])")
    print()


def _point_mode(elements):
    """Enter point mode — Ctrl+I inspects element under cursor."""
    print("\n  Point mode active. Press Ctrl+I to inspect element under cursor.")
    print("  Press Ctrl+Q to return to list mode.\n")

    stop_event = threading.Event()

    def on_inspect():
        try:
            mx, my = pyautogui.position()
            win_x, win_y = _get_window_position()
            rel_x = mx - win_x
            rel_y = my - win_y
            el = _find_nearest_element(elements, rel_x, rel_y)
            if el:
                _show_element_detail(el)
            else:
                print("  No elements found.")
        except Exception as e:
            print(f"  Error: {e}")

    def on_quit():
        stop_event.set()

    hotkeys = keyboard.GlobalHotKeys({
        '<ctrl>+i': on_inspect,
        '<ctrl>+q': on_quit,
    })
    hotkeys.start()
    stop_event.wait()
    hotkeys.stop()
    print("  Returning to list mode.\n")


def main():
    print("=== Element Inspector ===")
    title = input("Enter window title (or part of it): ").strip()
    if not title:
        print("No title entered. Exiting.")
        sys.exit(1)

    try:
        focus_window(title)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

    print(f"\nScanning \"{title}\"...")
    elements = scan()
    print(f"Found {len(elements)} elements.\n")
    print_items(elements)

    print("\nCommands:")
    print("  [number]      - Show details for element at index")
    print("  filter [type] - Show only elements of a type (e.g., filter Button)")
    print("  search [text] - Search elements by name")
    print("  rescan        - Re-scan the window")
    print("  ids           - Show elements with AutomationIds")
    print("  point         - Switch to point-and-click mode (Ctrl+I to inspect)")
    print("  quit          - Exit")
    print()

    while True:
        try:
            cmd = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            break

        if not cmd:
            continue

        if cmd == 'quit':
            break

        elif cmd == 'rescan':
            print("Re-scanning...")
            elements = scan()
            print(f"Found {len(elements)} elements.\n")
            print_items(elements)

        elif cmd == 'ids':
            id_dict = scan_ids()
            print(f"\nFound {len(id_dict)} elements with AutomationIds.\n")
            print_items(id_dict)

        elif cmd == 'point':
            _point_mode(elements)

        elif cmd.startswith('filter '):
            filter_type = cmd[7:].strip()
            print_items(elements, filter=filter_type)

        elif cmd.startswith('search '):
            search_text = cmd[7:].strip().lower()
            matches = [e for e in elements if search_text in e.name.lower()]
            if matches:
                print_items(matches)
            else:
                print("  No elements found matching that name.")

        elif cmd.isdigit():
            idx = int(cmd)
            found = [e for e in elements if e.index == idx]
            if found:
                _show_element_detail(found[0])
            else:
                print(f"  No element at index {idx}.")

        else:
            print("  Unknown command. Type 'quit' to exit.")


if __name__ == '__main__':
    main()
