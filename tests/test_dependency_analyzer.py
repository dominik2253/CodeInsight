from codeinsight.analyzer import (
    find_functions,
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