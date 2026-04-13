"""Example test script showing both automation styles.

This file demonstrates the two ways to reference elements:
  1. AutomationId-based (stable for real tests)
  2. Index-based (quick prototyping)

Replace the window titles and element references with your actual application.
"""

from automation import *

# =============================================================================
# Style 1: AutomationId-based (recommended for stable tests)
# =============================================================================
# Use the inspector (python inspector.py) to discover AutomationIds.
# IDs are stable across app restarts — same UI tree = same IDs.

focus_window('My Application')
ids = scan_ids()                           # One scan → dict of {auto_id: Element}

click(ids['0.0.0.5'])                      # Save button — instant lookup
wait(1)
type_text(ids['0.0.1.2'], 'admin')         # Username field
type_text(ids['0.0.1.3'], 'secret')        # Password field
click(ids['0.0.2.0'])                      # Submit button
wait(2)

# New window appeared (e.g., dashboard) — rescan to get fresh IDs
focus_window('Dashboard')
ids = scan_ids()

# Color checking — useful when status is visual (no text property)
color = get_color(ids['0.1.0.3'])          # Status icon
if color_matches(color, '#FF0000'):
    print('Status is RED — retrying...')
    click(ids['0.1.0.8'])                  # Retry button
elif color_matches(color, '#00FF00'):
    print('Status is GREEN — success!')

screenshot('result.png')


# =============================================================================
# Style 2: Index-based (for prototyping / one-off scripts)
# =============================================================================
# Use scan() to get a numbered list, then reference by index.
# Indices may change if the UI changes, so this is best for quick experiments.

focus_window('Calculator')
items = scan()                             # Returns list of all elements
print_items(items)                         # Print full list to see indices
print_items(items, filter='Button')        # Print only buttons

click(items[5])                            # Click element at index 5
wait(0.5)
click(items[7])
wait(1)

# Direct coordinate click (window-relative)
click_at(450, 320)

screenshot('calc_result.png')


# =============================================================================
# Modal dialog handling
# =============================================================================
# When a click opens a dialog, use wait_for_window() to wait for it,
# then scan the dialog's elements.

focus_window('Notepad')
items = scan()
click(items[3])                            # File menu
wait(0.5)
click(items[8])                            # Save As...

wait_for_window('Save As', timeout=5)      # Wait for dialog to appear
items = scan()                             # Scan the dialog
type_text(items[4], 'myfile.txt')          # Filename field
click(items[12])                           # Save button

# Dialog closes — switch back
wait(1)
focus_window('Notepad')
items = scan()
