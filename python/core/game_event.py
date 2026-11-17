class GameEvent:
    # kind :
    # "started" - почалась нова партія
    # "changed" - стан партії змінений
    # "error" - похибка

    # data має повний стан партії (size, cells, current, etc)

    def __init__(self, kind, data):
        self._kind = kind
        self._data = data

    def kind(self):
        return self._kind

    def data(self):
        return self._data