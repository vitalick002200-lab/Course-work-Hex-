from mapper.object_mapper import ObjectMapper
from persistence.saved_game import SavedGame


class GameStorage:
    # читає і записує партію у json файл

    def __init__(self, mapper=None):
        if mapper is None:
            mapper = ObjectMapper()
        self._mapper = mapper

    def save(self, path, saved_game):
        text = self._mapper.to_json(saved_game)
        with open(path, "w", encoding="utf-8") as file:
            file.write(text)

    def load(self, path):
        # Помилки: OSError (файл), ValueError/MappingError (зміст файлу).
        with open(path, "r", encoding="utf-8") as file:
            text = file.read()
        saved_game = self._mapper.from_json(SavedGame, text)
        if saved_game.version != 1 and saved_game.version != SavedGame.FORMAT_VERSION:
            raise ValueError("Unsupported save format version: " + str(saved_game.version))
        return saved_game
