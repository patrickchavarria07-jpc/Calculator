import unittest
from decimal import localcontext, ROUND_DOWN

from calculator_model import CalculatorModel, calculate, keyboard_key, INPUT_LIMIT


class ArithmeticTests(unittest.TestCase):
    def test_basic_operations(self):
        for a, op, b, expected in [
            ("0.1", "+", "0.2", "0.3"), ("1", "−", "2", "-1"),
            ("-2", "×", "3", "-6"), ("1", "÷", "8", "0.125"),
            ("1.00", "−", "1", "0"), ("-0", "×", "5", "0"),
        ]:
            with self.subTest(a=a, op=op, b=b):
                self.assertEqual(calculate(a, op, b), expected)

    def test_exact_addition_and_multiplication_above_28_digits(self):
        n = "999999999999999999999999"
        self.assertEqual(calculate(n, "+", "0.00001"), n + ".00001")
        self.assertEqual(calculate(n, "×", n), str(int(n) ** 2))

    def test_division_precision_is_explicit_and_independent_of_caller(self):
        with localcontext() as context:
            context.prec = 2
            context.rounding = ROUND_DOWN
            context.Emax = 9
            context.Emin = -9
            self.assertEqual(calculate("1", "÷", "3"), "0." + "3" * 28)
            self.assertEqual(calculate("123456789012", "+", "1"), "123456789013")

    def test_invalid_operations(self):
        for a, op, b in [("1", "÷", "0"), ("1", "?", "2"), ("NaN", "+", "1")]:
            with self.subTest(a=a, op=op, b=b), self.assertRaises(ValueError):
                calculate(a, op, b)

    def test_excessive_result_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "too long"):
            calculate("1e1000", "×", "10")
        with self.assertRaisesRegex(ValueError, "too long"):
            calculate("1e1001", "+", "1")


class ModelTests(unittest.TestCase):
    def setUp(self):
        self.model = CalculatorModel()

    def press(self, *keys):
        for key in keys:
            self.model.press(key)

    def test_chain_and_operator_replacement(self):
        self.press("2", "+", "×", "3", "+", "4", "=")
        self.assertEqual(self.model.value, "10")
        self.assertEqual(self.model.history, "6 + 4 =")
        self.assertIsNone(self.model.operator)

    def test_exact_value_is_not_rounded_for_display(self):
        self.press("1", "÷", "3", "=", "×", "3", "=")
        self.assertEqual(self.model.value, "0." + "9" * 28)
        self.press("−", "1", "=")
        self.assertEqual(self.model.value, "-0." + "0" * 27 + "1")

    def test_error_recovery_and_clear(self):
        self.press("9", "÷", "0", "=")
        self.assertEqual(self.model.value, "Error")
        self.assertEqual(self.model.history, "Cannot divide by zero")
        self.press("7")
        self.assertEqual(self.model.value, "7")
        self.assertFalse(self.model.error)
        self.press("+", "2", "C")
        self.assertEqual((self.model.value, self.model.history), ("0", "Ready to calculate"))
        self.assertIsNone(self.model.operator)

    def test_decimal_and_backspace(self):
        self.press(".", "1", ".", "2", "delete")
        self.assertEqual(self.model.value, "0.1")
        self.press("delete", "delete", "delete")
        self.assertEqual(self.model.value, "0")

    def test_input_limit_includes_decimal_point_and_reports_rejection(self):
        self.press(*("1" * INPUT_LIMIT))
        self.press(".")
        self.assertEqual(self.model.value, "1" * INPUT_LIMIT)
        self.assertIn(str(INPUT_LIMIT), self.model.notice)
        self.press("delete", ".")
        self.assertEqual(len(self.model.value), INPUT_LIMIT)
        self.assertTrue(self.model.value.endswith("."))
        self.assertEqual(self.model.notice, "")
        self.press("2")
        self.assertIn(str(INPUT_LIMIT), self.model.notice)

    def test_fresh_input_after_result(self):
        self.press("2", "+", "3", "=", "9")
        self.assertEqual(self.model.value, "9")


class KeyboardTests(unittest.TestCase):
    def test_aliases_and_unknown_keys(self):
        for keysym, char, expected in [
            ("Return", "\r", "="), ("KP_Enter", "\r", "="),
            ("Escape", "\x1b", "C"), ("BackSpace", "\x08", "delete"),
            ("asterisk", "*", "×"), ("slash", "/", "÷"),
            ("minus", "-", "−"), ("c", "c", "C"),
            ("1", "1", "1"), ("F1", "", None),
        ]:
            with self.subTest(keysym=keysym):
                self.assertEqual(keyboard_key(keysym, char), expected)


if __name__ == "__main__":
    unittest.main()
