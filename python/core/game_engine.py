from abc import ABC, abstractmethod

class GameEngine(ABC):
    # інтерфейс ігрового ядра python коду (патерн Adapter).

    # решта py програми працює лише з цим класом і не знає про ніякий модуль "hexcore"
    # гравці будуть зватись рядками "red" та "blue"
    # мементо для решти коду можна лише зберегти
    # і передати назад через restore().
    

    @abstractmethod
    def new_game(self, size):
        # нова гра
        pass

    @abstractmethod
    def play(self, row, col):
        # поставити камень гравця
        pass
    
    @abstractmethod
    def swap(self):
        # правило обміну (очевидно)
        pass
    
    @abstractmethod
    def size(self):
        # розмір дошки
        pass

    @abstractmethod
    def cell(self, row, col):
        # повертає колір клітини
        pass

    @abstractmethod
    def current_player(self):
        # повертає поточного гравця ("red" або "blue")
        pass

    @abstractmethod
    def winner(self):
        # повертає переможця якщо він є
        pass

    @abstractmethod
    def winning_path(self):
        # повертає переможну доріжку через список стовпця та рядка 
        # або порожній список
        pass

    @abstractmethod
    def can_swap(self):
        # чи можна робити обмін (bool)
        pass

    @abstractmethod
    def choose_move(self, level):
        # оберає хід гравція який грає зараз
        # повертає рядок і стовпчик
        pass

    @abstractmethod
    def decide_swap(self, level):
        # повертає true, якщо ші хоче робити обмін
        pass

    @abstractmethod
    def snapshot(self):
        # повертає знімок стану гри
        pass

    @abstractmethod
    def restore(self, memento):
        # відновлює стан через snapshot
        pass