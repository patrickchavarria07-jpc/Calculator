import json
import os
import tempfile
import unittest
from unittest.mock import patch

from calculator_model import (
    CalculatorModel, NOTE_LIMIT, TAPE_LIMIT, calculate_with_rounding, make_tape_entry,
)
from tape_session import load_tape, save_tape


class RoundingTests(unittest.TestCase):
    def test_inexact_division_and_exact_operations(self):
        self.assertEqual(calculate_with_rounding("1", "÷", "8"), ("0.125", False))
        self.assertEqual(calculate_with_rounding("1", "÷", "3"), ("0." + "3" * 28, True))
        self.assertEqual(calculate_with_rounding("123456789012345678901234567890", "÷", "1"),
                         ("123456789012345678901234567900", True))
        self.assertFalse(calculate_with_rounding("0.1", "+", "0.2")[1])
        # Rounded digits that are all zero do not change the value.
        self.assertFalse(calculate_with_rounding("100000000000000000000000000000", "÷", "1")[1])


class TimeMachineTests(unittest.TestCase):
    def setUp(self):
        self.model = CalculatorModel()

    def press(self, *keys):
        for key in keys:
            self.model.press(key)

    def test_records_equals_and_chained_operations(self):
        self.press("2", "+", "3", "×", "4", "=")
        self.assertEqual([(x["left"], x["operator"], x["right"], x["result"]) for x in self.model.tape],
                         [("2", "+", "3", "5"), ("5", "×", "4", "20")])
        self.press("C")
        self.assertEqual(len(self.model.tape), 2)

    def test_approximation_propagates_across_chain_and_reuse(self):
        self.press("1", "÷", "3", "×", "3", "=")
        first, second = self.model.tape
        self.assertTrue(first["rounded"])
        self.assertFalse(second["rounded"])
        self.assertTrue(second["approximate"])
        self.assertTrue(self.model.approximate)
        self.press("C", "2", "+")
        self.model.use_result(0)
        self.assertFalse(self.model.fresh)
        self.press("=")
        self.assertTrue(self.model.tape[-1]["right_approximate"])
        self.assertTrue(self.model.tape[-1]["approximate"])
        self.press("C")
        self.model.use_result(0)
        self.press("×", "3", "=")
        self.assertTrue(self.model.tape[-1]["left_approximate"])

    def test_typing_a_new_value_resets_approximation(self):
        self.press("1", "÷", "3", "=", "2")
        self.assertFalse(self.model.approximate)
        self.press("+", "1", "=")
        self.assertFalse(self.model.tape[-1]["approximate"])

    def test_edit_is_independent_and_preserves_unchanged_provenance(self):
        self.press("1", "÷", "3", "×", "3", "=")
        before = self.model.tape[1].copy()
        self.model.edit_entry(0, "1", "÷", "8", "lunch")
        self.assertEqual(self.model.tape[0]["result"], "0.125")
        self.assertFalse(self.model.tape[0]["approximate"])
        self.assertEqual(self.model.tape[0]["note"], "lunch")
        self.assertEqual(self.model.tape[1], before)
        self.model.edit_entry(1, before["left"], "+", "3", "changed operator")
        self.assertTrue(self.model.tape[1]["approximate"])
        self.model.edit_entry(1, "2", "+", "3", "")
        self.assertFalse(self.model.tape[1]["approximate"])
        self.assertEqual(self.model.tape[1]["result"], "5")

    def test_failed_edit_and_failed_calculation_do_not_add_or_change_entries(self):
        self.press("1", "+", "1", "=")
        original = self.model.tape[0].copy()
        with self.assertRaises(ValueError):
            self.model.edit_entry(0, "1", "÷", "0", "bad")
        self.assertEqual(self.model.tape, [original])
        with self.assertRaises(ValueError):
            self.model.edit_entry(0, "1", "+", "2", "x" * (NOTE_LIMIT + 1))
        self.press("C", "1", "÷", "0", "=")
        self.assertEqual(self.model.tape, [original])
        self.assertTrue(self.model.error)

    def test_tape_limit_is_explicit(self):
        self.model.tape = [make_tape_entry("1", "+", "1")] * TAPE_LIMIT
        self.press("1", "+", "1", "=")
        self.assertEqual(len(self.model.tape), TAPE_LIMIT)
        self.assertEqual(self.model.history, "Tape is full; save and clear it")


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = os.path.join(self.directory.name, "tape.json")

    def write(self, contents):
        with open(self.path, "wb") as file:
            file.write(contents)

    def test_round_trip_recalculates_and_preserves_notes_and_provenance(self):
        entries = [make_tape_entry("1", "÷", "3", "Café"),
                   make_tape_entry("0.333", "×", "3", "reuse", True, False)]
        save_tape(self.path, entries)
        self.assertEqual(load_tape(self.path), entries)
        with open(self.path, encoding="utf-8") as file:
            payload = json.load(file)
        self.assertNotIn("result", payload["entries"][0])

    def test_invalid_files_rejected(self):
        samples = [b"not json", b'{}', b'{"version":2,"entries":[]}',
                   b'{"version":1,"entries":[{}]}', b'\xff', b'[' * 2000]
        for sample in samples:
            with self.subTest(sample=sample[:30]):
                self.write(sample)
                with self.assertRaises(ValueError):
                    load_tape(self.path)
        bad = make_tape_entry("1", "+", "2")
        bad["left_approximate"] = "false"
        with self.assertRaises(ValueError):
            save_tape(self.path, [bad])

    def test_oversized_and_too_many_entries_rejected(self):
        with patch("tape_session.MAX_FILE_SIZE", 5):
            self.write(b"123456")
            with self.assertRaises(ValueError):
                load_tape(self.path)
        with self.assertRaises(ValueError):
            save_tape(self.path, [make_tape_entry("1", "+", "1")] * (TAPE_LIMIT + 1))

    def test_failed_atomic_save_preserves_previous_file(self):
        self.write(b"old data")
        with patch("tape_session.os.replace", side_effect=OSError("failure")):
            with self.assertRaises(OSError):
                save_tape(self.path, [make_tape_entry("1", "+", "2")])
        with open(self.path, "rb") as file:
            self.assertEqual(file.read(), b"old data")
        self.assertEqual(os.listdir(self.directory.name), ["tape.json"])


class ReusedNegativeTests(unittest.TestCase):
    def test_backspace_on_negative_reused_operand_remains_valid(self):
        model = CalculatorModel()
        for key in ["1", "−", "2", "=", "+"]:
            model.press(key)
        model.use_result(0)
        model.press("delete")
        self.assertEqual(model.value, "0")
        model.press("=")
        self.assertEqual(model.value, "-1")


if __name__ == "__main__":
    unittest.main()
