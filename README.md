# Automation

Physical-click automation framework for native Windows desktop applications. Scans all UI elements via Windows UI Automation, builds indexed lists with window-relative coordinates, and uses pyautogui for physical mouse clicks at element centers — identical to a human clicking.

Works on apps where buttons have no names, accessibility invoke is unreliable, or you need pixel color checks.

## Setup

```
pip install -r requirements.txt
```

Requires: `pywinauto`, `pyautogui`, `pynput`, `Pillow`

## Quick Start

### 1. Inspect an app's elements
```
python inspector.py
```
Enter a window title, browse the full element table, filter by type, search by name, or use Ctrl+I point mode to inspect elements under your cursor.

### 2. Record actions into a script
```
python recorder.py -o my_test.py
```
Click around in your app — the recorder captures every click and keystroke, detects window changes, and generates a replayable Python script. Press Escape to stop and save.

### 3. Run the generated script
```
python my_test.py
```

### 4. Write scripts manually
```python
from automation import *

# Focus a window and scan its elements
focus_window('My Application')
ids = scan_ids()                        # Dict keyed by AutomationId

click(ids['btnSave'])                   # Click by stable ID
type_text(ids['txtUsername'], 'admin')   # Click field, then type
wait(1)

# Or use index-based access
items = scan()                          # Numbered list of all elements
print_items(items, filter='Button')     # See only buttons
click(items[5])                         # Click element #5

# Check pixel colors (for visual-only status indicators)
color = get_color(ids['statusLight'])
if color_matches(color, '#00FF00'):
    print('Green — success')
```

## Two Referencing Modes

### Mode 1: AutomationId (recommended for stable tests)
```python
focus_window('My Application')
ids = scan_ids()              # {automation_id: Element}
click(ids['0.0.0.5'])         # Instant dict lookup
```
AutomationIds are stable across app restarts — same UI tree = same IDs. Use the inspector to discover them.

### Mode 2: Index-based (for prototyping)
```python
focus_window('My Application')
items = scan()                # Indexed list of all elements
print_items(items)            # See the full table
click(items[10])              # Click by index
```
Indices may shift if the UI changes. Re-scan after any UI change.

## Element Coordinates

Every element has a `rect` tuple: `(x, y, width, height)` — all relative to the window's top-left corner.

- **Position**: `(rect[0], rect[1])` — top-left of the element within the window
- **Size**: `rect[2] x rect[3]` — width and height in pixels
- **Center**: `rect[0] + rect[2] // 2`, `rect[1] + rect[3] // 2`

At click time, window-relative coords are converted to screen-absolute: `screen_x = window_left + rect[0] + rect[2] // 2`. This means scripts work regardless of where the window is positioned on screen.

## Modal Dialog Handling

When a click opens a modal dialog, use `wait_for_window()` to wait for it:

```python
click(items[8])                        # Opens a dialog
wait_for_window('Save As', timeout=5)  # Wait for dialog, then focus it
items = scan()                         # Scan dialog elements
type_text(items[4], 'myfile.txt')
click(items[12])                       # Close dialog

wait(1)
focus_window('My Application')         # Back to parent window
items = scan()
```

## All Functions

### Window Management

| Function | Description |
|----------|-------------|
| `focus_window(title)` | Find and focus a window by title (substring match, case-insensitive). Stores it as the active window for all subsequent operations. |
| `wait_for_window(title, timeout=10)` | Wait up to `timeout` seconds for a window to appear, then focus it. Polls every 0.5s. Raises `TimeoutError` if not found. |
| `list_windows()` | Print all visible top-level window titles. |

### Scanning

| Function | Description |
|----------|-------------|
| `scan(control_types=None)` | Scan the current window and return an indexed `list[Element]`. Each element has `index`, `control_type`, `name`, `automation_id`, `rect` (x, y, width, height), and `raw` (pywinauto wrapper). Optionally filter by `control_types` list, e.g. `scan(control_types=['Button', 'Edit'])`. |
| `scan_ids()` | Scan and return `dict[str, Element]` keyed by AutomationId. Skips elements without an ID. |
| `print_items(items, filter=None)` | Pretty-print elements as a table showing Index, Type, Name, Position, Size, AutomationId. Accepts a list or dict. Optional `filter` shows only matching control types. |

