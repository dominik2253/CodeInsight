
from codeinsight.analyzers.variables.variables_analyzer import analyze_variables


def test_find_local_variable():
    source = """
def calculate():
    total = 10
    print(total)
"""

    result = analyze_variables(source)

    assert len(result) == 1

    variable = result[0]

    assert variable["name"] == "total"
    assert variable["classification"] == "local"
    assert variable["scope"] == "calculate"
    assert variable["defined_at"] == 3
    assert variable["assignments"] == [
        {"line": 3, "type": "assignment"}
    ]
    assert variable["usages"] == [
        {"line": 4, "type": "read"}
    ]

def test_find_variable_with_multiple_assignments():
    source = """
def calculate():
    total = 10
    total = 20
    print(total)
"""

    result = analyze_variables(source)

    assert len(result) == 1

    variable = result[0]

    assert variable["name"] == "total"
    assert variable["defined_at"] == 3

    assert variable["assignments"] == [
        {"line": 3, "type": "assignment"},
        {"line": 4, "type": "assignment"},
    ]

    assert variable["usages"] == [
        {"line": 5, "type": "read"}
    ]

def test_find_unused_variable():
    source = """
def calculate():
    result = 42
"""

    result = analyze_variables(source)

    assert len(result) == 1

    variable = result[0]

    assert variable["name"] == "result"
    assert variable["classification"] == "local"
    assert variable["scope"] == "calculate"
    assert variable["defined_at"] == 3

    assert variable["assignments"] == [
        {"line": 3, "type": "assignment"}
    ]

    assert variable["usages"] == []

def test_find_multiple_local_variables():
    source = """
def calculate():
    total = 10
    count = 5
    average = total / count
    print(average)
"""

    result = analyze_variables(source)

    assert len(result) == 3

    variables = {variable["name"]: variable for variable in result}

    assert variables["total"]["assignments"] == [
        {"line": 3, "type": "assignment"}
    ]
    assert variables["total"]["usages"] == [
        {"line": 5, "type": "read"}
    ]

    assert variables["count"]["usages"] == [
        {"line": 5, "type": "read"}
    ]

    assert variables["average"]["assignments"] == [
        {"line": 5, "type": "assignment"}
    ]
    assert variables["average"]["usages"] == [
        {"line": 6, "type": "read"}
    ]

def test_find_function_parameters():
    source = """
def calculate(price, quantity):
    total = price * quantity
    return total
"""

    result = analyze_variables(source)

    assert len(result) == 3

    variables = {variable["name"]: variable for variable in result}

    assert variables["price"]["classification"] == "parameter"
    assert variables["price"]["scope"] == "calculate"
    assert variables["price"]["defined_at"] == 2

    assert variables["quantity"]["classification"] == "parameter"
    assert variables["quantity"]["scope"] == "calculate"
    assert variables["quantity"]["defined_at"] == 2

    assert variables["total"]["classification"] == "local"
    assert variables["total"]["defined_at"] == 3

def test_find_variadic_parameters():
    source = """
def calculate(*args, **kwargs):
    print(args)
    print(kwargs)
"""

    result = analyze_variables(source)

    assert len(result) == 2

    variables = {variable["name"]: variable for variable in result}

    assert variables["args"]["classification"] == "parameter"
    assert variables["args"]["scope"] == "calculate"
    assert variables["args"]["defined_at"] == 2
    assert variables["args"]["usages"] == [
        {"line": 3, "type": "read"}
    ]

    assert variables["kwargs"]["classification"] == "parameter"
    assert variables["kwargs"]["scope"] == "calculate"
    assert variables["kwargs"]["defined_at"] == 2
    assert variables["kwargs"]["usages"] == [
        {"line": 4, "type": "read"}
    ]
 
# ---------- Pomocná funkce ----------
 
def find(result, name, scope):
    matches = [
        variable for variable in result
        if variable["name"] == name and variable["scope"] == scope
    ]
    assert len(matches) == 1, f"{name} in {scope}: {len(matches)} matches"
    return matches[0]
 
 
# ---------- Vnořené funkce ----------
 
