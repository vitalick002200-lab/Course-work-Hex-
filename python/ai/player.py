from abc import ABC, abstractmethod


class Player(ABC):
    # гравець є людина або компютер. Колір це "red" або "blue"

    def __init__(self, color):
        self._color = color

    def color(self):
        return self._color

    def is_remote(self):
        return False

    @abstractmethod
    def accepts_ui_input(self):
        pass

    @abstractmethod
    def take_turn(self, controller):
        pass
