"""Midnight Ledger: an offline calculator with an editable calculation tape."""

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from calculator_model import CalculatorModel, keyboard_key
from tape_session import load_tape, save_tape

BG = "#10111b"
PANEL = "#191b2a"
SURFACE = "#222435"
SURFACE_HOVER = "#303247"
OPERATOR = "#303047"
ACCENT = "#ae9cff"
ACCENT_DARK = "#6954cb"
TEXT = "#f6f3ed"
MUTED = "#b0b0c0"
BORDER = "#393a50"


def button(parent, text, command, *, kind="secondary", font=None):
    """Make a flat, keyboard-focusable button with visible hover and focus states."""
    colors = {
        "secondary": (SURFACE, SURFACE_HOVER, TEXT),
        "operator": (OPERATOR, "#44435f", TEXT),
        "primary": (ACCENT_DARK, "#806ae1", "#ffffff"),
        "ghost": (PANEL, SURFACE_HOVER, MUTED),
    }
    normal, hover, foreground = colors[kind]
    widget = tk.Button(parent, text=text, command=command, bg=normal, fg=foreground,
                       activebackground=hover, activeforeground=TEXT, relief="flat", bd=0,
                       highlightthickness=1, highlightbackground=normal, highlightcolor=ACCENT,
                       cursor="hand2", takefocus=True, font=font or ("Segoe UI", 10, "bold"))
    widget.bind("<Enter>", lambda event: widget.configure(bg=hover))
    widget.bind("<Leave>", lambda event: widget.configure(bg=normal))
    return widget


class TapeView(tk.Frame):
    """Scrollable, keyboard-navigable timeline of complete, untruncated steps."""

    def __init__(self, parent, on_reuse):
        super().__init__(parent, bg=PANEL)
        self.on_reuse = on_reuse
        self.entries = []
        self.ranges = []
        self.selected = None
        self.text = tk.Text(self, bg=SURFACE, fg=TEXT, insertbackground=TEXT,
                            font=("Segoe UI", 10), wrap="none", relief="flat", bd=0,
                            padx=14, pady=12, spacing3=2, cursor="arrow", takefocus=True,
                            highlightthickness=1, highlightbackground=BORDER,
                            highlightcolor=ACCENT, exportselection=False)
        vertical = tk.Scrollbar(self, orient="vertical", command=self.text.yview)
        horizontal = tk.Scrollbar(self, orient="horizontal", command=self.text.xview)
        self.text.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        vertical.pack(side="right", fill="y")
        horizontal.pack(side="bottom", fill="x")
        self.text.pack(fill="both", expand=True)
        self.text.tag_configure("step", foreground=ACCENT, font=("Segoe UI", 9, "bold"), spacing1=8)
        self.text.tag_configure("expression", foreground=MUTED, font=("Segoe UI", 10))
        self.text.tag_configure("result", foreground=TEXT, font=("Segoe UI", 14, "bold"))
        self.text.tag_configure("approx", foreground=ACCENT, font=("Segoe UI", 10, "bold"))
        self.text.tag_configure("note", foreground=MUTED, font=("Segoe UI", 10, "italic"))
        self.text.tag_configure("empty", foreground=MUTED, font=("Segoe UI", 11))
        self.text.tag_configure("selected_step", background="#34314e")
        self.text.bind("<Button-1>", self._click)
        self.text.bind("<Double-Button-1>", self._double_click)
        self.text.bind("<Up>", lambda event: self._navigate(-1))
        self.text.bind("<Down>", lambda event: self._navigate(1))
        self.text.bind("<Return>", self._reuse_keyboard)
        self.text.bind("<KP_Enter>", self._reuse_keyboard)
        self.text.configure(state="disabled")
        self.set_entries([])

    def set_entries(self, entries, select=None):
        self.entries = entries
        self.ranges = []
        self.selected = None
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        if not entries:
            self.text.insert("end", "YOUR TAPE IS EMPTY\n\n", "step")
            self.text.insert("end", "Complete a calculation to start your ledger.\n"
                             "Save your tape to keep it for later.", "empty")
        for i, entry in enumerate(entries):
            start = self.text.index("end-1c")
            self.text.insert("end", f"{i + 1:02d}   STEP\n", "step")
            self.text.insert("end", f'{entry["left"]}  {entry["operator"]}  {entry["right"]}\n', "expression")
            marker = "≈ " if entry["approximate"] else "= "
            self.text.insert("end", marker, "approx" if entry["approximate"] else "expression")
            self.text.insert("end", entry["result"] + "\n", "result")
            if entry["note"]:
                note = entry["note"].replace("\n", " ").replace("\r", " ").replace("\t", " ")
                self.text.insert("end", "NOTE   " + note + "\n", "note")
            self.text.insert("end", "\n")
            end = self.text.index("end-1c")
            self.ranges.append((start, end))
        self.text.configure(state="disabled")
        if select is not None and 0 <= select < len(entries):
            self.selection_set(select)
            self.see(select)

    def size(self):
        return len(self.entries)

    def get(self, index):
        start, end = self.ranges[index]
        return self.text.get(start, end)

    def curselection(self):
        return () if self.selected is None else (self.selected,)

    def selection_set(self, index):
        if not 0 <= index < len(self.ranges):
            return
        self.selected = index
        self.text.tag_remove("selected_step", "1.0", "end")
        self.text.tag_add("selected_step", *self.ranges[index])

    def see(self, index):
        if 0 <= index < len(self.ranges):
            self.text.see(self.ranges[index][0])

    def _index_at(self, event):
        position = self.text.index(f"@{event.x},{event.y}")
        for index, (start, end) in enumerate(self.ranges):
            if self.text.compare(start, "<=", position) and self.text.compare(position, "<", end):
                return index
        return None

    def _click(self, event):
        index = self._index_at(event)
        if index is not None:
            self.selection_set(index)
        self.text.focus_set()
        return "break"

    def _double_click(self, event):
        index = self._index_at(event)
        if index is not None:
            self.selection_set(index)
            self.on_reuse()
        return "break"

    def _navigate(self, direction):
        if self.entries:
            index = self.selected if self.selected is not None else (0 if direction > 0 else len(self.entries) - 1)
            if self.selected is not None:
                index = max(0, min(len(self.entries) - 1, index + direction))
            self.selection_set(index)
            self.see(index)
        return "break"

    def _reuse_keyboard(self, event):
        if self.selected is not None:
            self.on_reuse()
        return "break"