def test_nested_function_variable_not_counted_in_outer():
    source = """
def outer():
    x = 1
    def inner():
        z = 2
        return z
    return x
"""
 
    result = analyze_variables(source)
 
    names_in_outer = [v["name"] for v in result if v["scope"] == "outer"]
    assert "z" not in names_in_outer
    assert find(result, "z", "inner")["assignments"] == [
        {"line": 5, "type": "assignment"}
    ]
 
 
def test_nested_function_reads_outer_variable():
    source = """
def outer():
    x = 1
    def inner():
        return x
    return inner
"""
 
    result = analyze_variables(source)
 
    assert find(result, "x", "outer")["usages"] == [
        {"line": 5, "type": "read"}
    ]
    # `x` není lokální v inner, takže se tam nehlásí.
    assert [v["name"] for v in result if v["scope"] == "inner"] == []
 
 
def test_nested_function_shadowing_is_not_a_read_of_outer():
    source = """
def outer():
    x = 1
    def inner():
        x = 2
        return x
    return inner
"""
 
    result = analyze_variables(source)
 
    assert find(result, "x", "outer")["usages"] == []
    assert find(result, "x", "inner")["usages"] == [
        {"line": 6, "type": "read"}
    ]
 
 
# ---------- Augmentované přiřazení ----------
 
def test_augmented_assignment_is_write_and_read():
    source = """
def count():
    a = 0
    a += 1
"""
 
    variable = find(analyze_variables(source), "a", "count")
 
    assert variable["assignments"] == [
        {"line": 3, "type": "assignment"},
        {"line": 4, "type": "augmented_assignment"},
    ]
    assert variable["usages"] == [
        {"line": 4, "type": "augmented_read"}
    ]
 
 
# ---------- global / nonlocal ----------
 
def test_global_declaration_classification():
    source = """
counter = 0
 
def bump():
    global counter
    counter = 1
"""
 
    result = analyze_variables(source)
 
    variable = find(result, "counter", "bump")
    assert variable["classification"] == "global"
    assert variable["assignments"] == [{"line": 6, "type": "assignment"}]
 
 
def test_nonlocal_declaration_classification():
    source = """
def outer():
    x = 0
    def inner():
        nonlocal x
        x = 1
    inner()
"""
 
    result = analyze_variables(source)
 
    assert find(result, "x", "inner")["classification"] == "nonlocal"
    assert find(result, "x", "outer")["classification"] == "local"
    # Zápis přes nonlocal se započítá i ve vnější funkci.
    assert {"line": 6, "type": "assignment"} in find(
        result, "x", "outer"
    )["assignments"]
 
 
# ---------- Moduly ----------
 
def test_module_level_variable():
    source = """
x = 1
 
def show():
    print(x)
"""
 
    variable = find(analyze_variables(source), "x", "<module>")
 
    assert variable["classification"] == "module"
    assert variable["defined_at"] == 2
    assert variable["assignments"] == [{"line": 2, "type": "assignment"}]
    assert variable["usages"] == [{"line": 5, "type": "read"}]
 
 
def test_module_variable_shadowed_in_function_is_not_read():
    source = """
x = 1
 
def show():
    x = 2
    return x
"""
 
    result = analyze_variables(source)
 
    assert find(result, "x", "<module>")["usages"] == []
 
 
def test_module_without_variables():
    assert analyze_variables("def f():\n    pass\n") == []
 
 
# ---------- Atributy ----------
 
def test_attribute_assignment_in_method():
    source = """
class A:
    def set(self):
        self.v = 1
        return self.v
"""
 
    variable = find(analyze_variables(source), "self.v", "set")
 
    assert variable["classification"] == "attribute"
    assert variable["assignments"] == [{"line": 4, "type": "assignment"}]
    assert variable["usages"] == [{"line": 5, "type": "read"}]
 
 
# ---------- Anotace, del ----------
 
def test_annotation_without_value_is_not_assignment():
    source = """
def f():
    x: int
"""
 
    variable = find(analyze_variables(source), "x", "f")
 
    assert variable["assignments"] == [{"line": 3, "type": "annotation"}]
 
 
