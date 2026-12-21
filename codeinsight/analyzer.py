from pathlib import Path
import ast
import builtins
import sys
# Import analyze
from .analyzers.imports.imports_analyzer import (
    classify_import,
    find_imports,
    find_local_modules
)
# Function analyze
from .analyzers.functions.functions_analyzer import (
    find_functions,
    get_function_info,
    FunctionCallVisitor,
    get_call_name,
    get_function_calls,
    get_call_details,
    resolve_function_call,
    get_parameters,
    ReturnValueVisitor,
    get_return_values,
    get_dependencies
)
# Classes analyze
from .analyzers.classes.classes_analyzer import (
    find_classes,
    get_attribute_names,
    get_class_attributes,
    get_instance_attributes,
    get_class_methods
)

def load_source(file_path):
    """
    Load Python source code from a file.

    Args:
        file_path: Path to the Python file.

    Returns:
        str: Source code.

    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If the path is not a file or has an invalid extension.
    """

    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    if not file_path.is_file():
        raise ValueError(f"Path is not a file: {file_path}")

    if file_path.suffix != ".py":
        raise ValueError("File must have a .py extension")

    return file_path.read_text(encoding="utf-8")

def validate_source(source):
    """
    Validate Python source code syntax.

    Args:
        source: Python source code as string.

    Returns:
        bool: True if syntax is valid.

    Raises:
        SyntaxError: If source contains invalid Python syntax.
    """

    ast.parse(source)

    return True

def get_structure_tree(source, file_name="module"):
    """
    Build a structural hierarchy of classes and functions.

    Args:
        source: Python source code as string.
        file_name: Name of the analyzed source file.

    Returns:
        dict: Hierarchical structure of the source file.
    """

    tree = ast.parse(source)

    root = {
        "name": file_name,
        "type": "module",
        "children": []
    }

    def get_decorator_name(decorator):
        """Extract the name of a decorator."""

        if isinstance(decorator, ast.Call):
            decorator = decorator.func

        if isinstance(decorator, ast.Name):
            return decorator.id

        if isinstance(decorator, ast.Attribute):
            return decorator.attr

        return None

    def classify_function(node, scope, class_owner, function_depth):

        if class_owner and scope == "class":

            decorators = [
                get_decorator_name(decorator)
                for decorator in node.decorator_list
            ]

            if "staticmethod" in decorators:
                return "staticmethod"

            if "classmethod" in decorators:
                return "classmethod"

            return "method"

        if function_depth > 0:
            return "nested"

        return "function"

    def visit_node(
        node,
        children,
        parent=None,
        scope="module",
        prefix="",
        class_owner=None,
        function_depth=0
    ):

        if isinstance(node, ast.ClassDef):

            qualified_name = (
                f"{prefix}.{node.name}"
                if prefix else node.name
            )

            class_node = {
                "name": node.name,
                "type": "class",
                "qualified_name": qualified_name,
                "parent": parent,
                "line": node.lineno,
                "children": []
            }

            children.append(class_node)

            for statement in node.body:
                visit_node(
                    statement,
                    class_node["children"],
                    parent=qualified_name,
                    scope="class",
                    prefix=qualified_name,
                    class_owner=qualified_name,
                    function_depth=function_depth
                )

        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):

            qualified_name = (
                f"{prefix}.{node.name}"
                if prefix else node.name
            )

            function_node = {
                "name": node.name,
                "type": classify_function(
                    node,
                    scope,
                    class_owner,
                    function_depth
                ),
                "qualified_name": qualified_name,
                "parent": parent,
                "line": node.lineno,
                "is_async": isinstance(
                    node, ast.AsyncFunctionDef
                ),
                "children": []
            }

            children.append(function_node)

            for statement in node.body:
                visit_node(
                    statement,
                    function_node["children"],
                    parent=qualified_name,
                    scope="function",
                    prefix=qualified_name,
                    class_owner=class_owner,
                    function_depth=function_depth + 1
                )

        else:

            for child in ast.iter_child_nodes(node):
                visit_node(
                    child,
                    children,
                    parent=parent,
                    scope=scope,
                    prefix=prefix,
                    class_owner=class_owner,
                    function_depth=function_depth
                )

    for statement in tree.body:
        visit_node(statement, root["children"])

    return root

def format_structure_tree(structure_tree):
    """
    Format a structural hierarchy as a readable tree.

    Args:
        structure_tree: Structure tree returned by get_structure_tree().

    Returns:
        str: Formatted structural hierarchy.
    """

    lines = [structure_tree["name"]]

    def visit_children(children, prefix=""):

        for index, child in enumerate(children):

            is_last = index == len(children) - 1

            connector = "└── " if is_last else "├── "

            lines.append(
                prefix + connector + child["name"]
            )

            next_prefix = (
                prefix + "    "
                if is_last
                else prefix + "│   "
            )

            visit_children(
                child["children"],
                next_prefix
            )

    visit_children(structure_tree["children"])

    return "\n".join(lines)

