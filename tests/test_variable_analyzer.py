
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