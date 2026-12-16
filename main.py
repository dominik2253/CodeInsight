from codeinsight.analyzer import (
    load_source,
    validate_source,
    find_functions,
    get_function_info,
    get_dependency_tree,
    get_all_dependencies
)


source = load_source("example.py")

if validate_source(source):
    functions = find_functions(source)

    for function in functions:
        info = get_function_info(function, functions)
        print(info)

dependency_tree = get_dependency_tree(functions)

print("\nFUNCTIONS:")

for function in dependency_tree["functions"]:
    print(function)

print("\nDEPENDENCIES:")

for dependency in dependency_tree["dependencies"]:
    print(dependency)
    all_dependencies = get_all_dependencies(
    dependency_tree,
    "calculate_average"
)

print("\nALL DEPENDENCIES OF calculate_average:")

for dependency in all_dependencies:
    print(dependency)