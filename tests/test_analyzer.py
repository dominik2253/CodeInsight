
from codeinsight.analyzer import (
    find_functions,
    get_function_calls,
    get_call_details,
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