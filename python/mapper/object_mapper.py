import json

from mapper.converters import (DictConverter, ListConverter, ObjectConverter, OptionalConverter, PrimitiveConverter)
from mapper.mapper_error import MappingError

class ObjectMapper:
    # перетворення обєкту <-> словник <-> json за анотаціями типів класу
    # поля з іменами "_" пропусаются зайві ключі ігноруються
    # відсутнє обовязкове поле дає mappingError 
    def __init__(self):
        self._converters = [OptionalConverter(), ListConverter(), DictConverter(), PrimitiveConverter(), ObjectConverter()]

    def register(self, converter):
        self._converters.insert(0, converter)

    # обєкт <-> словник


    def to_dict(self, obj):
        return self.to_data(obj, type(obj), "$")

    def from_dict(self, cls, data):
        return self.from_data(data, cls, "$")

    # обєкат <-> json

    def to_json(self, obj, indent=2):
        return json.dumps(self.to_dict(obj), indent=indent, ensure_ascii=False)

    def from_json(self, cls, text):
        try:
            data = json.loads(text)
        except json.JSONDecodeError as error:
            raise MappingError("$ invalid JSON: " + str(error))
        return self.from_dict(cls, data)

    # для конвертерів

    def to_data(self, value, tp, path="$"):
        return self._find(tp, path).to_data(value, tp, self, path)

    def from_data(self, data, tp, path="$"):
        return self._find(tp, path).from_data(data, tp, self, path)

    def _find(self, tp, path):
        for converter in self._converters:
            if converter.supports(tp):
                return converter
        raise MappingError(path + ": no converter type " + repr(tp))