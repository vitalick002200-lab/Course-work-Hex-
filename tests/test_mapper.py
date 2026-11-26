import json
from typing import Optional

import pytest

from mapper.converters import PrimitiveConverter
from mapper.mapper_error import MappingError
from mapper.object_mapper import ObjectMapper
from mapper.type_converter import TypeConverter


class Address:
    city: str
    zip_code: Optional[int]

    def __init__(self, city="", zip_code=None):
        self.city = city
        self.zip_code = zip_code


class Person:
    name: str
    age: int
    height: float
    active: bool
    address: Address
    tags: list[str]
    scores: dict[str, int]
    nickname: str | None
    _secret: str

    def __init__(self, name="", age=0):
        self.name = name
        self.age = age
        self.height = 0.0
        self.active = False
        self.address = Address()
        self.tags = []
        self.scores = {}
        self.nickname = None
        self._secret = "hidden"


class Team:
    members: list[Person]


class NoFields:
    pass


class Color:
    value: str

    def __init__(self, value):
        self.value = value


class Shape:
    color: Color


class ColorConverter(TypeConverter):
    def supports(self, tp):
        return tp is Color

    def to_data(self, value, tp, mapper, path):
        return value.value

    def from_data(self, data, tp, mapper, path):
        if type(data) is not str or not data.startswith("#"):
            raise MappingError(path + ": bad color")
        return Color(data)


def make_person():
    person = Person("Олена", 30)
    person.height = 1.7
    person.active = True
    person.address.city = "Львів"
    person.address.zip_code = 79000
    person.tags = ["a", "b"]
    person.scores = {"x": 1, "y": 2}
    person.nickname = "Лена"
    return person


def test_to_dict():
    data = ObjectMapper().to_dict(make_person())
    assert data["name"] == "Олена"
    assert data["age"] == 30
    assert data["height"] == 1.7
    assert data["active"] is True
    assert data["address"] == {"city": "Львів", "zip_code": 79000}
    assert data["tags"] == ["a", "b"]
    assert data["scores"] == {"x": 1, "y": 2}
    assert data["nickname"] == "Лена"


def test_private_fields_are_skipped():
    data = ObjectMapper().to_dict(make_person())
    assert "_secret" not in data


def test_round_trip_dict():
    mapper = ObjectMapper()
    person = mapper.from_dict(Person, mapper.to_dict(make_person()))
    assert isinstance(person, Person)
    assert isinstance(person.address, Address)
    assert person.name == "Олена"
    assert person.address.city == "Львів"
    assert person.address.zip_code == 79000
    assert person.tags == ["a", "b"]
    assert person.scores == {"x": 1, "y": 2}
    assert person.nickname == "Лена"


def test_init_is_not_called():
    mapper = ObjectMapper()
    person = mapper.from_dict(Person, mapper.to_dict(make_person()))
    assert not hasattr(person, "_secret")


def test_json_round_trip_with_unicode():
    mapper = ObjectMapper()
    text = mapper.to_json(make_person())
    assert "Львів" in text
    assert json.loads(text)["name"] == "Олена"
    person = mapper.from_json(Person, text)
    assert person.address.city == "Львів"


def test_list_of_objects():
    mapper = ObjectMapper()
    team = Team()
    team.members = [make_person(), Person("Іван", 20)]
    data = mapper.to_dict(team)
    assert len(data["members"]) == 2
    restored = mapper.from_dict(Team, data)
    assert restored.members[0].name == "Олена"
    assert isinstance(restored.members[1], Person)


def test_empty_list_and_dict():
    mapper = ObjectMapper()
    data = mapper.to_dict(Person("A", 1))
    assert data["tags"] == []
    assert data["scores"] == {}
    person = mapper.from_dict(Person, data)
    assert person.tags == []


def test_optional_none_and_missing():
    mapper = ObjectMapper()
    data = mapper.to_dict(Person("A", 1))
    assert data["nickname"] is None
    assert data["address"] == {"city": "", "zip_code": None}

    del data["nickname"]
    del data["address"]["zip_code"]
    person = mapper.from_dict(Person, data)
    assert person.nickname is None
    assert person.address.zip_code is None


