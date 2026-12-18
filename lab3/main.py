"""Настольное судоку на Tkinter. Запуск: python main.py."""

import logging
import tkinter as tk
from tkinter import messagebox, ttk

from sudoku import CLUES, SIZE, Game, conflicts

BG = "#f4f4fa"
INK = "#26304b"
ACCENT = "#4942a3"
FIXED = "#e9e9f4"
SELECT = "#cac6fd"
ERROR = "#ffd9df"


class SudokuApp:
    def __init__(self, root):
        self.root = root
        root.title("Судоку")
        root.geometry("660x730")
        root.minsize(460, 530)
        root.configure(bg=BG)
        root.report_callback_exception = self.report_error
        self.level = tk.StringVar(value="Обычная")
        self.game = Game()
        self.selected = self.game.given.index(0)
        self.errors = set()
        self.create_menu()

        tk.Label(root, text="Судоку", bg=BG, fg=INK,
                 font=("Arial", 23, "bold")).pack(pady=(12, 0))
        self.info = tk.Label(root, bg=BG, fg=ACCENT)
        self.info.pack()
        self.grid = tk.Canvas(root, bg=BG, highlightthickness=0,
                              width=1, height=1, takefocus=True)
        self.grid.pack(fill="both", expand=True, padx=14, pady=5)
        self.grid.bind("<Configure>", lambda _: self.draw())
        self.grid.bind("<Button-1>", self.click)
        self.grid.bind("<KeyPress>", self.key)

        keypad = ttk.Frame(root)
        keypad.pack(pady=(0, 6))
        for digit in range(1, SIZE + 1):
            ttk.Button(keypad, text=str(digit), width=3, takefocus=False,
                       command=lambda d=digit: self.enter(d)).pack(side="left")

        controls = ttk.Frame(root)
        controls.pack()
        for title, command in (("Стереть", lambda: self.enter(0)),
                               ("Проверить", self.check),
                               ("Подсказка", self.hint),
                               ("Новая игра", self.new)):
            ttk.Button(controls, text=title, command=command,
                       takefocus=False).pack(side="left", padx=2)
        self.notice = tk.Label(root, bg=BG, fg=INK)
        self.notice.pack(pady=(5, 10))
        self.refresh("Выберите клетку и введите цифру.")
        self.grid.focus_set()

    def create_menu(self):
        menu = tk.Menu(self.root)
        game_menu = tk.Menu(menu, tearoff=False)
        game_menu.add_command(label="Новая игра", command=self.new)
        levels = tk.Menu(game_menu, tearoff=False)
        for level in CLUES:
            levels.add_radiobutton(label=level, value=level, variable=self.level,
                                   command=self.new)
        game_menu.add_cascade(label="Сложность", menu=levels)
        game_menu.add_separator()
        game_menu.add_command(label="Выход", command=self.root.destroy)
        menu.add_cascade(label="Игра", menu=game_menu)

        sizes = tk.Menu(menu, tearoff=False)
        for width, height in ((460, 530), (660, 730), (820, 900)):
            sizes.add_command(label=f"{width} × {height}",
                              command=lambda w=width, h=height:
                              self.root.geometry(f"{w}x{h}"))
        menu.add_cascade(label="Окно", menu=sizes)
        help_menu = tk.Menu(menu, tearoff=False)
        help_menu.add_command(label="Правила", command=self.rules)
        menu.add_cascade(label="Справка", menu=help_menu)
        self.root.config(menu=menu)

    def geometry(self):
        w, h = self.grid.winfo_width(), self.grid.winfo_height()
        side = max(1, (min(w, h) - 8) // SIZE)
        return (w - SIZE * side) // 2, (h - SIZE * side) // 2, side

    def draw(self):
        canvas = self.grid
        canvas.delete("all")
        left, top, side = self.geometry()
        end = SIZE * side
        for i, digit in enumerate(self.game.board):
            row, col = divmod(i, SIZE)
            x, y = left + col * side, top + row * side
            fixed = self.game.given[i]
            fill = FIXED if fixed else "white"
            if i == self.selected:
                fill = SELECT
            if i in self.errors:
                fill = ERROR
            canvas.create_rectangle(x, y, x + side, y + side,
                                    fill=fill, outline="")
            if i == self.selected:
                canvas.create_rectangle(x + 2, y + 2, x + side - 2,
                                        y + side - 2, outline=ACCENT, width=2)
            if digit:
                canvas.create_text(x + side / 2, y + side / 2, text=str(digit),
                                   fill=INK if fixed else ACCENT,
                                   font=("Arial", -max(10, side // 2),
                                         "bold" if fixed else "normal"))
        for i in range(SIZE + 1):
            shift = i * side
            width, color = (3, INK) if i % 3 == 0 else (1, "#b2b6cb")
            canvas.create_line(left + shift, top, left + shift, top + end,
                               width=width, fill=color)
            canvas.create_line(left, top + shift, left + end, top + shift,
                               width=width, fill=color)

    def click(self, event):
        left, top, side = self.geometry()
        col, row = (event.x - left) // side, (event.y - top) // side
        if 0 <= row < SIZE and 0 <= col < SIZE:
            self.selected = row * SIZE + col
            self.grid.focus_set()
            self.draw()

    def key(self, event):
        if event.char in "123456789" and len(event.char) == 1:
            self.enter(int(event.char))
        elif event.keysym in ("BackSpace", "Delete"):
            self.enter(0)
        else:
            moves = {"Left": (0, -1), "Right": (0, 1),
                     "Up": (-1, 0), "Down": (1, 0)}
            if event.keysym in moves:
                row, col = divmod(self.selected, SIZE)
                dr, dc = moves[event.keysym]
                self.selected = ((row + dr) % SIZE) * SIZE + (col + dc) % SIZE
                self.draw()

    def enter(self, digit):
        try:
            self.game.write(self.selected, digit)
        except ValueError as error:
            self.refresh(str(error))
            return
        self.errors.clear()
        self.refresh()

    def check(self):
        self.errors = conflicts(self.game.board)
        if self.errors:
            text = f"Клеток с повторами: {len(self.errors)}."
        else:
            text = f"Повторов нет. Пустых клеток: {self.game.empty}."
        self.refresh(text)

    def hint(self):
        try:
            self.selected = self.game.hint(self.selected)
        except ValueError as error:
            self.refresh(str(error))
            return
        self.errors.clear()
        self.refresh("В выделенную клетку внесена верная цифра.")

    def new(self):
        if self.game.changed and not self.game.solved:
            proceed = messagebox.askyesno("Новая игра", "Сбросить текущую игру?",
                                          parent=self.root)
            if not proceed:
                self.level.set(self.game.level)
                return
        self.game = Game(self.level.get())
        self.selected = self.game.given.index(0)
        self.errors.clear()
        self.refresh("Выберите клетку и введите цифру.")

    def refresh(self, text=""):
        self.info.config(text=f"{self.game.level}   ·   Пустых: {self.game.empty}")
        self.notice.config(text="Судоку решено!" if self.game.solved else text)
        self.draw()
        self.grid.focus_set()

    def rules(self):
        messagebox.showinfo("Правила судоку",
                            "Заполните поле цифрами от 1 до 9. В каждой строке, "
                            "столбце и блоке 3 × 3 цифры встречаются по разу.\n\n"
                            "Выберите клетку мышью или стрелками. Вводите цифры "
                            "с клавиатуры или кнопками. Delete стирает запись.",
                            parent=self.root)
        self.grid.focus_set()

    def report_error(self, kind, value, trace):
        logging.error("Ошибка интерфейса", exc_info=(kind, value, trace))
        messagebox.showerror("Ошибка", "Не удалось выполнить действие.",
                             parent=self.root)


def main():
    try:
        root = tk.Tk()
    except tk.TclError as error:
        raise SystemExit(f"Для запуска нужен графический рабочий стол: {error}")
    SudokuApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
