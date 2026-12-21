from codeinsight.analyzer import find_classes

def test_find_classes_basic():
    source = """
class Animal:
    pass

class Dog:
    pass
"""

    result = find_classes(source)

    assert len(result) == 2
    assert result[0]["name"] == "Animal"
    assert result[1]["name"] == "Dog"

def test_find_classes_line_numbers():
    source = """
class Animal:
    pass


class Dog:
    pass
"""

    result = find_classes(source)

    assert result[0]["lineno"] == 2
    assert result[1]["lineno"] == 6

def test_find_classes_inheritance():
    source = """
class Animal:
    pass

class Dog(Animal):
    pass

class GuideDog(Dog):
    pass
"""

    result = find_classes(source)

    assert result[0]["bases"] == []
    assert result[1]["bases"] == ["Animal"]
    assert result[2]["bases"] == ["Dog"]

def test_find_classes_multiple_inheritance():
    source = """
class Flying:
    pass

class Swimming:
    pass

class Duck(Flying, Swimming):
    pass
"""

    result = find_classes(source)

    assert result[2]["bases"] == ["Flying", "Swimming"]

def test_find_classes_no_classes():
    source = """
def calculate():
    return 10
"""

    result = find_classes(source)

    assert result == []

def test_find_classes_nested_classes():
    source = """
class Outer:
    class Inner:
        pass
"""

    result = find_classes(source)

    assert len(result) == 2
    assert result[0]["name"] == "Outer"
    assert result[1]["name"] == "Inner"
    assert result[1]["qualified_name"] == "Outer.Inner"

def test_find_class_attributes():
    source = """
class Animal:
    category = "Mammal"
    legs = 4
"""

    result = find_classes(source)

    assert result[0]["attributes"] == ["category", "legs"]

def test_find_class_attributes_empty():
    source = """
class Animal:
    def speak(self):
        pass
"""

    result = find_classes(source)

    assert result[0]["attributes"] == []

def test_find_class_attributes_multiple_types():
    source = """
class Example:
    name = "Test"
    count = 10
    enabled = True
    items = []
"""

    result = find_classes(source)

    assert result[0]["attributes"] == [
        "name",
        "count",
        "enabled",
        "items"
    ]

def test_find_class_attributes_annotated():
    source = """
class Example:
    name: str
    age: int = 20
"""

    result = find_classes(source)

    assert result[0]["attributes"] == ["name", "age"]

def test_find_class_attributes_nested_class():
    source = """
class Outer:
    outer_value = 10

    class Inner:
        inner_value = 20
"""

    result = find_classes(source)

    assert result[0]["attributes"] == ["outer_value"]
    assert result[1]["attributes"] == ["inner_value"]

def test_find_instance_attributes():
    source = """
class Animal:
    def __init__(self, name):
        self.name = name
        self.age = 5
"""

    result = find_classes(source)

    assert result[0]["instance_attributes"] == ["name", "age"]

def test_find_instance_attributes_multiple_methods():
    source = """
class Animal:
    def __init__(self):
        self.name = "Animal"

    def change_name(self):
        self.name = "Dog"
        self.color = "Black"
"""

    result = find_classes(source)

    assert result[0]["instance_attributes"] == ["name", "color"]

def test_find_instance_attributes_unique():
    source = """
class Animal:
    def __init__(self):
        self.name = "Animal"
        self.name = "Dog"
        self.age = 5
"""

    result = find_classes(source)

    assert result[0]["instance_attributes"] == ["name", "age"]

def test_find_instance_attributes_in_conditions():
    source = """
class Animal:
    def __init__(self, enabled):
        if enabled:
            self.name = "Dog"
        else:
            self.name = "Cat"
"""

    result = find_classes(source)

    assert result[0]["instance_attributes"] == ["name"]

def test_find_instance_attributes_empty():
    source = """
class Animal:
    category = "Mammal"

    def speak(self):
        pass
"""

    result = find_classes(source)

    assert result[0]["instance_attributes"] == []

