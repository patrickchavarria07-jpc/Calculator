# Midnight Ledger

A private, offline desktop calculator with an editable Time Machine tape and
clear rounding indicators. It supports addition, subtraction, multiplication,
division, chained calculations, and keyboard input. Built with Python and
Tkinter; no third-party Python packages are required.

## Run

Install Python 3 with Tkinter. Check your installation with:

```sh
python3 -m tkinter
```

This should open a small Tk window. On Windows, use `py -3 -m tkinter` instead.
Some Linux distributions package Tkinter separately (for example, `python3-tk`
on Debian/Ubuntu); install the package matching your Python installation if the
check fails. A graphical desktop session is required to run the app.

- **Windows:** double-click `Run Calculator.bat`, or run `py -3 calculator.py`.
  The launcher tries `py -3` first, then `python` if it is Python 3.
- **macOS and Linux:** run `python3 calculator.py` from this directory. On
  macOS, use a Python distribution that includes Tkinter.

## Use

Click the buttons, or type digits, the decimal point, and `+`, `-`, `*`, `/`.
Enter evaluates, Escape or `C` clears, and Backspace deletes the last entered
character. Operations are evaluated sequentially as entered, not by operator
precedence. Select a different operator before entering the next operand to
replace it.

Entry is limited to 24 characters, including the decimal point. The app shows
an indication if another character cannot be entered. The display preserves
all digits of the stored value; use its horizontal scrollbar to inspect a
value that does not fit. It starts at the right while entering a number and at
the left after a result.

### Time Machine

Each completed operation, including intermediate operations in a chain, appears
on the tape. Select an entry and choose **Use result** (or double-click it) to
bring its result back into the calculator. The tape is also keyboard-accessible:
Tab to the journal, use Up and Down to select a step, and press Enter to reuse
it. Use **Hide tape** to focus on the calculator or make the window narrower,
and **Show tape** to bring it back. If an operator is pending, the result is
used as its second operand. Choose **Edit / note** to change an entry’s
operands, operator, or note; this recalculates **only that entry**. Later entries
are independent snapshots and do not change. Remove deletes the selected entry.
The calculator’s `C` button clears its current calculation, not the tape.

Use **Save** to write the tape to a local JSON file and **Open** to replace the
current tape from a file. Opening also resets the current calculation. The tape
is not autosaved; save before closing or clearing it. The file contains tape
entries and notes, not an unfinished calculation. Files are validated and
results recalculated on load. The app does not send your calculations anywhere.
A tape holds up to 500 entries; save and clear it to continue when it is full.
Notes can be up to 500 characters.

### Honest precision

Addition, subtraction and multiplication are exact for supported results.
Division is rounded to **28 significant digits**, using round-half-even. The
calculator and tape show **≈** when the operation was inexact or uses a value
that was already approximate. This indication follows results through chained
operations and tape reuse. An exact division such as `1 ÷ 8` is not marked.
Later operations use the stored decimal, so a rounded division such as `1 ÷ 3`
is not exactly one third. Editing an operand replaces it with a new, exact
user-entered value; unchanged operands retain their approximation status.

To limit resource usage, calculations requiring more than about 1,000 digits of
precision or more than 1,000 characters in a fixed-point result are rejected instead of silently truncating. Press a number or `C` to
recover from an error.

## Development and tests

Run the headless arithmetic, state-machine and keyboard mapping tests with:

```sh
python3 -m unittest discover -s tests -v
```

On Windows, replace `python3` with `py -3`. The model and persistence tests run
without Tkinter or a display; GUI integration tests are skipped if either is
unavailable. CI runs the GUI tests under Xvfb. The Windows launcher should also
be checked manually on Windows. `calculator_model.py` contains the calculation,
state-machine and tape logic; `tape_session.py` handles local files;
`calculator.py` is the Tk interface.
