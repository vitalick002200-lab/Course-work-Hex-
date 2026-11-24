from ai.player_factory import PlayerFactory
from commands.command_history import CommandHistory
from commands.place_stone_command import PlaceStoneCommand
from commands.swap_command import SwapCommand
from core.game_event import GameEvent
from persistence.saved_game import MoveRecord, SavedGame

# режим гри, хто грає за кого
MODES = {
    "hvh": ("human", "human"),
    "hvc": ("human", "ai"),
    "chv": ("ai", "human"),
}

class GameController:
    # керує партією беручи дії з інтерфейсу 
    # виконує їх через історію команд
    def __init__(self, engine, factory=None):
        self._engine = engine
        if factory is None:
            factory = PlayerFactory()
        self._factory = factory
        self._history = CommandHistory()
        self._players = {}
        self._observers = []
        self._started = False
        self._worker = None

    def engine(self):
        return self._engine

    def ai_started(self, worker):
        self._worker = worker
        self._notify(self._make_event("changed"))

    def is_thinking(self):
        return self._worker is not None

    def subscribe(self, observer):
        self._observers.append(observer)

    def start_game(self, size, mode, level="easy"):
        if mode not in MODES:
            raise ValueError("Unknown mode: " + str(mode))
        if self.is_thinking():
            raise RuntimeError("AI is thinking")

        red_kind, blue_kind = MODES[mode]
        red = self._factory.create(red_kind, "red", level)
        blue = self._factory.create(blue_kind, "blue", level)

        self._engine.new_game(size)
        self._players = {"red": red, "blue": blue}
        self._history.clear()
        self._started = True

        self._notify(self._make_event("started"))
        self._next_turn()

    def export_game(self):
        if not self._started:
            raise RuntimeError("No game to save")
        if self.is_thinking():
            raise RuntimeError("AI is thinking")
        moves = []
        for command in self._history.commands():
            kind, row, col = command.describe()
            moves.append(MoveRecord(kind, row, col))
        return SavedGame(self._engine.size(), self._mode, self._level, moves)

    def load_game(self, saved_game):
        if self.is_thinking():
            raise RuntimeError("AI is thinking")
        old_game = None
        if self._started:
            old_game = self.export_game()
        try:
            self._replay(saved_game)
        except (ValueError, RuntimeError):
            if old_game is not None:
                self._replay(old_game)
            else:
                self._started = False
            raise
        self._notify(self._make_event("started"))
        self._next_turn()

    def cell_clicked(self, row, col):
        if not self._can_act():
            return False
        if not self._human_to_move():
            return False
        try:
            self._history.run(PlaceStoneCommand(self._engine, row, col))
        except (ValueError, RuntimeError) as error:
            self._notify(self._make_event("error", str(error)))
            return False
        self._notify(self._make_event("changed"))
        self._next_turn()
        return True

    def request_swap(self):
        if not self._can_act():
            return False
        if not self._human_to_move():
            return False
        if not self._engine.can_swap():
            self._notify(self._make_event("error", "Swap is not allowed now"))
            return False
        self._history.run(SwapCommand(self._engine))
        self._notify(self._make_event("changed"))
        self._next_turn()
        return True

    def undo(self):
        if not self._started or self.is_thinking():
            return False
        if not self._history.can_undo():
            return False
        self._history.undo()
        while self._history.can_undo() and not self._human_to_move():
            self._history.undo()
        self._notify(self._make_event("changed"))
        self._next_turn()
        return True

    def redo(self):
        if not self._started or self.is_thinking():
            return False
        if not self._history.can_redo():
            return False
        self._history.redo()
        while self._history.can_redo() and not self._human_to_move():
            self._history.redo()
        self._notify(self._make_event("changed"))
        self._next_turn()
        return True

    def poll(self):
        if self._worker is None or not self._worker.is_done():
            return False
        worker = self._worker
        self._worker = None

        if worker.error() is not None:
            self._notify(self._make_event("error", "AI error: " + str(worker.error())))
            return True
        try:
            if worker.wants_swap():
                self._history.run(SwapCommand(self._engine))
            else:
                row, col = worker.move()
                self._history.run(PlaceStoneCommand(self._engine, row, col))
        except (ValueError, RuntimeError) as error:
            self._notify(self._make_event("error", "AI error: " + str(error)))
            return True
        self._notify(self._make_event("changed"))
        self._next_turn()
        return True

    def wait_for_ai(self):
        if self._worker is None:
            return False
        self._worker.join()
        return self.poll()

    def _begin(self, size, mode, level):
        if mode not in MODES:
            raise ValueError("Unknown mode: " + str(mode))
        if self.is_thinking():
            raise RuntimeError("AI is thinking")

        red_kind, blue_kind = MODES[mode]
        red = self._factory.create(red_kind, "red", level)
        blue = self._factory.create(blue_kind, "blue", level)

        self._engine.new_game(size)
        self._players = {"red": red, "blue": blue}
        self._history.clear()
        self._started = True
        self._mode = mode
        self._level = level

    def _replay(self, saved_game):
        self._begin(saved_game.size, saved_game.mode, saved_game.level)
        for record in saved_game.moves:
            if record.kind == "place":
                if record.row is None or record.col is None:
                    raise ValueError("Move record without coordinates")
                self._history.run(PlaceStoneCommand(self._engine, record.row, record.col))
            elif record.kind == "swap":
                self._history.run(SwapCommand(self._engine))
            else:
                raise ValueError("Unknown move kind: " + str(record.kind))

    def _can_act(self):
        if not self._started or self.is_thinking():
            return False
        if self._engine.winner() is not None:
            return False
        return True

    def _human_to_move(self):
        player = self._players[self._engine.current_player()]
        return player.accepts_ui_input()

    def _next_turn(self):
        if self._engine.winner() is not None:
            return
        player = self._players[self._engine.current_player()]
        player.take_turn(self)

    def _notify(self, event):
        for observer in self._observers:
            observer.on_game_changed(event)

    def _make_event(self, kind, message=None):
        engine = self._engine
        size = engine.size()
        cells = []
        for row in range(size):
            line = []
            for col in range(size):
                line.append(engine.cell(row, col))
            cells.append(line)

        thinking = self.is_thinking()
        data = {
            "size": size,
            "cells": cells,
            "current": engine.current_player(),
            "winner": engine.winner(),
            "path": engine.winning_path(),
            "can_swap": engine.can_swap() and not thinking and self._human_to_move(),
            "can_undo": self._history.can_undo() and not thinking,
            "can_redo": self._history.can_redo() and not thinking,
            "thinking": thinking,
        }
        if message is not None:
            data["message"] = message
        return GameEvent(kind, data)