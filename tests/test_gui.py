"""GUI integration tests; skipped when Tk or a graphical display is absent."""

import os
import tempfile
import unittest
from unittest.mock import patch

try:
    import tkinter as tk
except ImportError:
    tk = None

if tk is not None:
    import calculator


@unittest.skipIf(tk is None, "Tkinter is not installed")
class GuiTests(unittest.TestCase):
    def setUp(self):
        try:
            self.app = calculator.Calculator()
        except tk.TclError as error:
            self.skipTest(f"GUI display unavailable: {error}")
        self.app.update()
        self.addCleanup(lambda: self.app.destroy() if self.app.winfo_exists() else None)

    def test_record_reuse_and_precision_label(self):
        for key in ("1", "÷", "3", "="):
            self.app.press(key)
        self.assertEqual(self.app.tape_list.size(), 1)
        self.assertIn("≈", self.app.precision.get())
        self.assertIn("≈", self.app.tape_list.get(0))
        self.app.press("C")
        self.app.tape_list.selection_set(0)
        self.app.use_selected()
        self.assertTrue(self.app.model.approximate)
        self.assertEqual(self.app.display.get(), "0." + "3" * 28)

    def test_timeline_navigation_and_collapse(self):
        self.assertIn("YOUR TAPE IS EMPTY", self.app.tape_list.text.get("1.0", "end"))
        for key in ("1", "+", "2", "×", "3", "="):
            self.app.press(key)
        self.assertEqual(self.app.tape_list.size(), 2)
        self.assertEqual(self.app.tape_count.get(), "2 STEPS")
        self.assertEqual(self.app.tape_list.curselection(), (1,))
        self.app.tape_list._navigate(-1)
        self.assertEqual(self.app.tape_list.curselection(), (0,))
        self.app.tape_list._reuse_keyboard(None)
        self.assertEqual(self.app.model.value, "3")
        self.app.toggle_tape()
        self.app.update()
        self.assertFalse(self.app.tape_panel.winfo_ismapped())
        self.assertIn("Show tape", self.app.toggle_button.cget("text"))
        self.app.toggle_tape()
        self.app.update()
        self.assertTrue(self.app.tape_panel.winfo_ismapped())
        self.assertEqual(self.app.tape_list.size(), 2)

    def test_delete_button_and_full_values(self):
        for key in ("1", "2", "3"):
            self.app.press(key)

        def descendants(widget):
            for child in widget.winfo_children():
                yield child
                yield from descendants(child)

        delete = next(w for w in descendants(self.app)
                      if isinstance(w, tk.Button) and w.cget("text") == "⌫")
        delete.invoke()
        self.assertEqual(self.app.model.value, "12")
        for key in ("÷", "7", "="):
            self.app.press(key)
        self.assertIn(self.app.model.value, self.app.tape_list.get(0))
        self.assertIn("≈", self.app.tape_list.get(0))
        self.assertTrue(self.app.tape_list.text.cget("xscrollcommand"))

    def test_edit_dialog_and_save_open(self):
        for key in ("1", "+", "2", "="):
            self.app.press(key)
        self.app.edit_selected()
        dialog = next(w for w in self.app.winfo_children() if isinstance(w, tk.Toplevel))
        inputs = [w for w in dialog.winfo_children() if isinstance(w, tk.Entry)]
        inputs[0].delete(0, tk.END)
        inputs[0].insert(0, "5")
        inputs[-1].insert(0, "coffee")
        next(w for w in dialog.winfo_children() if isinstance(w, tk.Button)).invoke()
        self.assertEqual(self.app.model.tape[0]["result"], "7")
        self.assertIn("coffee", self.app.tape_list.get(0))
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "session.json")
            with patch("calculator.filedialog.asksaveasfilename", return_value=path):
                self.app.save()
            self.app.model.tape.clear()
            with patch("calculator.filedialog.askopenfilename", return_value=path), \
                 patch("calculator.messagebox.askyesno", return_value=True):
                self.app.open_tape()
            self.assertEqual(self.app.model.tape[0]["note"], "coffee")
            self.assertEqual(self.app.model.tape[0]["result"], "7")


if __name__ == "__main__":
    unittest.main()
