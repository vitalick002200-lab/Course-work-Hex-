import json

import pytest

from mapper.mapper_error import MappingError
from persistence.game_storage import GameStorage
from persistence.saved_game import MoveRecord, SavedGame


def make_saved_game():
    moves = [MoveRecord("place", 2, 3), MoveRecord("swap"), MoveRecord("place", 0, 0)]
    return SavedGame(7, "hvc", "hard", moves)


def test_saved_game_defaults():
    saved = make_saved_game()
    assert saved.version == SavedGame.FORMAT_VERSION
    assert saved.moves[1].row is None


def test_save_and_load(tmp_path):
    path = str(tmp_path / "game.json")
    storage = GameStorage()
    storage.save(path, make_saved_game())

    loaded = storage.load(path)
    assert loaded.size == 7
    assert loaded.mode == "hvc"
    assert loaded.level == "hard"
    assert len(loaded.moves) == 3
    assert loaded.moves[0].kind == "place"
    assert loaded.moves[0].row == 2
    assert loaded.moves[0].col == 3
    assert loaded.moves[1].kind == "swap"
    assert loaded.moves[1].row is None
    assert loaded.moves[1].col is None
    assert isinstance(loaded.moves[2], MoveRecord)


def test_file_is_readable_json(tmp_path):
    path = tmp_path / "game.json"
    GameStorage().save(str(path), make_saved_game())
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["version"] == 1
    assert data["size"] == 7
    assert data["moves"][1] == {"kind": "swap", "row": None, "col": None}


def test_missing_file(tmp_path):
    with pytest.raises(OSError):
        GameStorage().load(str(tmp_path / "nothing.json"))


def test_broken_json(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text("{oops", encoding="utf-8")
    with pytest.raises(MappingError):
        GameStorage().load(str(path))


def test_wrong_content(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text('{"version": 1, "size": "big"}', encoding="utf-8")
    with pytest.raises(MappingError):
        GameStorage().load(str(path))


def test_unsupported_version(tmp_path):
    path = tmp_path / "old.json"
    data = {"version": 99, "size": 7, "mode": "hvh", "level": "easy", "moves": []}
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError) as error:
        GameStorage().load(str(path))
    assert "version" in str(error.value)