def test_find_instance_attributes_nested_class():
    source = """
class Outer:
    def __init__(self):
        self.value = 10

    class Inner:
        def __init__(self):
            self.value = 20
"""

    result = find_classes(source)

    assert result[0]["instance_attributes"] == ["value"]
    assert result[1]["instance_attributes"] == ["value"]

def test_find_class_methods():
    source = """
class Animal:
    def speak(self):
        return "Sound"

    def move(self):
        pass
"""

    result = find_classes(source)

    methods = result[0]["methods"]

    assert len(methods) == 2
    assert methods[0]["name"] == "speak"
    assert methods[1]["name"] == "move"

def test_find_class_methods_parameters():
    source = """
class Calculator:
    def calculate(self, a, b):
        return a + b
"""

    result = find_classes(source)

    assert result[0]["methods"][0]["parameters"] == [
        "self", "a", "b"
    ]

def test_find_class_methods_line_numbers():
    source = """
class Animal:
    def speak(self):
        pass

    def move(self):
        pass
"""

    result = find_classes(source)

    methods = result[0]["methods"]

    assert methods[0]["lineno"] == 3
    assert methods[1]["lineno"] == 6

def test_find_class_methods_special():
    source = """
class Animal:
    def __init__(self, name):
        self.name = name

    def __str__(self):
        return self.name

    def speak(self):
        pass
"""

    result = find_classes(source)

    methods = result[0]["methods"]

    assert methods[0]["is_special"] is True
    assert methods[1]["is_special"] is True
    assert methods[2]["is_special"] is False

def test_find_class_methods_empty():
    source = """
class Animal:
    category = "Mammal"
"""

    result = find_classes(source)

    assert result[0]["methods"] == []

def test_find_class_methods_nested_class():
    source = """
class Outer:
    def outer_method(self):
        pass

    class Inner:
        def inner_method(self):
            pass
"""

    result = find_classes(source)

    assert result[0]["methods"][0]["name"] == "outer_method"
    assert result[1]["methods"][0]["name"] == "inner_method"

def test_find_class_internal_inheritance():
    source = """
class Animal:
    pass

class Dog(Animal):
    pass
"""

    result = find_classes(source)

    assert result[0]["parent_classes"] == []
    assert result[1]["parent_classes"] == ["Animal"]
    assert result[1]["external_bases"] == []

def test_find_class_external_inheritance():
    source = """
class CustomError(Exception):
    pass
"""

    result = find_classes(source)

    assert result[0]["parent_classes"] == []
    assert result[0]["external_bases"] == ["Exception"]

def test_find_class_multiple_inheritance_analysis():
    source = """
class Flying:
    pass

class Swimming:
    pass

class Duck(Flying, Swimming):
    pass
"""

    result = find_classes(source)

    assert result[2]["parent_classes"] == [
        "Flying",
        "Swimming"
    ]
    assert result[2]["external_bases"] == []

def test_find_class_mixed_inheritance():
    source = """
class Animal:
    pass

class Dog(Animal, ABC):
    pass
"""

    result = find_classes(source)

    assert result[1]["parent_classes"] == ["Animal"]
    assert result[1]["external_bases"] == ["ABC"]

def test_find_class_inheritance_parent_defined_later():
    source = """
class Dog(Animal):
    pass

class Animal:
    pass
"""

    result = find_classes(source)

    assert result[0]["parent_classes"] == ["Animal"]
    assert result[1]["parent_classes"] == []

def test_find_class_no_inheritance():
    source = """
class Animal:
    pass
"""

    result = find_classes(source)

    assert result[0]["parent_classes"] == []
    assert result[0]["external_bases"] == []

def test_find_class_nested_inheritance():
    source = """
class Outer:
    class Inner:
        pass

class Example(Outer.Inner):
    pass
"""

    result = find_classes(source)

    example = next(
        cls for cls in result
        if cls["name"] == "Example"
    )

    assert example["parent_classes"] == ["Outer.Inner"]
    assert example["external_bases"] == []

