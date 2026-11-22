from abc import ABC, abstractmethod

class TypeConverter(ABC):
    # перетворення значення одного виду типів (паттер Strategy)
    @abstractmethod
    def supports(self, tp):
        # істинна, якщо конвертер вміє працювати з ним
        pass

    @abstractmethod
    def to_data(self, value, tp, mapper, path):
        # python -> дані (типу: none, bool, int, float, etc.)
        pass

    @abstractmethod
    def from_data(self, data, tp, mapper, path):
        # дані -> значення python (tp)
        pass