class Calculator(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Midnight Ledger")
        self.geometry("1040x720")
        self.minsize(700, 570)
        self.configure(bg=BG)
        self.model = CalculatorModel()
        self.saved_tape = []
        self.tape_visible = True
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.history = tk.StringVar(value=self.model.history)
        self.display = tk.StringVar(value=self.model.value)
        self.precision = tk.StringVar(value="EXACT  ·  Stored value")
        self.notice = tk.StringVar(value="Enter  =     Esc  clear     Backspace  delete")
        self.tape_count = tk.StringVar(value="0 STEPS")

        header = tk.Frame(self, bg=BG)
        header.pack(fill="x", padx=24, pady=(20, 12))
        brand = tk.Frame(header, bg=BG)
        brand.pack(side="left", fill="x", expand=True)
        tk.Label(brand, text="M / L", bg=ACCENT_DARK, fg="white", font=("Segoe UI", 10, "bold"),
                 padx=8, pady=6).pack(side="left", padx=(0, 12))
        words = tk.Frame(brand, bg=BG)
        words.pack(side="left")
        tk.Label(words, text="MIDNIGHT LEDGER", bg=BG, fg=TEXT,
                 font=("Segoe UI", 12, "bold"), anchor="w").pack(anchor="w")
        tk.Label(words, text="A QUIET SPACE FOR NUMBERS", bg=BG, fg=MUTED,
                 font=("Segoe UI", 8), anchor="w").pack(anchor="w")
        self.toggle_button = button(header, "Hide tape  ←", self.toggle_tape, kind="ghost")
        self.toggle_button.pack(side="right", ipadx=10, ipady=7)

        self.workspace = tk.Frame(self, bg=BG)
        self.workspace.pack(fill="both", expand=True, padx=24, pady=(0, 22))
        self.workspace.columnconfigure(0, weight=1, uniform="panels")
        self.workspace.columnconfigure(1, weight=1, uniform="panels")
        self.workspace.rowconfigure(0, weight=1)
        calculator = tk.Frame(self.workspace, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
        calculator.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        self.tape_panel = tk.Frame(self.workspace, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
        self.tape_panel.grid(row=0, column=1, sticky="nsew", padx=(7, 0))

        calc_header = tk.Frame(calculator, bg=PANEL)
        calc_header.pack(fill="x", padx=20, pady=(20, 0))
        tk.Label(calc_header, text="CALCULATOR", bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 9, "bold")).pack(side="left")
        tk.Label(calc_header, text="01 / WORKSPACE", bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 8)).pack(side="right")
        display_frame = tk.Frame(calculator, bg=PANEL)
        display_frame.pack(fill="x", padx=20, pady=(20, 0))
        tk.Label(display_frame, textvariable=self.history, bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 10), anchor="e").pack(fill="x")
        self.screen = tk.Entry(display_frame, textvariable=self.display, justify="right",
                               font=("Segoe UI", 38), relief="flat", bd=0,
                               state="readonly", readonlybackground=PANEL,
                               fg=TEXT, takefocus=True, highlightthickness=1,
                               highlightbackground=PANEL, highlightcolor=ACCENT)
        self.screen.pack(fill="x", pady=(4, 0))
        scrollbar = tk.Scrollbar(display_frame, orient="horizontal", command=self.screen.xview)
        scrollbar.pack(fill="x")
        self.screen.configure(xscrollcommand=scrollbar.set)
        self.precision_label = tk.Label(display_frame, textvariable=self.precision, bg=PANEL,
                                        fg=ACCENT, font=("Segoe UI", 9, "bold"), anchor="e")
        self.precision_label.pack(fill="x", pady=(8, 2))

        # Pack the hint before the expanding keypad so it stays visible on small windows.
        tk.Label(calculator, textvariable=self.notice, bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 9)).pack(side="bottom", fill="x", padx=10, pady=(0, 16))
        keys = tk.Frame(calculator, bg=PANEL)
        keys.pack(fill="both", expand=True, padx=16, pady=(16, 12))
        for column in range(4):
            keys.columnconfigure(column, weight=1, uniform="keys")
        for row in range(5):
            keys.rowconfigure(row, weight=1, uniform="keys")
        layout = [
            ("AC", "C", 0, 0, 1, 1, "operator"), ("⌫", "delete", 0, 1, 1, 1, "operator"),
            ("÷", "÷", 0, 2, 1, 1, "operator"), ("×", "×", 0, 3, 1, 1, "operator"),
            ("7", "7", 1, 0, 1, 1, "secondary"), ("8", "8", 1, 1, 1, 1, "secondary"),
            ("9", "9", 1, 2, 1, 1, "secondary"), ("−", "−", 1, 3, 1, 1, "operator"),
            ("4", "4", 2, 0, 1, 1, "secondary"), ("5", "5", 2, 1, 1, 1, "secondary"),
            ("6", "6", 2, 2, 1, 1, "secondary"), ("+", "+", 2, 3, 1, 1, "operator"),
            ("1", "1", 3, 0, 1, 1, "secondary"), ("2", "2", 3, 1, 1, 1, "secondary"),
            ("3", "3", 3, 2, 1, 1, "secondary"), ("=", "=", 3, 3, 1, 2, "primary"),
            ("0", "0", 4, 0, 2, 1, "secondary"), (".", ".", 4, 2, 1, 1, "secondary"),
        ]
        for label, key, row, column, colspan, rowspan, kind in layout:
            widget = button(keys, label, lambda value=key: self.press(value), kind=kind,
                            font=("Segoe UI", 20, "bold") if label == "=" else ("Segoe UI", 20))
            widget.grid(row=row, column=column, columnspan=colspan, rowspan=rowspan,
                        sticky="nsew", padx=4, pady=4)

        tape_header = tk.Frame(self.tape_panel, bg=PANEL)
        tape_header.pack(fill="x", padx=20, pady=(20, 0))
        tk.Label(tape_header, text="TIME MACHINE", bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 9, "bold")).pack(side="left")
        tk.Label(tape_header, textvariable=self.tape_count, bg=PANEL, fg=ACCENT,
                 font=("Segoe UI", 9, "bold")).pack(side="right")
        tk.Label(self.tape_panel, text="Your calculation journal", bg=PANEL, fg=TEXT,
                 font=("Segoe UI", 19, "bold"), anchor="w").pack(fill="x", padx=20, pady=(10, 0))
        tk.Label(self.tape_panel, text="A local record of your calculations.", bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 10), anchor="w").pack(fill="x", padx=20, pady=(2, 12))

        footer = tk.Frame(self.tape_panel, bg=PANEL)
        footer.pack(side="bottom", fill="x", padx=16, pady=(0, 16))
        tk.Label(footer, text="≈  Rounded or based on a rounded value", bg=PANEL, fg=ACCENT,
                 font=("Segoe UI", 9), anchor="w").pack(fill="x", padx=4, pady=(8, 6))
        actions = tk.Frame(footer, bg=PANEL)
        actions.pack(fill="x")
        for i, (label, command) in enumerate([("Use result", self.use_selected), ("Edit / note", self.edit_selected),
                                               ("Remove", self.remove_selected), ("Save", self.save),
                                               ("Open", self.open_tape), ("Clear tape", self.clear_tape)]):
            button(actions, label, command, kind="operator" if i == 0 else "secondary").grid(
                row=i // 3, column=i % 3, sticky="nsew", padx=3, pady=3, ipady=7)
        for column in range(3):
            actions.columnconfigure(column, weight=1, uniform="actions")
        tk.Label(self.tape_panel, text="Select a step · double-click or press Enter to reuse",
                 bg=PANEL, fg=MUTED, font=("Segoe UI", 9), anchor="w").pack(
                     side="bottom", fill="x", padx=20, pady=(7, 0))
        self.tape_list = TapeView(self.tape_panel, self.use_selected)
        self.tape_list.pack(fill="both", expand=True, padx=20)
        self.bind("<Key>", self.keyboard)

    def toggle_tape(self):
        self.tape_visible = not self.tape_visible
        if self.tape_visible:
            self.workspace.columnconfigure(1, weight=1, uniform="panels")
            self.tape_panel.grid()
            self.minsize(700, 570)
            self.toggle_button.configure(text="Hide tape  ←")
        else:
            self.tape_panel.grid_remove()
            self.workspace.columnconfigure(1, weight=0, uniform="")
            self.minsize(430, 570)
            self.toggle_button.configure(text="Show tape  →")

    def keyboard(self, event):
        key = keyboard_key(event.keysym, event.char)
        if key is not None:
            self.press(key)
            return "break"

    def press(self, key):
        count = len(self.model.tape)
        self.model.press(key)
        if len(self.model.tape) != count:
            self.refresh_tape(select=len(self.model.tape) - 1)
        self.refresh()

    def refresh(self):
        self.history.set(self.model.history)
        self.display.set(self.model.value)
        self.precision.set("≈ APPROXIMATE  ·  Rounding involved" if self.model.approximate
                           else "" if self.model.error else "EXACT  ·  Stored value")
        self.notice.set(self.model.notice or "Enter  =     Esc  clear     Backspace  delete")
        self.screen.configure(font=("Segoe UI", 38 if len(self.model.value) < 13 else 23))
        self.screen.xview_moveto(0 if self.model.fresh else 1)

    def refresh_tape(self, select=None):
        self.tape_list.set_entries(self.model.tape, select)
        count = len(self.model.tape)
        self.tape_count.set(f"{count} STEP" if count == 1 else f"{count} STEPS")

    def selected_index(self):
        selected = self.tape_list.curselection()
        if not selected:
            messagebox.showinfo("Time Machine", "Select a tape entry first.", parent=self)
            return None
        return selected[0]

    def use_selected(self, event=None):
        index = self.selected_index()
        if index is not None:
            self.model.use_result(index)
            self.refresh()

    def edit_selected(self):
        index = self.selected_index()
        if index is None:
            return
        entry = self.model.tape[index]
        dialog = tk.Toplevel(self)
        dialog.title("Edit tape entry · Midnight Ledger")
        dialog.configure(bg=PANEL)
        dialog.transient(self)
        dialog.grab_set()
        fields = {}
        tk.Label(dialog, text="EDIT YOUR STEP", bg=PANEL, fg=ACCENT,
                 font=("Segoe UI", 10, "bold")).grid(row=0, column=0, columnspan=2, sticky="w", padx=18, pady=(18, 10))
        for row, (name, label) in enumerate((("left", "First number"), ("operator", "Operator"),
                                             ("right", "Second number"), ("note", "Note")), start=1):
            tk.Label(dialog, text=label, bg=PANEL, fg=TEXT, font=("Segoe UI", 10)).grid(
                row=row, column=0, sticky="w", padx=18, pady=6)
            variable = tk.StringVar(value=entry[name])
            fields[name] = variable
            if name == "operator":
                widget = ttk.Combobox(dialog, textvariable=variable, values=("+", "−", "×", "÷"), state="readonly")
            else:
                widget = tk.Entry(dialog, textvariable=variable, width=42, bg=SURFACE, fg=TEXT,
                                  insertbackground=TEXT, relief="flat", highlightthickness=1,
                                  highlightbackground=BORDER, highlightcolor=ACCENT)
            widget.grid(row=row, column=1, sticky="ew", padx=(0, 18), pady=6, ipady=5)
        tk.Label(dialog, text="Only this step is recalculated; later steps stay as they are.",
                 bg=PANEL, fg=MUTED, font=("Segoe UI", 9)).grid(
                     row=5, column=0, columnspan=2, sticky="w", padx=18, pady=(10, 4))

        def apply():
            try:
                self.model.edit_entry(index, *(fields[name].get() for name in ("left", "operator", "right", "note")))
            except (ValueError, ArithmeticError) as error:
                messagebox.showerror("Cannot edit entry", str(error), parent=dialog)
                return
            self.refresh_tape(select=index)
            dialog.destroy()

        button(dialog, "Save changes", apply, kind="primary").grid(
            row=6, column=1, sticky="e", padx=18, pady=(10, 18), ipadx=12, ipady=6)
        dialog.columnconfigure(1, weight=1)

    def remove_selected(self):
        index = self.selected_index()
        if index is not None:
            del self.model.tape[index]
            self.refresh_tape(select=min(index, len(self.model.tape) - 1))

    def clear_tape(self):
        if self.model.tape and messagebox.askyesno("Clear tape", "Clear all tape entries? Save them first if needed.", parent=self):
            self.model.tape.clear()
            self.refresh_tape()

    def save(self):
        path = filedialog.asksaveasfilename(parent=self, defaultextension=".json",
                                            filetypes=[("Calculator tape", "*.json"), ("All files", "*")])
        if path:
            try:
                save_tape(path, self.model.tape)
                self.saved_tape = [entry.copy() for entry in self.model.tape]
            except (OSError, ValueError) as error:
                messagebox.showerror("Cannot save tape", str(error), parent=self)

    def open_tape(self):
        path = filedialog.askopenfilename(parent=self, filetypes=[("Calculator tape", "*.json"), ("All files", "*")])
        if not path:
            return
        try:
            entries = load_tape(path)
        except (OSError, ValueError) as error:
            messagebox.showerror("Cannot open tape", str(error), parent=self)
            return
        if not messagebox.askyesno("Open tape", "Replace the current tape and reset the calculator?", parent=self):
            return
        self.model.tape = entries
        self.saved_tape = [entry.copy() for entry in entries]
        self.model.reset()
        self.refresh_tape()
        self.refresh()

    def close(self):
        if self.model.tape != self.saved_tape and not messagebox.askyesno(
                "Unsaved tape", "Close without saving your tape changes?", parent=self):
            return
        self.destroy()


if __name__ == "__main__":
    Calculator().mainloop()
