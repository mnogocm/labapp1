"""ЛР № 3, вариант 17. Судоку. Маковкин Данила Хизырович.

Запуск: python sudoku.py
Требуется Python 3.10+ с Tkinter. Сторонние пакеты и файлы не нужны.
"""

import logging
import random
import tkinter as tk
from tkinter import messagebox, ttk


class SudokuError(ValueError):
    """Ошибка игрового действия, которую можно показать пользователю."""


PUZZLE = (
    "530070000",
    "600195000",
    "098000060",
    "800060003",
    "400803001",
    "700020006",
    "060000280",
    "000419005",
    "000080079",
)
SOLUTION = (
    "534678912",
    "672195348",
    "198342567",
    "859761423",
    "426853791",
    "713924856",
    "961537284",
    "287419635",
    "345286179",
)


class SudokuGame:
    """Поле 9 × 9; ноль обозначает пустую клетку, clues — исходные числа."""

    def __init__(self, seed=None):
        rng = random.Random(seed)
        digits = list(range(1, 10))
        rng.shuffle(digits)

        def shuffled_indices():
            groups = rng.sample(range(3), 3)
            return [3 * group + offset for group in groups
                    for offset in rng.sample(range(3), 3)]

        rows, columns = shuffled_indices(), shuffled_indices()
        transpose = rng.choice((True, False))

        def transform(source):
            result = []
            for row in rows:
                line = []
                for column in columns:
                    r, c = (column, row) if transpose else (row, column)
                    value = int(source[r][c])
                    line.append(digits[value - 1] if value else 0)
                result.append(line)
            return result

        # Эти симметрии сохраняют правила и единственность решения.
        self.clues = transform(PUZZLE)
        self.solution = transform(SOLUTION)
        self.reset()

    def reset(self):
        """Удалить ответы, сохранив текущую задачу."""
        self.board = [row[:] for row in self.clues]

    def set_value(self, row, column, value):
        """Записать 0–9; запретить изменение исходных чисел."""
        if (type(row) is not int or type(column) is not int
                or not 0 <= row < 9 or not 0 <= column < 9):
            raise SudokuError("Выберите клетку внутри игрового поля.")
        if self.clues[row][column]:
            raise SudokuError("Исходные числа изменять нельзя.")
        if type(value) is not int or not 0 <= value <= 9:
            raise SudokuError("Допустимы только цифры от 1 до 9.")
        self.board[row][column] = value

    def conflicts(self):
        """Вернуть все клетки с повторениями в строках, столбцах, блоках."""
        groups = [[(r, c) for c in range(9)] for r in range(9)]
        groups += [[(r, c) for r in range(9)] for c in range(9)]
        groups += [[(r, c) for r in range(br, br + 3)
                    for c in range(bc, bc + 3)]
                   for br in (0, 3, 6) for bc in (0, 3, 6)]
        conflicts = set()
        for group in groups:
            seen = {}
            for r, c in group:
                value = self.board[r][c]
                if value:
                    seen.setdefault(value, []).append((r, c))
            for cells in seen.values():
                if len(cells) > 1:
                    conflicts.update(cells)
        return conflicts

    @property
    def empty_count(self):
        return sum(value == 0 for row in self.board for value in row)

    @property
    def completed(self):
        return self.empty_count == 0 and not self.conflicts()


def parse_window_size(width, height):
    """Проверить настройки окна до передачи значений в Tk."""
    try:
        width, height = int(width), int(height)
    except (ValueError, TypeError) as error:
        raise SudokuError("Ширина и высота должны быть целыми числами.") from error
    if not 620 <= width <= 1600 or not 700 <= height <= 1200:
        raise SudokuError("Ширина: 620–1600; высота: 700–1200 пикселей.")
    return width, height


