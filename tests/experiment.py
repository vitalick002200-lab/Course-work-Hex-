# експеримент для розділу 5 записки де демонстружться швидкість і сила ШІ
# Запуск: python experiment.py        (повний, близько 5-6 хвилин)
#         python experiment.py quick  (короткий, для перевірки, що все працює)
import random
import sys
import time

import hexcore # type: ignore

QUICK = len(sys.argv) > 1 and sys.argv[1] == "quick"


def play_random_moves(game, count, rng):
    # кілька випадкових ходів, щоб почати не з порожньої дошки
    for i in range(count):
        moves = game.legal_moves()
        move = moves[rng.randrange(len(moves))]
        game.play(move)
        if game.winner() is not None:
            return


def measure_time(size, strategy, budget_ms, repeats):
    # середній час вибору ходу, мс
    detector = hexcore.BfsDetector()
    budget = hexcore.TimeBudget(budget_ms)
    total = 0.0
    for i in range(repeats):
        rng = random.Random(100 + i)
        game = hexcore.Game(size, detector)
        play_random_moves(game, 6, rng)
        start = time.perf_counter()
        strategy.choose_move(game, budget)
        total = total + (time.perf_counter() - start) * 1000
    return total / repeats


def play_game(size, red, blue, budget):
    # одна партія; обмін вирішує decide_swap кожного гравця
    detector = hexcore.BfsDetector()
    game = hexcore.Game(size, detector)
    while game.winner() is None:
        if game.current_player() == hexcore.Player.Red:
            who = red
        else:
            who = blue
        if game.can_swap() and who.decide_swap(game):
            game.swap()
        else:
            game.play(who.choose_move(game, budget))
    return game.winner()


def strength(size, budget_ms, games_per_color):
    # сильний (MCTS) проти легкого; повертає (партій, перемог сильного)
    detector = hexcore.BfsDetector()
    easy = hexcore.ShortestPathStrategy()
    budget = hexcore.TimeBudget(budget_ms)
    wins = 0
    total = 0
    for i in range(games_per_color):
        # сильний червоний
        hard = hexcore.MctsStrategy(detector, 1000 + i)
        if play_game(size, hard, easy, budget) == hexcore.Player.Red:
            wins = wins + 1
        total = total + 1
        # сильний синій
        hard = hexcore.MctsStrategy(detector, 2000 + i)
        if play_game(size, easy, hard, budget) == hexcore.Player.Blue:
            wins = wins + 1
        total = total + 1
    return total, wins


def main():
    repeats = 2 if QUICK else 5
    detector = hexcore.BfsDetector()
    easy = hexcore.ShortestPathStrategy()
    hard = hexcore.MctsStrategy(detector, 1)

    print("Таблиця 5.3. Час вибору ходу")
    print("| Рівень | Дошка | Середній час ходу, мс |")
    print("|---|---|---|")
    print("| Легкий | 7x7 | %.1f |" % measure_time(7, easy, 2000, repeats))
    print("| Легкий | 11x11 | %.1f |" % measure_time(11, easy, 2000, repeats))
    ms = 500 if QUICK else 2000
    print("| Сильний (бюджет %d мс) | 11x11 | %.1f |" % (ms, measure_time(11, hard, ms, repeats)))
    print()

    budgets = [100] if QUICK else [100, 500, 2000]
    games = 1 if QUICK else 5
    print("Таблиця 5.4. Сильний проти легкого, дошка 7x7")
    print("| Бюджет, мс | Партій | Перемог сильного | Частка |")
    print("|---|---|---|---|")
    for budget_ms in budgets:
        total, wins = strength(7, budget_ms, games)
        print("| %d | %d | %d | %.0f%% |" % (budget_ms, total, wins, 100.0 * wins / total))


main()