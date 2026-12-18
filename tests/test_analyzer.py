
from codeinsight.analyzer import (
    find_functions,
    get_function_calls,
    get_call_details,
    analyze_source,
    get_structure_tree,
    format_structure_tree,
    find_imports,
    find_local_modules,
)

def test_find_function_calls():
    source = """
def first():
    second()
    print("Hello")
    len([1, 2, 3])
"""

    functions = find_functions(source)
    function = functions[0]

    calls = get_function_calls(function)

    assert calls == ["second", "print", "len"]

def test_classify_internal_call():
    source = """
def first():
    second()

def second():
    pass
"""

    functions = find_functions(source)
    details = get_call_details(functions[0], functions)

    assert details[0]["name"] == "second"
    assert details[0]["type"] == "internal"
    assert details[0]["target"] == "second"

def test_classify_builtin_call():
    source = """
def process():
    print("Hello")
"""

    functions = find_functions(source)
    details = get_call_details(functions[0], functions)

    assert details[0]["name"] == "print"
    assert details[0]["type"] == "builtin"

def test_classify_unknown_call():
    source = """
def process():
    external_function()
"""

    functions = find_functions(source)
    details = get_call_details(functions[0], functions)

    assert details[0]["name"] == "external_function"
    assert details[0]["type"] == "unknown"
    assert details[0]["target"] is None

from codeinsight.analyzer import (
    get_dependency_tree,
    get_all_dependencies,
    find_cycles,
)
def test_dependency_tree():
    source = """
def first():
    second()

def second():
    third()

def third():
    pass
"""

    functions = find_functions(source)
    graph = get_dependency_tree(functions)

    assert len(graph["functions"]) == 3
    assert len(graph["dependencies"]) == 2

    targets = [
        dependency["target"]
        for dependency in graph["dependencies"]
    ]

    assert targets == ["second", "third"]

def test_get_all_dependencies():
    source = """
def first():
    second()

def second():
    third()

def third():
    pass
"""

    functions = find_functions(source)
    graph = get_dependency_tree(functions)

    dependencies = get_all_dependencies(graph, "first")

    targets = [
        dependency["target"]
        for dependency in dependencies
    ]

    assert targets == ["second", "third"]

def test_detect_dependency_cycle():
    source = """
def first():
    second()

def second():
    third()

def third():
    first()
"""

    functions = find_functions(source)
    graph = get_dependency_tree(functions)

    cycles = find_cycles(graph)

    assert len(cycles) == 1
    assert cycles[0][0] == cycles[0][-1]
    assert set(cycles[0][:-1]) == {
        "first",
        "second",
        "third",
    }

def test_no_dependency_cycles():
    source = """
def first():
    second()

def second():
    pass
"""

    functions = find_functions(source)
    graph = get_dependency_tree(functions)

    cycles = find_cycles(graph)

    assert cycles == []

import pytest

from codeinsight.analyzer import (
    load_source,
    validate_source,
)

def test_load_nonexistent_file():
    with pytest.raises(FileNotFoundError):
        load_source("nonexistent_file.py")

def test_load_invalid_extension(tmp_path):
    file_path = tmp_path / "example.txt"
    file_path.write_text("test", encoding="utf-8")

    with pytest.raises(ValueError):
        load_source(file_path)

def test_validate_invalid_syntax():
    source = """
def broken_function(
    return 10
"""

    with pytest.raises(SyntaxError):
        validate_source(source)

def test_validate_empty_source():
    assert validate_source("") is True

def test_detect_recursive_function():
    source = """
def recursive():
    recursive()
"""

    functions = find_functions(source)
    graph = get_dependency_tree(functions)
    cycles = find_cycles(graph)

    assert len(cycles) == 1
    assert cycles[0][0] == cycles[0][-1]
    assert cycles[0][0] == "recursive"

def test_duplicate_dependencies():
    source = """
def first():
    second()
    second()
    second()

def second():
    pass
"""

    functions = find_functions(source)
    graph = get_dependency_tree(functions)

    assert len(graph["dependencies"]) == 1
    assert graph["dependencies"][0]["source"] == "first"
    assert graph["dependencies"][0]["target"] == "second"