def test_annotation_with_value_is_assignment():
    source = """
def f():
    x: int = 1
"""
 
    variable = find(analyze_variables(source), "x", "f")
 
    assert variable["assignments"] == [{"line": 3, "type": "assignment"}]
 
 
def test_delete_is_usage():
    source = """
def f():
    x = 1
    del x
"""
 
    variable = find(analyze_variables(source), "x", "f")
 
    assert variable["usages"] == [{"line": 4, "type": "delete"}]
 
 
# ---------- Druhy funkcí a parametrů ----------
 
def test_async_function():
    source = """
async def fetch(url):
    data = url
    return data
"""
 
    result = analyze_variables(source)
 
    assert find(result, "url", "fetch")["classification"] == "parameter"
    assert find(result, "data", "fetch")["usages"] == [
        {"line": 4, "type": "read"}
    ]
 
 
def test_method_with_self_parameter():
    source = """
class A:
    def run(self, value):
        return value
"""
 
    result = analyze_variables(source)
 
    assert find(result, "self", "run")["classification"] == "parameter"
    assert find(result, "value", "run")["usages"] == [
        {"line": 4, "type": "read"}
    ]
 
 
def test_posonly_and_kwonly_parameters():
    source = """
def f(a, /, b, *, c):
    return a + b + c
"""
 
    result = analyze_variables(source)
 
    for name in ("a", "b", "c"):
        variable = find(result, name, "f")
        assert variable["classification"] == "parameter"
        assert variable["defined_at"] == 2
        assert len(variable["usages"]) == 1
 
 
def test_parameter_reassigned_stays_parameter():
    source = """
def f(a):
    a = a + 1
    return a
"""
 
    variable = find(analyze_variables(source), "a", "f")
 
    assert variable["classification"] == "parameter"
    assert variable["defined_at"] == 2
    assert variable["assignments"] == [
        {"line": 2, "type": "assignment"},
        {"line": 3, "type": "assignment"},
    ]
 
 
# ---------- Lambdy, dekorátory, comprehensions ----------
 
def test_lambda_parameter_is_not_outer_variable():
    source = """
def f():
    x = 1
    g = lambda x: x + 1
    return g
"""
 
    variable = find(analyze_variables(source), "x", "f")
 
    assert variable["usages"] == []
 
 
def test_lambda_reads_outer_variable():
    source = """
def f():
    y = 1
    return lambda: y
"""
 
    assert find(analyze_variables(source), "y", "f")["usages"] == [
        {"line": 4, "type": "read"}
    ]
 
 
def test_comprehension_variable_does_not_leak():
    source = """
def f(items):
    result = [i * 2 for i in items]
    return result
"""
 
    result = analyze_variables(source)
 
    assert "i" not in [v["name"] for v in result]
    assert find(result, "items", "f")["usages"] == [
        {"line": 3, "type": "read"}
    ]
 
 
def test_decorated_function_is_analyzed():
    source = """
import functools
 
@functools.wraps(print)
def f():
    x = 1
"""
 
    assert find(analyze_variables(source), "x", "f")["defined_at"] == 6
 
 
# ---------- Okrajové případy ----------
 
def test_empty_function():
    assert analyze_variables("def f():\n    pass\n") == []
 
 
def test_empty_source():
    assert analyze_variables("") == []
 
 
def test_invalid_source_raises_syntax_error():
    import pytest
 
    with pytest.raises(SyntaxError):
        analyze_variables("def f(:\n")
 
 
def test_two_functions_with_same_name():
    source = """
def f():
    a = 1
 
def f():
    b = 2
"""
 
    result = analyze_variables(source)
 
    assert [v["name"] for v in result if v["scope"] == "f"] == ["a", "b"]
 
 
def test_for_and_with_variables_are_found():
    source = """
def f(items):
    for item in items:
        print(item)
    with open("x") as handle:
        handle.read()
"""
 
    result = analyze_variables(source)
 
    assert find(result, "item", "f")["usages"] == [{"line": 4, "type": "read"}]
    assert find(result, "handle", "f")["usages"] == [{"line": 6, "type": "read"}]
 