class SudokuApp(tk.Tk):
    """Окно приложения. Игровая логика вынесена в SudokuGame."""

    def __init__(self):
        super().__init__()
        self.title("Судоку — вариант 17")
        self.geometry("760x820")
        self.minsize(620, 700)
        self.resizable(True, True)
        self.game = SudokuGame()
        self.selected = None
        self.show_errors = False
        self.won = False
        self.settings_dialog = None
        self.status = tk.StringVar(value="Выберите пустую клетку и введите цифру.")
        self.protocol("WM_DELETE_WINDOW", self.close_game)
        self.create_menu()
        self.create_widgets()
        self.bind("<Key>", self.on_key)

    def create_menu(self):
        menu = tk.Menu(self)
        game_menu = tk.Menu(menu, tearoff=False)
        for title, action in (
            ("Новая игра", self.new_game),
            ("Проверить", self.check_game),
            ("Начать заново", self.reset_game),
        ):
            game_menu.add_command(label=title, command=action)
        game_menu.add_separator()
        game_menu.add_command(label="Выход", command=self.close_game)
        menu.add_cascade(label="Игра", menu=game_menu)
        settings = tk.Menu(menu, tearoff=False)
        settings.add_command(label="Размер окна…", command=self.open_settings)
        menu.add_cascade(label="Настройки", menu=settings)
        help_menu = tk.Menu(menu, tearoff=False)
        help_menu.add_command(label="Правила и управление", command=self.show_rules)
        help_menu.add_command(label="О программе", command=self.show_about)
        menu.add_cascade(label="Справка", menu=help_menu)
        self.config(menu=menu)

    def create_widgets(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        ttk.Label(self, text="СУДОКУ", font=("Segoe UI", 23, "bold")).grid(
            row=0, column=0, pady=(12, 4))
        ttk.Label(self, text="Цифры 1–9 без повторений в строке, столбце и блоке").grid(
            row=1, column=0, pady=(0, 8))
        self.canvas = tk.Canvas(self, background="#f4f6fa", highlightthickness=0)
        self.canvas.grid(row=2, column=0, sticky="nsew", padx=18)
        self.canvas.bind("<Configure>", lambda event: self.draw_board())
        self.canvas.bind("<Button-1>", self.select_cell)
        digits = ttk.Frame(self)
        digits.grid(row=3, column=0, pady=8)
        for value in range(1, 10):
            ttk.Button(digits, text=str(value), width=4,
                       command=lambda number=value: self.enter_value(number)).pack(
                           side="left", padx=2)
        actions = ttk.Frame(self)
        actions.grid(row=4, column=0, pady=4)
        for title, command in (
            ("Новая игра", self.new_game),
            ("Проверить", self.check_game),
            ("Стереть", lambda: self.enter_value(0)),
            ("Начать заново", self.reset_game),
        ):
            ttk.Button(actions, text=title, command=command).pack(side="left", padx=3)
        ttk.Label(self, textvariable=self.status, anchor="center",
                  wraplength=570).grid(row=5, column=0, pady=12, padx=10)

    def board_geometry(self):
        size = max(9, min(self.canvas.winfo_width(), self.canvas.winfo_height()) - 18)
        return ((self.canvas.winfo_width() - size) / 2,
                (self.canvas.winfo_height() - size) / 2, size / 9)

    def draw_board(self):
        self.canvas.delete("all")
        x0, y0, cell = self.board_geometry()
        errors = self.game.conflicts() if self.show_errors else set()
        for r in range(9):
            for c in range(9):
                x, y = x0 + c * cell, y0 + r * cell
                color = "#edf0f5" if self.game.clues[r][c] else "white"
                if (r, c) == self.selected:
                    color = "#cfe2ff"
                if (r, c) in errors:
                    color = "#ffd5d5"
                self.canvas.create_rectangle(x, y, x + cell, y + cell,
                                             fill=color, outline="")
                value = self.game.board[r][c]
                if value:
                    self.canvas.create_text(
                        x + cell / 2, y + cell / 2, text=str(value),
                        fill="#18253a" if self.game.clues[r][c] else "#175bb8",
                        font=("Segoe UI", max(10, int(cell * 0.38)),
                              "bold" if self.game.clues[r][c] else "normal"))
        for i in range(10):
            width = 3 if i % 3 == 0 else 1
            self.canvas.create_line(x0 + i * cell, y0, x0 + i * cell,
                                    y0 + 9 * cell, width=width, fill="#34445c")
            self.canvas.create_line(x0, y0 + i * cell, x0 + 9 * cell,
                                    y0 + i * cell, width=width, fill="#34445c")

    def select_cell(self, event):
        x, y, cell = self.board_geometry()
        row, column = int((event.y - y) // cell), int((event.x - x) // cell)
        if 0 <= row < 9 and 0 <= column < 9:
            self.selected = row, column
            self.canvas.focus_set()
            self.status.set(f"Строка {row + 1}, столбец {column + 1}. "
                            f"Пустых клеток: {self.game.empty_count}.")
            self.draw_board()

    def on_key(self, event):
        # События дочернего диалога не должны менять игровое поле.
        if event.widget.winfo_toplevel() is not self:
            return
        if event.char in "123456789" and event.char:
            self.enter_value(int(event.char))
        elif event.keysym in ("BackSpace", "Delete", "0"):
            self.enter_value(0)
        elif self.selected and event.keysym in ("Up", "Down", "Left", "Right"):
            dr, dc = {"Up": (-1, 0), "Down": (1, 0),
                      "Left": (0, -1), "Right": (0, 1)}[event.keysym]
            r, c = self.selected
            self.selected = max(0, min(8, r + dr)), max(0, min(8, c + dc))
            self.draw_board()

    def enter_value(self, value):
        try:
            if self.selected is None:
                raise SudokuError("Сначала выберите пустую клетку.")
            self.game.set_value(*self.selected, value)
        except SudokuError as error:
            messagebox.showwarning("Неверное действие", str(error), parent=self)
            return
        self.status.set(f"Пустых клеток: {self.game.empty_count}.")
        self.draw_board()
        if self.game.completed:
            if not self.won:
                self.won = True
                self.status.set("Судоку решено верно. Поздравляем!")
                messagebox.showinfo("Победа", "Все 81 клетка заполнены правильно!",
                                    parent=self)
        else:
            self.won = False

    def check_game(self):
        self.show_errors = True
        self.draw_board()
        conflicts = self.game.conflicts()
        if conflicts:
            text = f"Найдены повторения. Выделено клеток: {len(conflicts)}."
        elif self.game.completed:
            text = "Судоку решено верно!"
        else:
            text = (f"Повторений нет. Осталось заполнить: {self.game.empty_count}. "
                    "Это ещё не означает, что все ответы верны.")
        self.status.set(text)
        messagebox.showinfo("Проверка", text, parent=self)

    def new_game(self):
        if messagebox.askyesno("Новая игра", "Начать новую игру? Текущие ответы исчезнут.",
                               parent=self):
            self.game = SudokuGame()
            self.refresh_game()

    def reset_game(self):
        if messagebox.askyesno("Начать заново", "Очистить ответы в текущей задаче?",
                               parent=self):
            self.game.reset()
            self.refresh_game()

    def refresh_game(self):
        self.selected = None
        self.show_errors = self.won = False
        self.status.set("Выберите пустую клетку и введите цифру.")
        self.draw_board()

    def open_settings(self):
        if self.settings_dialog and self.settings_dialog.winfo_exists():
            self.settings_dialog.lift()
            return
        dialog = tk.Toplevel(self)
        self.settings_dialog = dialog
        dialog.title("Размер окна")
        dialog.resizable(False, False)
        dialog.transient(self)
        frame = ttk.Frame(dialog, padding=18)
        frame.pack(fill="both", expand=True)
        width = tk.StringVar(value=str(self.winfo_width()))
        height = tk.StringVar(value=str(self.winfo_height()))
        for row, (label, variable) in enumerate((("Ширина (620–1600):", width),
                                                ("Высота (700–1200):", height))):
            ttk.Label(frame, text=label).grid(row=row, column=0, padx=4, pady=6)
            ttk.Entry(frame, textvariable=variable, width=12).grid(
                row=row, column=1, padx=4, pady=6)

        def apply_size():
            try:
                w, h = parse_window_size(width.get(), height.get())
                self.geometry(f"{w}x{h}")
            except (SudokuError, tk.TclError) as error:
                messagebox.showerror("Ошибка размера", str(error), parent=dialog)
                return
            dialog.destroy()

        ttk.Button(frame, text="Применить", command=apply_size).grid(
            row=2, column=0, pady=(12, 0))
        ttk.Button(frame, text="Отмена", command=dialog.destroy).grid(
            row=2, column=1, pady=(12, 0))
        dialog.bind("<Escape>", lambda event: dialog.destroy())
        dialog.grab_set()
        dialog.focus_set()

    def show_rules(self):
        messagebox.showinfo(
            "Правила и управление",
            "Заполните поле цифрами 1–9. В каждой строке, столбце и блоке 3 × 3 "
            "цифры не должны повторяться.\n\n"
            "Выберите клетку мышью. Ввод: клавиши 1–9 или кнопки под полем. "
            "Стирание: Delete, Backspace, 0 или кнопка «Стереть». "
            "Стрелки перемещают выделение. Исходные числа защищены.\n\n"
            "«Проверить» выделяет повторения. «Начать заново» очищает ответы. "
            "Размер окна меняется перетаскиванием границы или через настройки.",
            parent=self)

    def show_about(self):
        messagebox.showinfo(
            "О программе", "Лабораторная работа № 3. Вариант 17 — Судоку.\n"
            "Маковкин Данила Хизырович\nPython / Tkinter", parent=self)

    def close_game(self):
        if messagebox.askyesno("Выход", "Закрыть игру? Ответы не сохраняются.",
                               parent=self):
            self.destroy()

    def report_callback_exception(self, exception, value, traceback):
        """Сохранить диагностику и не завершать цикл при ошибке обработчика."""
        logging.error("Ошибка обработчика", exc_info=(exception, value, traceback))
        messagebox.showerror("Ошибка", "Не удалось выполнить действие. "
                             "Программа продолжает работу. Повторите попытку.",
                             parent=self)


def main():
    logging.basicConfig(level=logging.ERROR)
    SudokuApp().mainloop()


if __name__ == "__main__":
    main()
