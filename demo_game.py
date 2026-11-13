"""Демонстрація виклику C++ ядра з Python (для КТ2).

Запуск з кореня проєкту після збірки:
    python demo_game.py
"""
import os
import sys

# Зібраний модуль hexcore лежить у build/lib
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "build", "lib"))

import hexcore


def pos(row, col):
    return hexcore.Position(row, col)


def show(game, title):
    print(title)
    board = game.board()
    for r in range(board.size):
        line = " " * r
        for c in range(board.size):
            cell = board.at(pos(r, c))
            if cell == hexcore.Cell.Red:
                line += "R "
            elif cell == hexcore.Cell.Blue:
                line += "B "
            else:
                line += ". "
        print(line)
    print("Ходить:", game.current_player().name, "| можна обмін:", game.can_swap(), "\n")


game = hexcore.Game(7, hexcore.BfsDetector())

game.play(pos(0, 3))
show(game, "1. Червоний зробив перший хід")

game.swap()
show(game, "2. Синій зробив обмін (камінь став синім на дзеркальній клітинці)")

# Червоний будує стовпець 3, синій ходить у стовпець 0 (клітинку (3, 0) вже зайнято обміном)
blue_rows = [0, 1, 2, 4, 5, 6]
for i in range(7):
    game.play(pos(i, 3))
    if game.winner() is None:
        game.play(pos(blue_rows[i], 0))

show(game, "3. Партію завершено")
print("Переможець:", game.winner().name)

try:
    game.play(pos(6, 6))
except RuntimeError as error:
    print("Хід після завершення партії відхилено:", error)