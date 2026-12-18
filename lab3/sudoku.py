"""Модель поля и построение головоломки с единственным решением."""

import random

SIZE = 9
DIGITS = set(range(1, SIZE + 1))
ROWS = [tuple(range(i * SIZE, (i + 1) * SIZE)) for i in range(SIZE)]
COLS = [tuple(range(i, SIZE * SIZE, SIZE)) for i in range(SIZE)]
BOXES = [
    tuple((r + dr) * SIZE + c + dc for dr in range(3) for dc in range(3))
    for r in range(0, SIZE, 3) for c in range(0, SIZE, 3)
]
GROUPS = ROWS + COLS + BOXES
PEERS = [
    set().union(*(group for group in GROUPS if i in group)) - {i}
    for i in range(SIZE * SIZE)
]
CLUES = {"Обычная": 38, "Сложная": 30}


def conflicts(board):
    """Индексы заполненных клеток, нарушающих правило уникальности."""
    return {i for i, digit in enumerate(board)
            if digit and any(board[j] == digit for j in PEERS[i])}


def solution_count(board):
    """Вернуть 0, 1 или 2, где 2 означает «как минимум два решения»."""
    if conflicts(board):
        return 0
    work = list(board)

    def visit():
        target = None
        options = DIGITS
        for i, digit in enumerate(work):
            if digit:
                continue
            available = DIGITS - {work[j] for j in PEERS[i]}
            if not available:
                return 0
            if target is None or len(available) < len(options):
                target, options = i, available
        if target is None:
            return 1
        count = 0
        for digit in options:
            work[target] = digit
            count += visit()
            if count >= 2:
                break
        work[target] = 0
        return min(count, 2)

    return visit()


def generate(level, rng):
    """Перемешать решённое поле и удалить цифры с проверкой уникальности."""
    target = CLUES[level]

    def order():
        return [group * 3 + pos for group in rng.sample(range(3), 3)
                for pos in rng.sample(range(3), 3)]

    # Перестановки полос, строк внутри полос и цифр сохраняют правила.
    digits = rng.sample(sorted(DIGITS), SIZE)
    rows, cols = order(), order()
    solution = tuple(digits[(3 * (r % 3) + r // 3 + c) % SIZE]
                     for r in rows for c in cols)
    puzzle = list(solution)
    for i in rng.sample(range(SIZE * SIZE), SIZE * SIZE):
        puzzle[i] = 0
        if solution_count(puzzle) != 1:
            puzzle[i] = solution[i]
        elif sum(bool(digit) for digit in puzzle) == target:
            break
    return tuple(puzzle), solution


class Game:
    def __init__(self, level="Обычная", rng=None):
        self.level = level
        self.given, self.solution = generate(level, rng or random.Random())
        self.board = list(self.given)

    @property
    def empty(self):
        return self.board.count(0)

    @property
    def solved(self):
        return tuple(self.board) == self.solution

    @property
    def changed(self):
        return tuple(self.board) != self.given

    def write(self, cell, digit):
        if not 0 <= cell < len(self.board):
            raise ValueError("Выберите клетку внутри поля.")
        if self.solved:
            raise ValueError("Головоломка уже решена.")
        if self.given[cell]:
            raise ValueError("Исходные цифры менять нельзя.")
        if digit not in DIGITS | {0}:
            raise ValueError("Допустимы цифры от 1 до 9.")
        self.board[cell] = digit

    def hint(self, cell):
        if self.given[cell] or self.board[cell] == self.solution[cell]:
            cell = next((i for i, digit in enumerate(self.board)
                         if digit != self.solution[i]), cell)
        self.write(cell, self.solution[cell])
        return cell
