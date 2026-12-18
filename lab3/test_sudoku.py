"""Проверки модели и привязки координат интерфейса."""

import random
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from main import SudokuApp
from sudoku import CLUES, ROWS, Game, conflicts, solution_count


class SudokuTest(unittest.TestCase):
    def setUp(self):
        self.game = Game(rng=random.Random(3))

    def test_puzzles(self):
        seen = set()
        for level, clues in CLUES.items():
            for seed in range(10):
                game = Game(level, random.Random(seed))
                self.assertEqual(len(game.given), 81)
                self.assertEqual(81 - game.empty, clues)
                self.assertFalse(conflicts(game.solution))
                self.assertEqual(solution_count(game.given), 1)
                self.assertNotIn(game.given, seen)
                seen.add(game.given)
                self.assertTrue(all(not d or d == game.solution[i]
                                    for i, d in enumerate(game.given)))

    def test_conflicts(self):
        for other in (1, 9, 10):  # Строка, столбец, диагональ блока.
            cells = [0] * 81
            cells[0] = cells[other] = 4
            self.assertEqual(conflicts(cells), {0, other})
            self.assertEqual(solution_count(cells), 0)

    def test_solver_stops_at_two(self):
        field = [0] * 81
        self.assertEqual(solution_count(field), 2)
        self.assertEqual(field, [0] * 81)

    def test_invalid_moves_are_rejected(self):
        fixed = next(i for i, d in enumerate(self.game.given) if d)
        cell = self.game.given.index(0)
        for index, value in ((fixed, 0), (cell, 10), (-1, 2), (81, 2)):
            with self.assertRaises(ValueError):
                self.game.write(index, value)
        self.assertFalse(self.game.changed)

    def test_hint_erase_and_win(self):
        cell = self.game.given.index(0)
        self.assertEqual(self.game.hint(cell), cell)
        self.assertEqual(self.game.board[cell], self.game.solution[cell])
        self.assertTrue(self.game.changed)
        self.game.write(cell, 0)
        self.assertFalse(self.game.changed)
        for row in ROWS:
            for i in row:
                if not self.game.given[i]:
                    self.game.write(i, self.game.solution[i])
        self.assertTrue(self.game.solved)
        with self.assertRaises(ValueError):
            self.game.hint(cell)

    def test_click_at_three_sizes(self):
        app = SudokuApp.__new__(SudokuApp)
        app.grid = Mock()
        app.draw = Mock()
        for width, height in ((410, 340), (580, 536), (780, 700)):
            app.grid.winfo_width.return_value = width
            app.grid.winfo_height.return_value = height
            x, y, side = app.geometry()
            app.click(SimpleNamespace(x=x + 8 * side, y=y + 8 * side))
            self.assertEqual(app.selected, 80)
            app.click(SimpleNamespace(x=x - 1, y=y))
            self.assertEqual(app.selected, 80)

    @patch("main.messagebox.askyesno", return_value=False)
    def test_cancel_new_game(self, confirm):
        app = SudokuApp.__new__(SudokuApp)
        app.game, app.level, app.root = self.game, Mock(), Mock()
        self.game.hint(self.game.given.index(0))
        app.new()
        self.assertIs(app.game, self.game)
        app.level.set.assert_called_once_with("Обычная")


if __name__ == "__main__":
    unittest.main()
