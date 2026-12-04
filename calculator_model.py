"""Calculator arithmetic and state, independent of the graphical interface."""

from decimal import Context, Decimal, InvalidOperation, localcontext

INPUT_LIMIT = 24  # Characters, including a decimal point.
DIVISION_PRECISION = 28  # Significant digits, rounded half-even.
RESULT_LIMIT = 1000  # Maximum characters in a fixed-point result.

KEY_ALIASES = {"Return": "=", "KP_Enter": "=", "Escape": "C", "BackSpace": "delete"}
CHAR_ALIASES = {"*": "×", "/": "÷", "-": "−", "c": "C", "C": "C"}


def keyboard_key(keysym, char):
    """Translate supported keyboard events into calculator keys."""
    key = KEY_ALIASES.get(keysym, char)
    key = CHAR_ALIASES.get(key, key)
    return key if key in tuple("0123456789.+−×÷=C") + ("delete",) else None


def calculate(left, operator, right):
    """Return a fixed-point result; finite addition and multiplication are exact.

    Division is rounded to DIVISION_PRECISION significant digits. Results that
    would exceed RESULT_LIMIT characters are rejected rather than truncated.
    """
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

    digits = len(result.as_tuple().digits)
    exponent = result.as_tuple().exponent
    # Estimate the length before expanding an exponent with fixed-point format.
    length = max(digits + exponent, 1) + (max(-exponent, 0) + 1 if exponent < 0 else 0)
    if length + int(result.is_signed()) > RESULT_LIMIT:
        raise ValueError("Result is too long")
    text = format(result, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if result.is_zero() else text


class CalculatorModel:
    """State machine shared by mouse and keyboard input."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.value = "0"
        self.left = self.operator = None
        self.fresh = True
        self.error = False
        self.history = "Ready to calculate"
        self.notice = ""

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
                    self.value = self.value[:-1] or "0"
            elif key in ("+", "−", "×", "÷"):
                if self.operator and not self.fresh:
                    self.value = calculate(self.left, self.operator, self.value)
                self.left, self.operator, self.fresh = self.value, key, True
                self.history = f"{self.left} {key}"
            elif key == "=" and self.operator and not self.fresh:
                self.history = f"{self.left} {self.operator} {self.value} ="
                self.value = calculate(self.left, self.operator, self.value)
                self.left, self.operator, self.fresh = None, None, True
        except (ValueError, InvalidOperation, ArithmeticError) as error:
            self.history = str(error) if isinstance(error, ValueError) else "Unable to calculate"
            self.value, self.error = "Error", True
