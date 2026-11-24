from abc import ABC, abstractmethod

class Command(ABC):
    # дія, яку можна виконати та скасувати (патерн Command (вау))

    @abstractmethod
    def execute(self):
        # виконує дію, якщо можлива
        pass

    @abstractmethod
    def undo(self):
        # повертає дію назад
        pass

    @abstractmethod
    def describe(self):
        # опис дії для запису в файл
        pass