### Actions

| Function | Description |
|----------|-------------|
| `click(item)` | Physical click at the center of an element. Runs a spot-check first — if the element at those coordinates doesn't match the expected type, prints a warning but still clicks. |
| `click_at(x, y)` | Physical click at window-relative coordinates. No element needed. |
| `double_click(item)` | Physical double-click at element center. |
| `right_click(item)` | Physical right-click at element center. |
| `type_text(item, text)` | Click an element to focus it, then type `text` character by character. |
| `press_key(key)` | Press a keyboard key: `'enter'`, `'tab'`, `'escape'`, `'space'`, `'backspace'`, `'up'`, `'down'`, etc. |
| `wait(seconds)` | Wait N seconds. |
| `screenshot(filename)` | Save a full screenshot to file. |
| `get_text(item)` | Get text content of an element (tries `window_text()` then `get_value()`). |

### Colors

| Function | Description |
|----------|-------------|
| `get_color(item)` | Get the hex color (e.g. `'#FF0000'`) at the center pixel of an element. |
| `get_color_at(x, y)` | Get the hex color at a window-relative coordinate. |
| `color_matches(actual, expected, tolerance=30)` | Compare two hex colors. Returns `True` if each R, G, B channel differs by at most `tolerance`. |

### Element Properties

Each `Element` returned by `scan()` or `scan_ids()` has:

| Property | Type | Description |
|----------|------|-------------|
| `index` | `int` | Position in the scanned list |
| `control_type` | `str` | `'Button'`, `'Edit'`, `'Text'`, `'CheckBox'`, `'ComboBox'`, etc. |
| `name` | `str` | Display name (may be empty) |
| `automation_id` | `str` | Stable identifier (may be empty) |
| `rect` | `tuple` | `(x, y, width, height)` relative to window |
| `raw` | `object` | The pywinauto wrapper for advanced use |

## Tools

### Inspector (`python inspector.py`)

Interactive CLI for exploring app elements:

```
=== Element Inspector ===
Enter window title (or part of it): Calculator

Scanning "Calculator"...
Found 47 elements.

  Index | Type     | Name           | Position        | Size      | AutomationId
  ------|----------|----------------|-----------------|-----------|-------------
  0     | Window   | Calculator     | (0, 0)          | 800 x 600 | 
  1     | Button   | 7              | (50, 200)       | 40 x 40   | num7Button
  ...

Commands:
  [number]      - Show details for element at index
  filter [type] - Show only elements of a type (e.g., filter Button)
  search [text] - Search elements by name
  rescan        - Re-scan the window
  ids           - Show elements with AutomationIds
  point         - Ctrl+I to inspect element under cursor
  quit          - Exit
```

### Recorder (`python recorder.py -o test.py`)

Records your clicks and keystrokes into a Python script:

```python
from automation import *

focus_window('Calculator')
items = scan()
click(items[12])                  # Button "7" at (50, 200) size 40x40
wait(1)
click(items[15])                  # Button "+" at (170, 200) size 40x40
click(items[8])                   # Button "3" at (50, 280) size 40x40
click(items[20])                  # Button "=" at (170, 360) size 40x40
```

## File Structure

```
Automation/
├── requirements.txt              # Dependencies
├── .gitignore
├── inspector.py                  # Tool: browse and identify elements
├── recorder.py                   # Tool: record actions → generate script
├── automation/
│   ├── __init__.py               # Public API (from automation import *)
│   ├── scanner.py                # Scan window → element lists + verification
│   ├── actions.py                # click, type_text, press_key (physical input)
│   ├── windows.py                # Find/focus windows, coordinate conversion
│   └── colors.py                 # Pixel color reading and comparison
└── examples/
    └── example_test.py           # Example showing both API styles
```
