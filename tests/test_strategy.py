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


def test_time_budget():
    budget = hexcore.TimeBudget(500)
    assert budget.milliseconds == 500


def test_time_budget_negative():
    with pytest.raises(ValueError):
        hexcore.TimeBudget(-1)


def test_strategy_is_move_strategy():
    strategy = hexcore.ShortestPathStrategy()
    assert isinstance(strategy, hexcore.IMoveStrategy)


def test_first_move():
    game = new_game()
    strategy = hexcore.ShortestPathStrategy()
    move = strategy.choose_move(game, hexcore.TimeBudget(1000))
    assert game.board().in_bounds(move)
    assert game.board().is_empty(move)
    game.play(move)
    assert game.state_id() == hexcore.STATE_SWAP_CHOICE


def test_takes_winning_move():
    game = new_game()
    play_red_almost_win(game)
    assert game.winner() is None

    strategy = hexcore.ShortestPathStrategy()
    game.play(strategy.choose_move(game, hexcore.TimeBudget(1000)))
    assert game.winner() == hexcore.Player.Red


def test_blocks_opponent():
    game = new_game()
    game.play(pos(3, 0))
    game.play(pos(0, 0))
    for c in range(1, 6):
        game.play(pos(3, c))
        game.play(pos(0, c))

    strategy = hexcore.ShortestPathStrategy()
    move = strategy.choose_move(game, hexcore.TimeBudget(1000))
    assert move == pos(0, 6)


def test_choose_move_does_not_change_game():
    game = new_game()
    game.play(pos(0, 3))
    before = game.board()

    strategy = hexcore.ShortestPathStrategy()
    strategy.choose_move(game, hexcore.TimeBudget(1000))

    assert game.board() == before
    assert game.current_player() == hexcore.Player.Blue
    assert game.state_id() == hexcore.STATE_SWAP_CHOICE


def test_decide_swap():
    strategy = hexcore.ShortestPathStrategy()

    game = new_game()
    assert strategy.decide_swap(game) is False

    game.play(pos(3, 3))
    assert strategy.decide_swap(game) is True

    other = new_game()
    other.play(pos(0, 0))
    assert strategy.decide_swap(other) is False


def test_no_moves_after_win():
    game = new_game()
    play_red_almost_win(game)
    game.play(pos(6, 3))
    assert game.winner() == hexcore.Player.Red

    strategy = hexcore.ShortestPathStrategy()
    with pytest.raises(RuntimeError):
        strategy.choose_move(game, hexcore.TimeBudget(1000))


@pytest.mark.parametrize("size", [7, 11])
def test_full_game(size):
    game = new_game(size)
    strategy = hexcore.ShortestPathStrategy()
    budget = hexcore.TimeBudget(1000)

    moves = 0
    while game.winner() is None and moves < size * size + 2:
        if game.can_swap() and strategy.decide_swap(game):
            game.swap()
        else:
            game.play(strategy.choose_move(game, budget))
        moves += 1

    assert game.winner() is not None