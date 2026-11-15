import gc
import time

import pytest

import hexcore


def new_game(size=7):
    detector = hexcore.BfsDetector()
    return hexcore.Game(size, detector)


def pos(row, col):
    return hexcore.Position(row, col)


def play_red_almost_win(game):
    game.play(pos(0, 3))
    game.play(pos(0, 0))
    for i in range(1, 6):
        game.play(pos(i, 3))
        game.play(pos(i, 0))


def test_is_move_strategy():
    strategy = hexcore.MctsStrategy(hexcore.BfsDetector())
    assert isinstance(strategy, hexcore.IMoveStrategy)


def test_with_seed():
    strategy = hexcore.MctsStrategy(hexcore.BfsDetector(), 1)
    game = new_game()
    move = strategy.choose_move(game, hexcore.TimeBudget(100))
    assert game.board().in_bounds(move)


def test_no_detector():
    with pytest.raises(ValueError):
        hexcore.MctsStrategy(None)


def test_detector_stays_alive():
    strategy = hexcore.MctsStrategy(hexcore.BfsDetector(), 1)
    gc.collect()
    game = new_game()
    game.play(pos(0, 3))
    move = strategy.choose_move(game, hexcore.TimeBudget(100))
    assert game.board().is_empty(move)


def test_takes_winning_move():
    game = new_game()
    play_red_almost_win(game)

    strategy = hexcore.MctsStrategy(hexcore.BfsDetector(), 1)
    game.play(strategy.choose_move(game, hexcore.TimeBudget(1000)))
    assert game.winner() == hexcore.Player.Red


def test_blocks_opponent():
    game = new_game()
    game.play(pos(3, 0))
    game.play(pos(0, 0))
    for c in range(1, 6):
        game.play(pos(3, c))
        game.play(pos(0, c))

    strategy = hexcore.MctsStrategy(hexcore.BfsDetector(), 1)
    move = strategy.choose_move(game, hexcore.TimeBudget(1000))
    assert move == pos(0, 6)


def test_respects_budget():
    game = new_game(11)
    game.play(pos(5, 5))
    game.play(pos(4, 5))

    strategy = hexcore.MctsStrategy(hexcore.BfsDetector(), 1)
    start = time.time()
    strategy.choose_move(game, hexcore.TimeBudget(300))
    elapsed = time.time() - start
    assert 0.3 <= elapsed < 1.0


def test_choose_move_does_not_change_game():
    game = new_game()
    game.play(pos(0, 3))
    before = game.board()

    strategy = hexcore.MctsStrategy(hexcore.BfsDetector(), 1)
    strategy.choose_move(game, hexcore.TimeBudget(100))

    assert game.board() == before
    assert game.current_player() == hexcore.Player.Blue
    assert game.state_id() == hexcore.STATE_SWAP_CHOICE


def test_decide_swap():
    strategy = hexcore.MctsStrategy(hexcore.BfsDetector(), 1)

    center = new_game()
    center.play(pos(3, 3))
    assert strategy.decide_swap(center) is True

    corner = new_game()
    corner.play(pos(0, 0))
    assert strategy.decide_swap(corner) is False


def test_no_moves_after_win():
    game = new_game()
    play_red_almost_win(game)
    game.play(pos(6, 3))
    assert game.winner() == hexcore.Player.Red

    strategy = hexcore.MctsStrategy(hexcore.BfsDetector(), 1)
    with pytest.raises(RuntimeError):
        strategy.choose_move(game, hexcore.TimeBudget(100))