def test_classify_method_call():
    source = """
class Calculator:
    def calculate(self):
        self.validate()

    def validate(self):
        pass
"""

    functions = find_functions(source)

    calculate = next(
        function for function in functions
        if function.name == "calculate"
    )

    details = get_call_details(calculate, functions)

    assert len(details) == 1
    assert details[0]["name"] == "self.validate"
    assert details[0]["call_kind"] == "method"
    assert details[0]["type"] == "internal"
    assert details[0]["target"] == "Calculator.validate"

def test_analyze_empty_file(tmp_path):
    file_path = tmp_path / "empty.py"
    file_path.write_text("", encoding="utf-8")

    result = analyze_source(file_path)

    assert result["functions"] == []
    assert result["dependency_graph"]["functions"] == []
    assert result["dependency_graph"]["dependencies"] == []
    assert result["cycles"] == []

def test_multiple_dependencies():
    source = """
def main():
    load_data()
    process_data()
    save_data()

def load_data():
    pass

def process_data():
    pass

def save_data():
    pass
"""

    functions = find_functions(source)
    graph = get_dependency_tree(functions)

    dependencies = [
        dependency["target"]
        for dependency in graph["dependencies"]
        if dependency["source"] == "main"
    ]

    assert len(dependencies) == 3
    assert set(dependencies) == {
        "load_data",
        "process_data",
        "save_data"
    }

def test_method_call_from_another_class():
    source = """
class Database:
    def connect(self):
        pass

class Application:
    def start(self):
        database = Database()
        database.connect()
"""

    functions = find_functions(source)

    start = next(
        function for function in functions
        if function.name == "start"
    )

    details = get_call_details(start, functions)

    connect_call = next(
        call for call in details
        if call["name"] == "database.connect"
    )

    assert connect_call["call_kind"] == "method"
    assert connect_call["type"] == "unknown"
    assert connect_call["target"] is None

def test_classmethod_call():
    source = """
class User:
    @classmethod
    def create(cls):
        cls.validate()

    @classmethod
    def validate(cls):
        pass
"""

    functions = find_functions(source)

    create = next(
        function for function in functions
        if function.name == "create"
    )

    details = get_call_details(create, functions)

    assert len(details) == 1
    assert details[0]["name"] == "cls.validate"
    assert details[0]["call_kind"] == "method"
    assert details[0]["type"] == "internal"
    assert details[0]["target"] == "User.validate"

def test_nested_branching_dependencies():
    source = """
def main():
    load_data()
    save_data()

def load_data():
    read_file()

def read_file():
    pass

def save_data():
    pass
"""

    functions = find_functions(source)
    graph = get_dependency_tree(functions)

    dependencies = get_all_dependencies(graph, "main")

    targets = {
        dependency["target"]
        for dependency in dependencies
    }

    assert targets == {
        "load_data",
        "read_file",
        "save_data"
    }

def test_get_all_dependencies_with_cycle():
    source = """
def first():
    second()

def second():
    third()

def third():
    first()
"""

    functions = find_functions(source)
    graph = get_dependency_tree(functions)

    dependencies = get_all_dependencies(graph, "first")

    targets = {
        dependency["target"]
        for dependency in dependencies
    }

    assert targets == {
        "second",
        "third",
        "first"
    }

def test_nested_function_calls_are_separated():
    source = """
def outer():
    def inner():
        calculate()

    save()
"""

    functions = find_functions(source)

    outer = next(
        function for function in functions
        if function.name == "outer"
    )

    inner = next(
        function for function in functions
        if function.name == "inner"
    )

    outer_calls = get_function_calls(outer)
    inner_calls = get_function_calls(inner)

    assert outer_calls == ["save"]
    assert inner_calls == ["calculate"]

def test_analyze_file_with_only_comments(tmp_path):
    file_path = tmp_path / "comments.py"

    file_path.write_text(
        """
# This is a comment.

# Another comment.
""",
        encoding="utf-8"
    )

    result = analyze_source(file_path)

    assert result["functions"] == []
    assert result["dependency_graph"]["functions"] == []
    assert result["dependency_graph"]["dependencies"] == []
    assert result["cycles"] == []

