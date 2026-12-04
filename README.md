# Calculator

A desktop calculator built with Python and Tkinter. It supports addition,
subtraction, multiplication, division, chained calculations, and keyboard input.
No third-party Python packages are required.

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

Addition, subtraction and multiplication are exact for supported results.
Division is rounded to **28 significant digits**, using round-half-even. Later
operations use that stored result, so a rounded division such as `1 ÷ 3` is not
exactly one third. To limit resource usage, calculations requiring more than
about 1,000 digits of precision or more than 1,000 characters in a fixed-point
result are rejected instead of silently truncating. Press a number or `C` to
recover from an error.

## Development and tests

Run the headless arithmetic, state-machine and keyboard mapping tests with:

```sh
python3 -m unittest discover -s tests -v
```

On Windows, replace `python3` with `py -3`. Tests do not require Tkinter or a
display; GUI behavior and the Windows launcher should also be checked manually
on their target platforms. `calculator_model.py` contains the calculation and
state logic; `calculator.py` is the Tk interface.