def test_float_accepts_int():
    mapper = ObjectMapper()
    data = mapper.to_dict(make_person())
    data["height"] = 2
    person = mapper.from_dict(Person, data)
    assert person.height == 2.0
    assert type(person.height) is float


def test_missing_required_field():
    mapper = ObjectMapper()
    data = mapper.to_dict(make_person())
    del data["age"]
    with pytest.raises(MappingError) as error:
        mapper.from_dict(Person, data)
    assert "$.age" in str(error.value)
    assert "missing" in str(error.value)


def test_wrong_type_reports_path():
    mapper = ObjectMapper()
    data = mapper.to_dict(make_person())
    data["address"]["city"] = 5
    with pytest.raises(MappingError) as error:
        mapper.from_dict(Person, data)
    assert "$.address.city" in str(error.value)
    assert "expected str" in str(error.value)


def test_list_item_path():
    mapper = ObjectMapper()
    team = Team()
    team.members = [make_person(), make_person()]
    data = mapper.to_dict(team)
    data["members"][1]["age"] = "old"
    with pytest.raises(MappingError) as error:
        mapper.from_dict(Team, data)
    assert "$.members[1].age" in str(error.value)


def test_bool_is_not_int_and_int_is_not_bool():
    mapper = ObjectMapper()
    data = mapper.to_dict(make_person())
    data["age"] = True
    with pytest.raises(MappingError):
        mapper.from_dict(Person, data)
    data = mapper.to_dict(make_person())
    data["active"] = 1
    with pytest.raises(MappingError):
        mapper.from_dict(Person, data)


def test_not_an_object():
    with pytest.raises(MappingError):
        ObjectMapper().from_dict(Person, [1, 2, 3])


def test_extra_keys_are_ignored():
    mapper = ObjectMapper()
    data = mapper.to_dict(make_person())
    data["unknown"] = 123
    person = mapper.from_dict(Person, data)
    assert person.name == "Олена"


def test_invalid_json():
    with pytest.raises(MappingError) as error:
        ObjectMapper().from_json(Person, "{not json")
    assert "invalid JSON" in str(error.value)


def test_mapping_error_is_value_error():
    assert issubclass(MappingError, ValueError)


def test_to_dict_checks_value_types():
    person = make_person()
    person.age = "thirty"
    with pytest.raises(MappingError) as error:
        ObjectMapper().to_dict(person)
    assert "$.age" in str(error.value)


def test_to_dict_missing_attribute():
    person = make_person()
    del person.name
    with pytest.raises(MappingError) as error:
        ObjectMapper().to_dict(person)
    assert "$.name" in str(error.value)


def test_class_without_fields_is_not_supported():
    with pytest.raises(MappingError) as error:
        ObjectMapper().to_dict(NoFields())
    assert "no converter" in str(error.value)


def test_custom_converter():
    mapper = ObjectMapper()
    mapper.register(ColorConverter())
    shape = Shape()
    shape.color = Color("#ff0000")

    data = mapper.to_dict(shape)
    assert data == {"color": "#ff0000"}
    restored = mapper.from_dict(Shape, data)
    assert isinstance(restored.color, Color)
    assert restored.color.value == "#ff0000"

    with pytest.raises(MappingError) as error:
        mapper.from_dict(Shape, {"color": "red"})
    assert "$.color" in str(error.value)


def test_without_custom_converter_nested_object_is_used():
    shape = Shape()
    shape.color = Color("#00ff00")
    assert ObjectMapper().to_dict(shape) == {"color": {"value": "#00ff00"}}


def test_registered_converter_has_priority():
    class Doubler(PrimitiveConverter):
        def to_data(self, value, tp, mapper, path):
            return value * 2

    mapper = ObjectMapper()
    mapper.register(Doubler())
    assert mapper.to_data(21, int) == 42


def test_converter_interface_is_abstract():
    with pytest.raises(TypeError):
        TypeConverter()


def test_to_data_for_plain_list():
    mapper = ObjectMapper()
    assert mapper.to_data([1, 2, 3], list[int]) == [1, 2, 3]
    assert mapper.from_data([1, 2, 3], list[int]) == [1, 2, 3]
    with pytest.raises(MappingError):
        mapper.from_data([1, "2"], list[int])