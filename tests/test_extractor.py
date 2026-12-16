
from codeinsight.analyzer import find_functions


def test_find_regular_function():
    source = """
def calculate():
    return 10
"""

    functions = find_functions(source)

    assert len(functions) == 1
    assert functions[0].name == "calculate"
    assert functions[0].kind == "regular"


def test_find_nested_function():
    source = """
def outer():
    def inner():
        return 10
"""

    functions = find_functions(source)

    assert len(functions) == 2
    assert functions[0].qualified_name == "outer"
    assert functions[1].qualified_name == "outer.inner"
    assert functions[1].kind == "nested"


def test_find_class_methods():
    source = """
class Calculator:

    def add(self):
        pass

    @staticmethod
    def multiply():
        pass

    @classmethod
    def create(cls):
        pass
"""

    functions = find_functions(source)

    assert len(functions) == 3

    assert functions[0].kind == "method"
    assert functions[1].kind == "staticmethod"
    assert functions[2].kind == "classmethod"


def test_find_async_function():
    source = """
async def fetch_data():
    pass
"""

    functions = find_functions(source)

    assert len(functions) == 1
    assert functions[0].is_async is True
