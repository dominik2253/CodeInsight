from codeinsight.analyzer import (
    load_source,
    validate_source,
    find_functions,
    get_function_info,
    get_dependency_tree
)


source = load_source("example.py")

if validate_source(source):
    functions = find_functions(source)

    for function in functions:
        info = get_function_info(function, functions)
        print(info)

dependency_tree = get_dependency_tree(functions)

for node in dependency_tree:
    print(node)