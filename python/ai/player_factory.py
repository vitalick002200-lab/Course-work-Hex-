from ai.ai_player import AIPlayer
from ai.human_player import HumanPlayer
from ai.remote_player import RemotePlayer


class PlayerFactory:
    # створює гравців за назвою виду шоб контролер не знав конкретних класів

    def create(self, kind, color, level):
        if color != "red" and color != "blue":
            raise ValueError("Unknown color: " + str(color))
        if kind == "human":
            return HumanPlayer(color)
        if kind == "remote":
            return RemotePlayer(color)
        if kind == "ai":
            if level != "easy" and level != "hard":
                raise ValueError("Unknown level: " + str(level))
            return AIPlayer(color, level)
        raise ValueError("Unknown player kind: " + str(kind))
