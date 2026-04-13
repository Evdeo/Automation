"""Action recorder — record mouse/keyboard actions and generate a Python test script.

Usage: python recorder.py -o my_test.py

Records clicks and keyboard input, detects window changes, and outputs a
replayable script using the automation framework.
"""

import argparse
import sys
import time
import threading

import pyautogui
from pynput import mouse, keyboard
from pywinauto import Desktop

from automation.windows import focus_window, _get_window_position, get_current_window
from automation.scanner import scan


def _get_foreground_title():
    """Get the title of the currently focused window."""
    try:
        desktop = Desktop(backend='uia')
        for win in desktop.windows():
            try:
                if win.has_keyboard_focus() or win.is_active():
                    return win.window_text()
            except Exception:
                continue
        # Fallback: try to find the foreground window via top_window
        wins = desktop.windows()
        if wins:
            return wins[0].window_text()
    except Exception:
        pass
    return ''


def _find_element_at(elements, rel_x, rel_y):
    """Find the element that contains the given window-relative point.

    First tries to find an element whose bounding rect contains the point.
    Falls back to nearest center if no containing element is found.
    """
    # Try containment first
    for el in elements:
        ex, ey, ew, eh = el.rect
        if ex <= rel_x <= ex + ew and ey <= rel_y <= ey + eh:
            # Prefer smaller (more specific) elements, so keep searching
            pass

    # Find the smallest containing element (most specific)
    best = None
    best_area = float('inf')
    for el in elements:
        ex, ey, ew, eh = el.rect
        if ex <= rel_x <= ex + ew and ey <= rel_y <= ey + eh:
            area = ew * eh
            if area < best_area:
                best_area = area
                best = el

    if best:
        return best

    # Fallback: nearest center within threshold
    threshold = 50
    best_dist = float('inf')
    nearest = None
    for el in elements:
        cx = el.rect[0] + el.rect[2] // 2
        cy = el.rect[1] + el.rect[3] // 2
        dist = ((cx - rel_x) ** 2 + (cy - rel_y) ** 2) ** 0.5
        if dist < best_dist:
            best_dist = dist
            nearest = el
    if best_dist <= threshold:
        return nearest
    return None


def _element_comment(el):
    """Generate a comment string for an element."""
    name_part = f' "{el.name}"' if el.name else ''
    return f'{el.control_type}{name_part} at ({el.rect[0]}, {el.rect[1]}) size {el.rect[2]}x{el.rect[3]}'


