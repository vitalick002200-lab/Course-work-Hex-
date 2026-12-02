import pytest

from ai.ai_player import AIPlayer
from ai.ai_worker import AIWorker
from ai.human_player import HumanPlayer
from ai.player import Player
from ai.player_factory import PlayerFactory
from ai.remote_player import RemotePlayer
from fake_engine import FakeGameEngine


class FakeController:
    def __init__(self, engine):
        self._engine = engine
        self.worker = None

    def engine(self):
        return self._engine

    def ai_started(self, worker):
        self.worker = worker


def started_engine():
    engine = FakeGameEngine()
    engine.new_game(7)
    return engine


def test_player_is_abstract():
    with pytest.raises(TypeError):
        Player("red")


def test_human_player():
    player = HumanPlayer("red")
    assert player.color() == "red"
    assert player.accepts_ui_input() is True
    player.take_turn(FakeController(started_engine()))


def test_ai_player():
    player = AIPlayer("blue", "hard")
    assert player.color() == "blue"
    assert player.level() == "hard"
    assert player.accepts_ui_input() is False


def test_ai_player_starts_worker():
    controller = FakeController(started_engine())
    AIPlayer("red", "easy").take_turn(controller)

    assert isinstance(controller.worker, AIWorker)
    controller.worker.join()
    assert controller.worker.is_done() is True
    assert controller.worker.move() == (0, 0)
    assert controller.worker.wants_swap() is False
    assert controller.worker.error() is None


def test_worker_swap():
    engine = started_engine()
    engine.play(2, 3)
    engine.ai_swaps = True

    worker = AIWorker(engine, "easy")
    worker.start()
    worker.join()

    assert worker.wants_swap() is True
    assert worker.move() is None


def test_worker_does_not_swap_when_not_wanted():
    engine = started_engine()
    engine.play(2, 3)

    worker = AIWorker(engine, "easy")
    worker.start()
    worker.join()

    assert worker.wants_swap() is False
    assert worker.move() == (0, 0)


def test_worker_error():
    engine = started_engine()
    engine.fail = True

    worker = AIWorker(engine, "easy")
    worker.start()
    worker.join()

    assert worker.is_done() is True
    assert worker.move() is None
    assert isinstance(worker.error(), RuntimeError)


def test_worker_is_not_done_before_start():
    worker = AIWorker(started_engine(), "easy")
    assert worker.is_done() is False


def test_factory_human():
    player = PlayerFactory().create("human", "red", "easy")
    assert isinstance(player, HumanPlayer)
    assert player.color() == "red"


def test_factory_ai():
    player = PlayerFactory().create("ai", "blue", "hard")
    assert isinstance(player, AIPlayer)
    assert player.color() == "blue"
    assert player.level() == "hard"


def test_factory_human_ignores_level():
    player = PlayerFactory().create("human", "red", "whatever")
    assert isinstance(player, HumanPlayer)


def test_factory_bad_arguments():
    factory = PlayerFactory()
    with pytest.raises(ValueError):
        factory.create("robot", "red", "easy")
    with pytest.raises(ValueError):
        factory.create("human", "green", "easy")
    with pytest.raises(ValueError):
        factory.create("ai", "red", "medium")


def test_remote_player():
    player = RemotePlayer("blue")
    assert player.color() == "blue"
    assert player.accepts_ui_input() is False
    assert player.is_remote() is True
    player.take_turn(FakeController(started_engine()))


def test_other_players_are_not_remote():
    assert HumanPlayer("red").is_remote() is False
    assert AIPlayer("red", "easy").is_remote() is False


def test_factory_creates_remote_player():
    player = PlayerFactory().create("remote", "red", "easy")
    assert isinstance(player, RemotePlayer)
    assert player.color() == "red"
