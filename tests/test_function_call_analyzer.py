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