def get_dependency_tree(all_functions):
    """
    Build a dependency graph for all analyzed functions.

    Args:
        all_functions: List of analyzed AST function nodes.

    Returns:
        dict: Function definitions and their dependency relationships.
    """

    functions = []
    dependencies = []
    existing_dependencies = set()

    for function in all_functions:

        # Get information about the current function.
        function_info = get_function_info(function, all_functions)

        # Remove dependency information from the function definition.
        function_info.pop("dependencies")
        function_info.pop("calls")
        function_info.pop("call_details")

        functions.append(function_info)

        # Get all calls made by the current function.
        call_details = get_call_details(function, all_functions)

        for call in call_details:

            source = function.qualified_name
            target = call["target"]

            dependency_key = (
                source,
                call["name"],
                call["type"],
                target
            )

            # Avoid storing duplicate dependency relationships.
            if dependency_key in existing_dependencies:
                continue

            existing_dependencies.add(dependency_key)

            dependencies.append({
                "source": source,
                "name": call["name"],
                "type": call["type"],
                "target": target
            })

    return {
        "functions": functions,
        "dependencies": dependencies
    }

def get_all_dependencies(dependency_graph, function_name):
    """
    Get all direct and indirect dependencies of a function.

    Args:
        dependency_graph: Dependency graph returned by get_dependency_tree().
        function_name: Qualified name of the function to analyze.

    Returns:
        list: All reachable dependencies.
    """

    dependencies = dependency_graph["dependencies"]

    all_dependencies = []
    visited_functions = set()
    visited_dependencies = set()

    def visit_function(current_function):
        """
        Recursively visit all dependencies of a function.
        """

        if current_function in visited_functions:
            return

        visited_functions.add(current_function)

        for dependency in dependencies:

            if dependency["source"] != current_function:
                continue

            dependency_key = (
                dependency["source"],
                dependency["name"],
                dependency["type"],
                dependency["target"]
            )

            if dependency_key not in visited_dependencies:
                visited_dependencies.add(dependency_key)
                all_dependencies.append(dependency.copy())

            if dependency["type"] == "internal":
                target = dependency["target"]

                if target:
                    visit_function(target)

    visit_function(function_name)

    return all_dependencies

def find_cycles(dependency_graph):
    """
    Find cycles in the dependency graph.

    Args:
        dependency_graph: Dependency graph returned by get_dependency_tree().

    Returns:
        list: Detected dependency cycles.
    """

    adjacency = {}

    # Create adjacency list using internal dependencies only.
    for dependency in dependency_graph["dependencies"]:

        if dependency["type"] != "internal":
            continue

        source = dependency["source"]
        target = dependency["target"]

        if target is None:
            continue

        adjacency.setdefault(source, [])

        if target not in adjacency[source]:
            adjacency[source].append(target)

    # Include functions without dependencies.
    for function in dependency_graph["functions"]:
        name = function["qualified_name"]
        adjacency.setdefault(name, [])

    visited = set()
    active_stack = []
    active_set = set()

    cycles = []
    found_cycles = set()

    def visit(function_name):

        visited.add(function_name)
        active_stack.append(function_name)
        active_set.add(function_name)

        for dependency in adjacency[function_name]:

            if dependency not in visited:
                visit(dependency)

            elif dependency in active_set:

                cycle_start = active_stack.index(dependency)
                cycle = active_stack[cycle_start:] + [dependency]

                # Normalize the cycle to avoid duplicate results.
                cycle_nodes = cycle[:-1]

                rotations = [
                    tuple(cycle_nodes[index:] + cycle_nodes[:index])
                    for index in range(len(cycle_nodes))
                ]

                normalized_cycle = min(rotations)

                if normalized_cycle not in found_cycles:
                    found_cycles.add(normalized_cycle)
                    cycles.append(cycle)

        active_stack.pop()
        active_set.remove(function_name)

    for function_name in adjacency:

        if function_name not in visited:
            visit(function_name)

    return cycles

def analyze_source(file_path):
    """
    Analyze a Python source file and collect all analysis results.

    Args:
        file_path: Path to the Python source file.

    Returns:
        dict: Complete analysis results, including function information,
              dependency graph and detected cycles.
    """

    # Load source code from the file.
    source = load_source(file_path)
    local_modules = find_local_modules(file_path)
    # Check whether the source code has valid Python syntax.
    validate_source(source)
    imports = find_imports(source, local_modules)
    # Build the structural hierarchy of the source file.
    structure_tree = get_structure_tree(
        source,
        Path(file_path).name
    )

    # Find all functions and methods in the source code.
    functions = find_functions(source)

    # Collect detailed information about every function.
    function_info = []

    for function in functions:

        info = get_function_info(function, functions)

        info["return_values"] = get_return_values(function)

        function_info.append(info)

    # Build a graph describing function dependencies.
    dependency_graph = get_dependency_tree(functions)

    # Detect circular dependencies.
    cycles = find_cycles(dependency_graph)

    # Return all collected analysis results.
    # Return all collected analysis results.
    return {
        "imports": imports,
        "file": str(file_path),
        "functions": function_info,
        "dependency_graph": dependency_graph,
        "cycles": cycles,
        "structure_tree": structure_tree,
    }