class Recorder:
    def __init__(self):
        self.lines = []          # Generated script lines
        self.elements = []       # Current scan list
        self.current_title = ''  # Current window title
        self.last_action_time = None
        self.typing_target = None     # Element we're typing into
        self.typing_buffer = ''       # Accumulated keystrokes
        self.recording = True
        self.lock = threading.Lock()

    def _flush_typing(self):
        """Flush accumulated typing buffer into a type_text() line."""
        if self.typing_target and self.typing_buffer:
            comment = _element_comment(self.typing_target)
            escaped = self.typing_buffer.replace("'", "\\'")
            self.lines.append(
                f"type_text(items[{self.typing_target.index}], '{escaped}')  "
                f"# {comment}"
            )
            self.typing_buffer = ''
            self.typing_target = None

    def _add_wait(self):
        """Add a wait() if there's been a significant gap since last action."""
        if self.last_action_time is not None:
            gap = time.time() - self.last_action_time
            if gap > 1.0:
                rounded = round(gap)
                self.lines.append(f"wait({rounded})")
        self.last_action_time = time.time()

    def _check_window_change(self):
        """Check if the foreground window changed; if so, add focus + rescan."""
        title = _get_foreground_title()
        if title and title != self.current_title:
            self._flush_typing()
            self.current_title = title
            self.lines.append(f"\n# Window changed")
            escaped_title = title.replace("'", "\\'")
            self.lines.append(f"focus_window('{escaped_title}')")
            self.lines.append("items = scan()")
            try:
                focus_window(title)
                self.elements = scan()
            except Exception as e:
                self.lines.append(f"# Warning: could not scan window: {e}")
                self.elements = []

    def on_click(self, x, y, button, pressed):
        """Handle mouse click events."""
        if not pressed or not self.recording:
            return
        if button != mouse.Button.left:
            return

        with self.lock:
            self._flush_typing()
            self._check_window_change()
            self._add_wait()

            # Convert screen coords to window-relative
            try:
                win_x, win_y = _get_window_position()
            except Exception:
                self.lines.append(f"click_at({x}, {y})  # raw screen coords — no window focused")
                return

            rel_x = x - win_x
            rel_y = y - win_y

            # Find the clicked element
            el = _find_element_at(self.elements, rel_x, rel_y)

            if el is None:
                # UI may have changed — rescan
                try:
                    self.elements = scan()
                    self.lines.append("items = scan()  # UI changed, re-scanned")
                    el = _find_element_at(self.elements, rel_x, rel_y)
                except Exception:
                    pass

            if el:
                comment = _element_comment(el)
                self.lines.append(f"click(items[{el.index}])  # {comment}")
                # If it's a text field, start capturing typing
                if el.control_type in ('Edit', 'ComboBox', 'Document'):
                    self.typing_target = el
                    self.typing_buffer = ''
            else:
                self.lines.append(f"click_at({rel_x}, {rel_y})  # no matching element found")

    def on_key_press(self, key):
        """Handle keyboard events."""
        if not self.recording:
            return

        with self.lock:
            # Escape stops recording
            if key == keyboard.Key.esc:
                self.recording = False
                return False  # Stop listener

            # If we're typing into a text field, accumulate characters
            if self.typing_target:
                try:
                    char = key.char
                    if char:
                        self.typing_buffer += char
                        return
                except AttributeError:
                    pass

                # Special keys while typing — flush buffer first
                if key == keyboard.Key.enter:
                    self._flush_typing()
                    self._add_wait()
                    self.lines.append("press_key('enter')")
                elif key == keyboard.Key.tab:
                    self._flush_typing()
                    self._add_wait()
                    self.lines.append("press_key('tab')")
                elif key == keyboard.Key.backspace:
                    if self.typing_buffer:
                        self.typing_buffer = self.typing_buffer[:-1]
                    else:
                        self.lines.append("press_key('backspace')")
                return

            # Not typing — record special keys
            self._add_wait()
            key_name = None
            if hasattr(key, 'char') and key.char:
                key_name = key.char
            else:
                key_map = {
                    keyboard.Key.enter: 'enter',
                    keyboard.Key.tab: 'tab',
                    keyboard.Key.space: 'space',
                    keyboard.Key.backspace: 'backspace',
                    keyboard.Key.delete: 'delete',
                    keyboard.Key.up: 'up',
                    keyboard.Key.down: 'down',
                    keyboard.Key.left: 'left',
                    keyboard.Key.right: 'right',
                    keyboard.Key.home: 'home',
                    keyboard.Key.end: 'end',
                    keyboard.Key.page_up: 'pageup',
                    keyboard.Key.page_down: 'pagedown',
                }
                key_name = key_map.get(key)

            if key_name:
                self.lines.append(f"press_key('{key_name}')")

    def generate_script(self):
        """Return the complete generated script as a string."""
        self._flush_typing()
        header = "from automation import *\n"
        escaped_title = self.current_title.replace("'", "\\'")
        header += f"\nfocus_window('{escaped_title}')\n"
        header += "items = scan()\n"
        body = '\n'.join(self.lines)
        return header + body + '\n'


def main():
    parser = argparse.ArgumentParser(description='Record UI actions into a test script.')
    parser.add_argument('-o', '--output', required=True, help='Output script filename')
    args = parser.parse_args()

    print("=== Action Recorder ===")
    title = input("Enter target window title (or part of it): ").strip()
    if not title:
        print("No title entered. Exiting.")
        sys.exit(1)

    try:
        focus_window(title)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

    recorder = Recorder()
    recorder.current_title = title

    print(f"\nScanning \"{title}\"...")
    recorder.elements = scan()
    print(f"Found {len(recorder.elements)} elements.")
    print("\nRecording started. Interact with the application.")
    print("Press Escape to stop recording and save the script.\n")

    # Start listeners
    mouse_listener = mouse.Listener(on_click=recorder.on_click)
    keyboard_listener = keyboard.Listener(on_press=recorder.on_key_press)

    mouse_listener.start()
    keyboard_listener.start()

    # Wait for recording to stop
    keyboard_listener.join()
    mouse_listener.stop()

    # Write script
    script = recorder.generate_script()
    with open(args.output, 'w') as f:
        f.write(script)

    print(f"\nScript saved to {args.output}")
    print(f"Run it with: python {args.output}")


if __name__ == '__main__':
    main()
