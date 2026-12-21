from codeinsight.analyzer import (
    get_structure_tree,
    format_structure_tree,
)

def test_structure_tree_with_module_functions():
    source = """
def first():
    pass

def second():
    pass
"""

    tree = get_structure_tree(source, "example.py")

    assert tree["name"] == "example.py"
    assert tree["type"] == "module"

    assert [child["name"] for child in tree["children"]] == [
        "first",
        "second"
    ]

    assert all(
        child["type"] == "function"
        for child in tree["children"]
    )

def test_structure_tree_with_class_and_methods():
    source = """
class Calculator:
    def calculate(self):
        pass

    def validate(self):
        pass
"""

    tree = get_structure_tree(source, "example.py")

    calculator = tree["children"][0]

    assert calculator["name"] == "Calculator"
    assert calculator["type"] == "class"

    assert [child["name"] for child in calculator["children"]] == [
        "calculate",
        "validate"
    ]

    assert all(
        child["type"] == "method"
        for child in calculator["children"]
    )

def test_structure_tree_with_nested_functions():
    source = """
def outer():
    def inner():
        pass
"""

    tree = get_structure_tree(source, "example.py")

    outer = tree["children"][0]
    inner = outer["children"][0]

    assert outer["name"] == "outer"
    assert inner["name"] == "inner"

    assert inner["type"] == "nested"
    assert inner["children"] == []

def test_structure_tree_with_mixed_elements():
    source = """
def main():
    pass

class DataProcessor:
    def process(self):
        def validate():
            pass

        pass

def save():
    pass
"""

    tree = get_structure_tree(source, "example.py")

    assert [child["name"] for child in tree["children"]] == [
        "main",
        "DataProcessor",
        "save"
    ]

    processor = tree["children"][1]
    process = processor["children"][0]
    validate = process["children"][0]

    assert processor["type"] == "class"
    assert process["type"] == "method"
    assert validate["type"] == "nested"

def test_structure_tree_with_empty_source():
    tree = get_structure_tree("", "empty.py")

    assert tree == {
        "name": "empty.py",
        "type": "module",
        "children": []
    }

def test_structure_tree_with_empty_class():
    source = """
class Empty:
    pass
"""

    tree = get_structure_tree(source, "example.py")

    empty = tree["children"][0]

    assert empty["name"] == "Empty"
    assert empty["type"] == "class"
    assert empty["children"] == []

def test_structure_tree_with_nested_classes():
    source = """
class Outer:
    class Inner:
        def process(self):
            pass
"""

    tree = get_structure_tree(source, "example.py")

    outer = tree["children"][0]
    inner = outer["children"][0]
    process = inner["children"][0]

    assert outer["name"] == "Outer"
    assert inner["name"] == "Inner"
    assert process["name"] == "process"

    assert inner["qualified_name"] == "Outer.Inner"
    assert process["qualified_name"] == "Outer.Inner.process"

    assert process["type"] == "method"

def test_structure_tree_with_special_methods():
    source = """
class Example:
    @staticmethod
    def calculate():
        pass

    @classmethod
    async def create(cls):
        pass
"""

    tree = get_structure_tree(source, "example.py")

    example = tree["children"][0]
    calculate = example["children"][0]
    create = example["children"][1]

    assert calculate["type"] == "staticmethod"
    assert calculate["is_async"] is False

    assert create["type"] == "classmethod"
    assert create["is_async"] is True

def test_format_structure_tree():
    source = """
def main():
    pass

class Calculator:
    def calculate(self):
        def validate():
            pass

        pass

def save():
    pass
"""

    tree = get_structure_tree(source, "example.py")
    formatted = format_structure_tree(tree)

    expected = """example.py
├── main
├── Calculator
│   └── calculate
│       └── validate
└── save"""

    assert formatted == expected

def test_format_empty_structure_tree():
    tree = get_structure_tree("", "empty.py")

    formatted = format_structure_tree(tree)

    assert formatted == "empty.py"
