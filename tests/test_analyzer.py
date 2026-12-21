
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

from codeinsight.analyzer import (
    get_dependency_tree,
    get_all_dependencies,
    find_cycles,
)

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