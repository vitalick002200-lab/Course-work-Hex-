from abc import ABC, abstractmethod

class Player(ABC):
    # гравець, може бути як людина так і пк

    def __init__(self, color):
        self._color = color

    def color(self):
        return self._color

    @abstractmethod
    def accepts_ui_input(self):
        # повертає істинну, якщо ходи йдуть з інтерфейсу
        # тобто миші
        pass

    @abstractmethod
    def take_turn(self, controller):
        # виконується, коли черга "гравця"
        pass