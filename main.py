from codeinsight.analyzer import (
    load_source,
    validate_source,
    find_functions,
    get_function_info
)


source = load_source("example.py")

if validate_source(source):
    functions = find_functions(source)

    for function in functions:
        info = get_function_info(function, functions)
        print(info)