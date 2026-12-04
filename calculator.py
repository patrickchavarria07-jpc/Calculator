"""An offline calculator with an editable calculation tape."""

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from calculator_model import CalculatorModel, keyboard_key
from tape_session import load_tape, save_tape

BG = "#13151c"
MUTED = "#939aaf"
TEXT = "#f4f6fc"


class Calculator(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Calculator Time Machine")
        self.geometry("940x620")
        self.minsize(700, 500)
        self.configure(bg=BG)
        self.model = CalculatorModel()
        self.saved_tape = []
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.history = tk.StringVar(value=self.model.history)
        self.display = tk.StringVar(value=self.model.value)
        self.precision = tk.StringVar(value="Exact stored value")
        self.notice = tk.StringVar(value="Enter =  •  Esc clear  •  Backspace delete")

        calculator = tk.Frame(self, bg=BG)
        calculator.pack(side="left", fill="both", expand=True, padx=(16, 8), pady=16)
        tape = tk.Frame(self, bg="#1b1e29", width=420)
        tape.pack(side="right", fill="both", padx=(8, 16), pady=16)
        tape.pack_propagate(False)

        tk.Label(calculator, text="CALCULATOR", bg=BG, fg=MUTED,
                 font=("Segoe UI", 11, "bold"), anchor="w").pack(fill="x", padx=8, pady=(8, 12))
        tk.Label(calculator, textvariable=self.history, bg=BG, fg=MUTED,
                 font=("Segoe UI", 11), anchor="e").pack(fill="x", padx=8)
        display_frame = tk.Frame(calculator, bg=BG)
        display_frame.pack(fill="x", padx=8, pady=(4, 2))
        self.screen = tk.Entry(display_frame, textvariable=self.display, justify="right",
                               font=("Segoe UI", 34), relief="flat", bd=0,
                               state="readonly", readonlybackground=BG,
                               fg=TEXT, takefocus=False)
        self.screen.pack(fill="x")
        scrollbar = tk.Scrollbar(display_frame, orient="horizontal", command=self.screen.xview)
        scrollbar.pack(fill="x")
        self.screen.configure(xscrollcommand=scrollbar.set)
        tk.Label(calculator, textvariable=self.precision, bg=BG, fg="#bcaaff",
                 font=("Segoe UI", 9), anchor="e").pack(fill="x", padx=8, pady=(2, 8))
        keys = tk.Frame(calculator, bg=BG)
        keys.pack(fill="both", expand=True, pady=(0, 12))
        for column in range(4):
            keys.columnconfigure(column, weight=1, uniform="keys")
        for row in range(5):
            keys.rowconfigure(row, weight=1, uniform="keys")
        layout = [("C", 0, 0, 3), ("÷", 0, 3, 1),
                  ("7", 1, 0, 1), ("8", 1, 1, 1), ("9", 1, 2, 1), ("×", 1, 3, 1),
                  ("4", 2, 0, 1), ("5", 2, 1, 1), ("6", 2, 2, 1), ("−", 2, 3, 1),
                  ("1", 3, 0, 1), ("2", 3, 1, 1), ("3", 3, 2, 1), ("+", 3, 3, 1),
                  ("0", 4, 0, 2), (".", 4, 2, 1), ("=", 4, 3, 1)]
        for label, row, column, span in layout:
            color = "#7565ee" if label == "=" else "#30334b" if label in "+−×÷" else "#242833"
            tk.Button(keys, text=label, command=lambda key=label: self.press(key),
                      bg=color, fg="white", activebackground="#4c5069", activeforeground="white",
                      relief="flat", bd=0, cursor="hand2", font=("Segoe UI", 21),
                      takefocus=True).grid(row=row, column=column, columnspan=span,
                                           sticky="nsew", padx=4, pady=4)
        tk.Label(calculator, textvariable=self.notice, bg=BG, fg=MUTED,
                 font=("Segoe UI", 9)).pack(pady=(0, 4))

        tk.Label(tape, text="TIME MACHINE", bg="#1b1e29", fg=TEXT,
                 font=("Segoe UI", 13, "bold"), anchor="w").pack(fill="x", padx=14, pady=(14, 2))
        tk.Label(tape, text="Your calculation tape • double-click to reuse", bg="#1b1e29", fg=MUTED,
                 font=("Segoe UI", 9), anchor="w").pack(fill="x", padx=14, pady=(0, 8))
        list_frame = tk.Frame(tape, bg="#1b1e29")
        list_frame.pack(fill="both", expand=True, padx=14)
        self.tape_list = tk.Listbox(list_frame, bg="#242833", fg=TEXT, selectbackground="#7565ee",
                                    selectforeground="white", font=("Consolas", 10),
                                    relief="flat", bd=0, exportselection=False)
        vertical = tk.Scrollbar(list_frame, orient="vertical", command=self.tape_list.yview)
        horizontal = tk.Scrollbar(list_frame, orient="horizontal", command=self.tape_list.xview)
        self.tape_list.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        vertical.pack(side="right", fill="y")
        horizontal.pack(side="bottom", fill="x")
        self.tape_list.pack(fill="both", expand=True)
        self.tape_list.bind("<Double-Button-1>", self.use_selected)
        tk.Label(tape, text="≈ means rounded or based on a rounded value", bg="#1b1e29", fg="#bcaaff",
                 font=("Segoe UI", 9), anchor="w").pack(fill="x", padx=14, pady=(6, 3))
        actions = tk.Frame(tape, bg="#1b1e29")
        actions.pack(fill="x", padx=10, pady=(0, 12))
        for i, (label, command) in enumerate([("Use result", self.use_selected), ("Edit / note", self.edit_selected),
                                               ("Remove", self.remove_selected), ("Save", self.save),
                                               ("Open", self.open_tape), ("Clear tape", self.clear_tape)]):
            tk.Button(actions, text=label, command=command, bg="#30334b", fg="white",
                      activebackground="#4c5069", activeforeground="white", relief="flat",
                      padx=7, pady=5).grid(row=i // 3, column=i % 3, sticky="ew", padx=2, pady=3)
        for column in range(3):
            actions.columnconfigure(column, weight=1)
        self.bind("<Key>", self.keyboard)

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
        self.precision.set("≈ Rounded or based on a rounded value" if self.model.approximate
                           else "" if self.model.error else "Exact stored value")
        self.notice.set(self.model.notice or "Enter =  •  Esc clear  •  Backspace delete")
        self.screen.configure(font=("Segoe UI", 34 if len(self.model.value) < 13 else 22))
        self.screen.xview_moveto(0 if self.model.fresh else 1)

    def refresh_tape(self, select=None):
        self.tape_list.delete(0, tk.END)
        for i, entry in enumerate(self.model.tape, 1):
            mark = "≈" if entry["approximate"] else "="
            note = "  •  " + entry["note"].replace("\n", " ") if entry["note"] else ""
            self.tape_list.insert(tk.END, f'{i}. {entry["left"]} {entry["operator"]} {entry["right"]} {mark} {entry["result"]}{note}')
        if select is not None and 0 <= select < len(self.model.tape):
            self.tape_list.selection_set(select)
            self.tape_list.see(select)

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
        dialog.title("Edit tape entry")
        dialog.transient(self)
        dialog.grab_set()
        fields = {}
        for row, (name, label) in enumerate((("left", "First number"), ("operator", "Operator"),
                                             ("right", "Second number"), ("note", "Note"))):
            tk.Label(dialog, text=label).grid(row=row, column=0, sticky="w", padx=10, pady=5)
            variable = tk.StringVar(value=entry[name])
            fields[name] = variable
            if name == "operator":
                widget = ttk.Combobox(dialog, textvariable=variable, values=("+", "−", "×", "÷"), state="readonly")
            else:
                widget = tk.Entry(dialog, textvariable=variable, width=45)
            widget.grid(row=row, column=1, sticky="ew", padx=10, pady=5)
        tk.Label(dialog, text="Edits recalculate this entry only; later entries do not change.").grid(
            row=4, column=0, columnspan=2, padx=10, pady=5)

        def apply():
            try:
                self.model.edit_entry(index, *(fields[name].get() for name in ("left", "operator", "right", "note")))
            except (ValueError, ArithmeticError) as error:
                messagebox.showerror("Cannot edit entry", str(error), parent=dialog)
                return
            self.refresh_tape(select=index)
            dialog.destroy()

        tk.Button(dialog, text="Save changes", command=apply).grid(row=5, column=1, sticky="e", padx=10, pady=10)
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