def test_bare_method_call_resolves_global_function():
    source = """
def second():
    pass

class Example:
    def first(self):
        second()

    def second(self):
        pass
"""

    functions = find_functions(source)

    first = next(
        function for function in functions
        if function.qualified_name == "Example.first"
    )

    details = get_call_details(first, functions)

    assert len(details) == 1
    assert details[0]["name"] == "second"
    assert details[0]["type"] == "internal"
    assert details[0]["target"] == "second"

def test_nested_function_resolution_inside_method():
    source = """
class Example:
    def process(self):

        def first():
            second()

        def second():
            pass

        first()
"""

    functions = find_functions(source)

    first = next(
        function for function in functions
        if function.qualified_name == "Example.process.first"
    )

    details = get_call_details(first, functions)

    assert len(details) == 1
    assert details[0]["name"] == "second"
    assert details[0]["type"] == "internal"
    assert details[0]["target"] == "Example.process.second"


def test_function_calls_inside_lambda():
    source = """
def process():
    callback = lambda: calculate()
"""

    functions = find_functions(source)
    process = functions[0]

    calls = get_function_calls(process)

    assert calls == ["calculate"]


def test_nested_function_calls_preserve_source_order():
    source = """
def process():
    result = calculate(
        prepare_data(),
        validate_data()
    )
"""

    functions = find_functions(source)
    process = functions[0]

    calls = get_function_calls(process)

    assert calls == [
        "calculate",
        "prepare_data",
        "validate_data"
    ]

def test_function_calls_inside_control_structures():
    source = """
def process(items):
    if is_valid(items):
        handle()

    for item in get_items(items):
        process_item(item)

    while should_continue():
        wait()

    try:
        save()
    except Exception:
        recover()
    finally:
        cleanup()
"""

    functions = find_functions(source)
    process = functions[0]

    calls = get_function_calls(process)

    assert calls == [
        "is_valid",
        "handle",
        "get_items",
        "process_item",
        "should_continue",
        "wait",
        "save",
        "recover",
        "cleanup"
    ]

def test_analyze_source_includes_return_values(tmp_path):
    file_path = tmp_path / "returns.py"

    file_path.write_text(
        """
def calculate():
    return 42

def get_name():
    return "CodeInsight"

def do_nothing():
    pass
""",
        encoding="utf-8"
    )

    result = analyze_source(file_path)

    functions = {
        function["qualified_name"]: function
        for function in result["functions"]
    }

    assert functions["calculate"]["return_values"] == ["42"]

    assert functions["get_name"]["return_values"] == ["'CodeInsight'"]
    
    assert functions["do_nothing"]["return_values"] == []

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


def test_find_imports_single_direct_import():
    source = "import os"

    result = find_imports(source)

    assert len(result) == 1
    assert result[0]["module"] == "os"
    assert result[0]["name"] is None
    assert result[0]["alias"] is None
    assert result[0]["type"] == "direct"
    assert result[0]["lineno"] == 1


def test_find_imports_multiple_direct_imports():
    source = """
import os
import sys
"""

    result = find_imports(source)

    assert len(result) == 2
    assert result[0]["module"] == "os"
    assert result[1]["module"] == "sys"


def test_find_imports_direct_import_alias():
    source = "import numpy as np"

    result = find_imports(source)

    assert len(result) == 1
    assert result[0]["module"] == "numpy"
    assert result[0]["alias"] == "np"


def test_find_imports_from_import():
    source = "from pathlib import Path"

    result = find_imports(source)

    assert len(result) == 1
    assert result[0]["module"] == "pathlib"
    assert result[0]["name"] == "Path"
    assert result[0]["type"] == "from"


def test_find_imports_multiple_names():
    source = "from collections import defaultdict, Counter"

    result = find_imports(source)

    assert len(result) == 2
    assert result[0]["name"] == "defaultdict"
    assert result[1]["name"] == "Counter"


def test_find_imports_empty():
    source = """
def calculate():
    return 10
"""

    result = find_imports(source)

    assert result == []


def test_find_imports_multiple_modules_on_one_line():
    source = "import os, sys"

    result = find_imports(source)

    assert len(result) == 2
    assert result[0]["module"] == "os"
    assert result[1]["module"] == "sys"


