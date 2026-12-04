"""Calculator arithmetic and state, independent of the graphical interface."""

from decimal import Context, Decimal, Inexact, InvalidOperation, localcontext

INPUT_LIMIT = 24  # Characters, including a decimal point.
DIVISION_PRECISION = 28  # Significant digits, rounded half-even.
RESULT_LIMIT = 1000  # Maximum characters in a fixed-point result.
TAPE_LIMIT = 500
NOTE_LIMIT = 500

KEY_ALIASES = {"Return": "=", "KP_Enter": "=", "Escape": "C", "BackSpace": "delete"}
CHAR_ALIASES = {"*": "×", "/": "÷", "-": "−", "c": "C", "C": "C"}


def keyboard_key(keysym, char):
    """Translate supported keyboard events into calculator keys."""
    key = KEY_ALIASES.get(keysym, char)
    key = CHAR_ALIASES.get(key, key)
    return key if key in tuple("0123456789.+−×÷=C") + ("delete",) else None


def calculate_with_rounding(left, operator, right):
    """Return (fixed-point result, inexact flag); finite arithmetic is exact.

    Division is rounded to DIVISION_PRECISION significant digits. Results that
    would exceed RESULT_LIMIT characters are rejected rather than truncated.
    """
    if not isinstance(left, str) or not isinstance(right, str) or max(len(left), len(right)) > RESULT_LIMIT:
        raise ValueError("Operand is too long or invalid")
    a, b = Decimal(left), Decimal(right)
    if not a.is_finite() or not b.is_finite():
        raise ValueError("Only finite numbers are supported")
    with localcontext(Context()) as context:
        # Don't inherit rounding or exponent limits from a caller's context.
        context.rounding = "ROUND_HALF_EVEN"
        if operator in ("+", "−"):
            precision = max(a.adjusted(), b.adjusted()) - min(a.as_tuple().exponent, b.as_tuple().exponent) + 2
        elif operator == "×":
            precision = len(a.as_tuple().digits) + len(b.as_tuple().digits)
        elif operator == "÷":
            if b == 0:
                raise ValueError("Cannot divide by zero")
            precision = DIVISION_PRECISION
        else:
            raise ValueError("Unknown operator")
        # Bound memory usage before asking Decimal to create a large result.
        if precision > RESULT_LIMIT + 1:
            raise ValueError("Result is too long")
        context.prec = max(1, precision)
        if operator == "+":
            result = a + b
        elif operator == "−":
            result = a - b
        elif operator == "×":
            result = a * b
        else:
            result = a / b
        rounded = context.flags[Inexact]

    digits = len(result.as_tuple().digits)
    exponent = result.as_tuple().exponent
    # Estimate the length before expanding an exponent with fixed-point format.
    length = max(digits + exponent, 1) + (max(-exponent, 0) + 1 if exponent < 0 else 0)
    if length + int(result.is_signed()) > RESULT_LIMIT:
        raise ValueError("Result is too long")
    text = format(result, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return ("0" if result.is_zero() else text), rounded


def calculate(left, operator, right):
    """Return the stored result as a string (see calculate_with_rounding)."""
    return calculate_with_rounding(left, operator, right)[0]


def make_tape_entry(left, operator, right, note="", left_approximate=False, right_approximate=False):
    """Recalculate a self-contained tape entry and preserve approximation provenance."""
    if not isinstance(note, str) or len(note) > NOTE_LIMIT:
        raise ValueError(f"Note must be at most {NOTE_LIMIT} characters")
    if type(left_approximate) is not bool or type(right_approximate) is not bool:
        raise ValueError("Invalid approximation flag")
    result, rounded = calculate_with_rounding(left, operator, right)
    return {"left": left, "operator": operator, "right": right, "result": result,
            "note": note, "left_approximate": left_approximate,
            "right_approximate": right_approximate, "rounded": rounded,
            "approximate": rounded or left_approximate or right_approximate}


class CalculatorModel:
    """State machine shared by mouse and keyboard input."""

    def __init__(self):
        self.tape = []
        self.reset()

    def reset(self):
        self.value = "0"
        self.left = self.operator = None
        self.fresh = True
        self.error = False
        self.history = "Ready to calculate"
        self.notice = ""
        self.approximate = False
        self.left_approximate = False

    def use_result(self, index):
        """Use a tape result as the current or pending right operand."""
        entry = self.tape[index]
        if self.error:
            self.reset()
        self.value = entry["result"]
        self.approximate = entry["approximate"]
        self.fresh = not bool(self.operator)
        self.notice = "Tape result loaded"

    def edit_entry(self, index, left, operator, right, note):
        old = self.tape[index]
        entry = make_tape_entry(
            left, operator, right, note,
            old["left_approximate"] if left == old["left"] else False,
            old["right_approximate"] if right == old["right"] else False,
        )
        self.tape[index] = entry

    def complete_operation(self):
        if len(self.tape) >= TAPE_LIMIT:
            raise ValueError("Tape is full; save and clear it")
        entry = make_tape_entry(self.left, self.operator, self.value,
                                left_approximate=self.left_approximate,
                                right_approximate=self.approximate)
        self.tape.append(entry)
        self.value = entry["result"]
        self.approximate = entry["approximate"]

    def press(self, key):
        if key == "C":
            self.reset()
            return
        if self.error:
            self.reset()
        self.notice = ""
        try:
            if len(key) == 1 and key in "0123456789.":
                if self.fresh:
                    self.value = "0"
                    self.fresh = False
                    self.approximate = False
                if key == "." and "." in self.value:
                    return
                candidate = (key if key != "." and self.value == "0"
                             else self.value + key)
                if len(candidate) > INPUT_LIMIT:
                    self.notice = f"Input limited to {INPUT_LIMIT} characters"
                else:
                    self.value = candidate
            elif key == "delete":
                if not self.fresh:
                    self.value = self.value[:-1]
                    if self.value in ("", "-"):
                        self.value = "0"
            elif key in ("+", "−", "×", "÷"):
                if self.operator and not self.fresh:
                    self.complete_operation()
                self.left, self.operator, self.fresh = self.value, key, True
                self.left_approximate = self.approximate
                self.history = f"{self.left} {key}"
            elif key == "=" and self.operator and not self.fresh:
                self.history = f"{self.left} {self.operator} {self.value} ="
                self.complete_operation()
                self.left, self.operator, self.fresh = None, None, True
        except (ValueError, InvalidOperation, ArithmeticError) as error:
            self.history = str(error) if isinstance(error, ValueError) else "Unable to calculate"
            self.value, self.error = "Error", True
            self.approximate = False
