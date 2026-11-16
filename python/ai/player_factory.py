from ai.ai_player import AIPlayer
from ai.human_player import HumanPlayer

class PlayerFactory:
    # фабрика (паттерн) по створеню геймерів

    def create(self, kind, color, level):
        if color != "red" and color != "blue":
            raise ValueError("Unknown color: " + str(color))
        if kind == "human":
            return HumanPlayer(color)
        if kind == "ai":
            if level != "easy" and level != "hard":
                raise ValueError("Unknown level: " + str(level))
            return AIPlayer(color, level)
        raise ValueError("Unknown player kind: " + str(kind))