def test_find_imports_relative_import():
    source = "from .utils import helper"

    result = find_imports(source)

    assert len(result) == 1
    assert result[0]["module"] == "utils"
    assert result[0]["name"] == "helper"


def test_find_imports_wildcard():
    source = "from module import *"

    result = find_imports(source)

    assert len(result) == 1
    assert result[0]["module"] == "module"
    assert result[0]["name"] == "*"


def test_find_imports_multiple_aliases():
    source = "from collections import defaultdict as dd, Counter as C"

    result = find_imports(source)

    assert len(result) == 2
    assert result[0]["name"] == "defaultdict"
    assert result[0]["alias"] == "dd"
    assert result[1]["name"] == "Counter"
    assert result[1]["alias"] == "C"


def test_find_imports_inside_function():
    source = """
def calculate():
    import math
    from pathlib import Path
"""

    result = find_imports(source)

    assert len(result) == 2
    assert result[0]["module"] == "math"
    assert result[1]["module"] == "pathlib"


def test_find_imports_relative_level():
    source = "from ..utils import helper"

    result = find_imports(source)

    assert result[0]["level"] == 2
    assert result[0]["is_relative"] is True


def test_find_imports_absolute_level():
    source = "from pathlib import Path"

    result = find_imports(source)

    assert result[0]["level"] == 0
    assert result[0]["is_relative"] is False


def test_classify_standard_library_import():
    source = "import os"

    result = find_imports(source)

    assert result[0]["category"] == "standard_library"


def test_classify_third_party_import():
    source = "import numpy"

    result = find_imports(source)

    assert result[0]["category"] == "third_party"


def test_classify_standard_library_from_import():
    source = "from pathlib import Path"

    result = find_imports(source)

    assert result[0]["category"] == "standard_library"


def test_classify_multiple_import_categories():
    source = """
import os
import requests
"""

    result = find_imports(source)

    assert result[0]["category"] == "standard_library"
    assert result[1]["category"] == "third_party"

def test_classify_local_import():
    source = "from codeinsight.analyzer import find_functions"
    result = find_imports(source)

    assert result[0]["category"] == "local"

def test_classify_local_import():
    source = "from codeinsight.analyzer import find_functions"
    result = find_imports(source, local_modules={"codeinsight"})

    assert result[0]["category"] == "local"

def test_analyze_source_includes_imports(tmp_path):
    source_file = tmp_path / "example.py"
    source_file.write_text(
        "import os\nimport numpy",
        encoding="utf-8"
    )

    result = analyze_source(source_file)

    assert "imports" in result
    assert len(result["imports"]) == 2
    assert result["imports"][0]["module"] == "os"
    assert result["imports"][0]["category"] == "standard_library"
    assert result["imports"][1]["module"] == "numpy"
    assert result["imports"][1]["category"] == "third_party"

def test_analyze_source_classifies_local_import(tmp_path):
    helper_file = tmp_path / "helpers.py"
    helper_file.write_text(
        "def helper():\n    return 42",
        encoding="utf-8"
    )

    source_file = tmp_path / "example.py"
    source_file.write_text(
        "import helpers",
        encoding="utf-8"
    )

    result = analyze_source(source_file)

    assert result["imports"][0]["module"] == "helpers"
    assert result["imports"][0]["category"] == "local"

def test_find_local_modules(tmp_path):
    helper_file = tmp_path / "helpers.py"
    helper_file.write_text("")

    source_file = tmp_path / "example.py"
    source_file.write_text("")

    result = find_local_modules(source_file)

    assert "helpers" in result;

def test_analyze_source_classifies_local_package(tmp_path):
    package_dir = tmp_path / "utils"
    package_dir.mkdir()

    init_file = package_dir / "__init__.py"
    init_file.write_text("", encoding="utf-8")

    source_file = tmp_path / "example.py"
    source_file.write_text(
        "import utils",
        encoding="utf-8"
    )

    result = analyze_source(source_file)

    assert result["imports"][0]["module"] == "utils"
    assert result["imports"][0]["category"] == "local"