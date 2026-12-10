from core.game_controller import GameController
from core.pybind_engine import PybindEngine
from persistence.game_storage import GameStorage


def board_of(engine):
    cells = []
    for row in range(engine.size()):
        for col in range(engine.size()):
            cells.append(engine.cell(row, col))
    return cells


def test_save_and_load_with_real_engine(tmp_path):
    path = str(tmp_path / "game.json")
    engine = PybindEngine(think_ms=50)
    controller = GameController(engine)
    controller.start_game(7, "hvh")
    controller.cell_clicked(2, 3)
    controller.request_swap()
    controller.cell_clicked(0, 0)
    controller.cell_clicked(4, 4)
    GameStorage().save(path, controller.export_game())

    other_engine = PybindEngine(think_ms=50)
    other = GameController(other_engine)
    other.load_game(GameStorage().load(path))

    assert board_of(other_engine) == board_of(engine)
    assert other_engine.current_player() == engine.current_player()
    assert other.undo() is True
    assert other_engine.cell(4, 4) == "empty"


def test_save_and_load_game_against_computer(tmp_path):
    path = str(tmp_path / "game.json")
    engine = PybindEngine(think_ms=50)
    controller = GameController(engine)
    controller.start_game(7, "hvc", "easy")
    controller.cell_clicked(3, 3)
    controller.wait_for_ai()
    GameStorage().save(path, controller.export_game())

    other_engine = PybindEngine(think_ms=50)
    other = GameController(other_engine)
    other.load_game(GameStorage().load(path))

    assert board_of(other_engine) == board_of(engine)
    assert other.is_thinking() is False
    assert other.cell_clicked(0, 6) is True
    other.wait_for_ai()


def test_save_and_resume_timed_game_with_real_engine(tmp_path):
    class Time:
        value = 0.0

        def __call__(self):
            return Time.value

    now = Time()
    path = str(tmp_path / "timed.json")
    engine = PybindEngine(think_ms=50)
    controller = GameController(engine, now=now)
    controller.start_game(7, "hvh", "easy", 120)
    controller.cell_clicked(2, 3)
    Time.value = 25.0
    controller.cell_clicked(4, 4)
    Time.value = 35.0
    GameStorage().save(path, controller.export_game())

    other_engine = PybindEngine(think_ms=50)
    other = GameController(other_engine, now=now)
    other.load_game(GameStorage().load(path))
    assert other.is_paused() is True
    assert board_of(other_engine) == board_of(engine)
    assert other.cell_clicked(0, 0) is False

    other.resume_clock()
    Time.value = 45.0
    assert other.cell_clicked(0, 0) is True
    saved = other.export_game()
    assert saved.time_limit == 120
    assert saved.red_left == 100
    assert saved.blue_left == 95
