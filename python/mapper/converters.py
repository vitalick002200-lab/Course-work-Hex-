import types
import typing

from mapper.mapper_error import MappingError
from mapper.type_converter import TypeConverter


def type_name(value):
    return type(value).__name__

def is_optional(tp):
    origin = typing.get_origin(tp)
    if origin is typing.Union or origin is types.UnionType:
        args = typing.get_args(tp)
        return len(args) == 2 and type(None) in args
    return False

def optional_inner(tp):
    for arg in typing.get_args(tp):
        if arg is not type(None):
            return arg
    return None

def object_fields(tp):
    fields = []
    hints = typing.get_type_hints(tp)
    for name in hints:
        if name.startswith("_"):
            continue
        if typing.get_origin(hints[name]) is typing.ClassVar:
            continue
        fields.append((name, hints[name]))
    return fields

class PrimitiveConverter(TypeConverter):
    # bool int float str, типи перевіряються строго True не є int, 5 не є int.

    def supports(self, tp):
        return tp is bool or tp is int or tp is float or tp is str

    def _matches(self, value, tp):
        if tp is bool:
            return type(value) is bool
        if tp is int:
            return type(value) is int
        if tp is float:
            return type(value) is float or type(value) is int
        return type(value) is str

    def _convert(self, value, tp, path):
        if not self._matches(value, tp):
            raise MappingError(path + ": expected " + tp.__name__ + ", got " + type_name(value))
        if tp is float:
            return float(value)
        return value

    def to_data(self, value, tp, mapper, path):
        return self._convert(value, tp, path)

    def from_data(self, data, tp, mapper, path):
        return self._convert(data, tp, path)


class OptionalConverter(TypeConverter):
    def supports(self, tp):
        return is_optional(tp)

    def to_data(self, value, tp, mapper, path):
        if value is None:
            return None
        return mapper.to_data(value, optional_inner(tp), path)

    def from_data(self, data, tp, mapper, path):
        if data is None:
            return None
        return mapper.from_data(data, optional_inner(tp), path)


class ListConverter(TypeConverter):
    def supports(self, tp):
        return typing.get_origin(tp) is list and len(typing.get_args(tp)) == 1

    def to_data(self, value, tp, mapper, path):
        if type(value) is not list:
            raise MappingError(path + ": expected list, got " + type_name(value))
        item_type = typing.get_args(tp)[0]
        result = []
        for i in range(len(value)):
            result.append(mapper.to_data(value[i], item_type, path + "[" + str(i) + "]"))
        return result

    def from_data(self, data, tp, mapper, path):
        if type(data) is not list:
            raise MappingError(path + ": expected list, got " + type_name(data))
        item_type = typing.get_args(tp)[0]
        result = []
        for i in range(len(data)):
            result.append(mapper.from_data(data[i], item_type, path + "[" + str(i) + "]"))
        return result


class DictConverter(TypeConverter):
    def supports(self, tp):
        args = typing.get_args(tp)
        return typing.get_origin(tp) is dict and len(args) == 2 and args[0] is str

    def to_data(self, value, tp, mapper, path):
        if type(value) is not dict:
            raise MappingError(path + ": expected dict, got " + type_name(value))
        item_type = typing.get_args(tp)[1]
        result = {}
        for key in value:
            if type(key) is not str:
                raise MappingError(path + ": dict keys must be str, got " + type_name(key))
            result[key] = mapper.to_data(value[key], item_type, path + "." + key)
        return result

    def from_data(self, data, tp, mapper, path):
        if type(data) is not dict:
            raise MappingError(path + ": expected dict, got " + type_name(data))
        item_type = typing.get_args(tp)[1]
        result = {}
        for key in data:
            result[key] = mapper.from_data(data[key], item_type, path + "." + key)
        return result


class ObjectConverter(TypeConverter):
    # клас з анотаціями типів поля беруться з анотацій 
    # об'єкт при читанні створюється без виклику __init__
    # а потім у нього записуються поля.

    def supports(self, tp):
        if not isinstance(tp, type):
            return False
        return len(object_fields(tp)) > 0

    def to_data(self, value, tp, mapper, path):
        if not isinstance(value, tp):
            raise MappingError(path + ": expected " + tp.__name__ + ", got " + type_name(value))
        result = {}
        for name, field_type in object_fields(tp):
            if not hasattr(value, name):
                raise MappingError(path + "." + name + ": attribute is not set")
            result[name] = mapper.to_data(getattr(value, name), field_type, path + "." + name)
        return result

    def from_data(self, data, tp, mapper, path):
        if type(data) is not dict:
            raise MappingError(path + ": expected object, got " + type_name(data))
        obj = tp.__new__(tp)
        for name, field_type in object_fields(tp):
            if name in data:
                value = mapper.from_data(data[name], field_type, path + "." + name)
            elif is_optional(field_type):
                value = None
            else:
                raise MappingError(path + "." + name + ": field is missing")
            setattr(obj, name, value)
        return obj
