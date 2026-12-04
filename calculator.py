"""A standalone calculator using only Python's standard library."""

import tkinter as tk

from calculator_model import CalculatorModel, keyboard_key


class Calculator(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Calculator")
        self.geometry("380x560")
        self.minsize(320, 470)
        self.configure(bg="#13151c")
        self.model = CalculatorModel()
        self.history = tk.StringVar(value=self.model.history)
        self.display = tk.StringVar(value=self.model.value)
        self.notice = tk.StringVar(value="Enter =  •  Esc clear  •  Backspace delete")

        tk.Label(self, text="CALCULATOR", bg="#13151c", fg="#939aaf",
                 font=("Segoe UI", 11, "bold"), anchor="w").pack(fill="x", padx=24, pady=(24, 12))
        tk.Label(self, textvariable=self.history, bg="#13151c", fg="#939aaf",
                 font=("Segoe UI", 11), anchor="e").pack(fill="x", padx=24)
        # An entry with a scrollbar exposes every digit rather than silently
        # rounding the visible value. It remains read-only; keys go to the model.
        display_frame = tk.Frame(self, bg="#13151c")
        display_frame.pack(fill="x", padx=24, pady=(4, 12))
        self.screen = tk.Entry(display_frame, textvariable=self.display, justify="right",
                               font=("Segoe UI", 34), relief="flat", bd=0,
                               state="readonly", readonlybackground="#13151c",
                               fg="#f4f6fc", takefocus=False)
        self.screen.pack(fill="x")
        scrollbar = tk.Scrollbar(display_frame, orient="horizontal", command=self.screen.xview)
        scrollbar.pack(fill="x")
        self.screen.configure(xscrollcommand=scrollbar.set)
        keys = tk.Frame(self, bg="#13151c")
        keys.pack(fill="both", expand=True, padx=16, pady=(0, 12))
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
                      bg=color, fg="#ffffff", activebackground="#4c5069",
                      activeforeground="white", relief="flat", bd=0, cursor="hand2",
                      font=("Segoe UI", 21), takefocus=True).grid(
                          row=row, column=column, columnspan=span, sticky="nsew", padx=4, pady=4)
        tk.Label(self, textvariable=self.notice, bg="#13151c", fg="#939aaf",
                 font=("Segoe UI", 9)).pack(pady=(0, 14))
        self.bind("<Key>", self.keyboard)

    def keyboard(self, event):
        key = keyboard_key(event.keysym, event.char)
        if key is not None:
            self.press(key)
            return "break"

    def press(self, key):
        self.model.press(key)
        self.refresh()

    def refresh(self):
        self.history.set(self.model.history)
        self.display.set(self.model.value)
        self.notice.set(self.model.notice or "Enter =  •  Esc clear  •  Backspace delete")
        self.screen.configure(font=("Segoe UI", 34 if len(self.model.value) < 13 else 22))
        self.screen.xview_moveto(0 if self.model.fresh else 1)


if __name__ == "__main__":
    Calculator().mainloop()
