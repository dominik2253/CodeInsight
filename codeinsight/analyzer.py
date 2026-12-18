from pathlib import Path
import ast
import builtins
import sys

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

def find_functions(source):
    """
    Find all function definitions and collect their structural context.

    Supports:
        - Regular functions.
        - Class methods.
        - Static methods.
        - Class methods.
        - Nested functions.
        - Asynchronous functions.

    Args:
        source: Python source code as string.

    Returns:
        list: AST function nodes with structural metadata.
    """

    tree = ast.parse(source)
    functions = []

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
        """Determine the structural type of a function."""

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

        return "regular"

    def visit_node(
        node,
        parent=None,
        scope="module",
        prefix="",
        class_owner=None,
        function_depth=0
    ):

        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):

            qualified_name = (
                f"{prefix}.{node.name}"
                if prefix else node.name
            )

            kind = classify_function(
                node,
                scope,
                class_owner,
                function_depth
            )

            # Store structural metadata.
            node.parent = parent
            node.scope = scope
            node.qualified_name = qualified_name
            node.kind = kind
            node.is_async = isinstance(
                node, ast.AsyncFunctionDef
            )
            node.class_owner = class_owner

            functions.append(node)

            # Visit nested definitions.
            for statement in node.body:
                visit_node(
                    statement,
                    parent=qualified_name,
                    scope="function",
                    prefix=qualified_name,
                    class_owner=class_owner,
                    function_depth=function_depth + 1
                )

        elif isinstance(node, ast.ClassDef):

            qualified_name = (
                f"{prefix}.{node.name}"
                if prefix else node.name
            )

            # Visit class members.
            for statement in node.body:
                visit_node(
                    statement,
                    parent=qualified_name,
                    scope="class",
                    prefix=qualified_name,
                    class_owner=qualified_name,
                    function_depth=function_depth
                )

        else:

            # Continue traversing other AST nodes.
            for child in ast.iter_child_nodes(node):
                visit_node(
                    child,
                    parent=parent,
                    scope=scope,
                    prefix=prefix,
                    class_owner=class_owner,
                    function_depth=function_depth
                )

    visit_node(tree)

    return functions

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

def get_function_info(function, all_functions):
    """
    Extract information and structural context from a function node.

    Args:
        function: AST function node.
        all_functions: List of all discovered function nodes.

    Returns:
        dict: Information about the function.
    """

    return {
        "name": function.name,
        "type": "async" if function.is_async else "regular",
        "kind": function.kind,
        "is_async": function.is_async,
        "class_owner": function.class_owner,
        "line": function.lineno,

        # Structural context
        "parent": function.parent,
        "scope": function.scope,
        "qualified_name": function.qualified_name,

        # Function details
        "parameters": get_parameters(function),
        "return_annotation": ast.unparse(function.returns)
        if function.returns else None,
        "return_values": get_return_values(function),
        "docstring": ast.get_docstring(function),
        "dependencies": get_dependencies(function, all_functions),
        "calls": get_function_calls(function),
        "call_details": get_call_details(function, all_functions)
    }

class FunctionCallVisitor(ast.NodeVisitor):
    """
    AST visitor that identifies function calls within a function body.
    """

    def __init__(self):
        self.calls = []

    def visit_Call(self, node):
        """
        Identify a function call and collect its name and invocation style.
        """

        call_name = get_call_name(node.func)

        if call_name:

            if isinstance(node.func, ast.Attribute):
                call_kind = "method"

            elif isinstance(node.func, ast.Name):
                call_kind = "function"

            else:
                call_kind = "unknown"

            self.calls.append({
                "name": call_name,
                "call_kind": call_kind
            })

        self.generic_visit(node)

    def visit_FunctionDef(self, node):
        """Skip nested function definitions."""
        pass

    def visit_AsyncFunctionDef(self, node):
        """Skip nested asynchronous function definitions."""
        pass

    def visit_Lambda(self, node):
        """
        Analyze calls inside lambda expressions.

        Lambda expressions are part of the current function's
        execution structure and their calls should be recorded.
        """

        self.generic_visit(node)

def get_call_name(node):
    """
    Extract the full name of a function call from an AST node.

    Supports direct function calls and attribute-based calls,
    including nested attributes.

    Args:
        node: AST node representing the called object.

    Returns:
        str or None: Full function name, or None if it cannot be identified.
    """

    if isinstance(node, ast.Name):
        return node.id

    elif isinstance(node, ast.Attribute):
        parent = get_call_name(node.value)

        if parent:
            return f"{parent}.{node.attr}"

    return None

def get_function_calls(function):
    """
    Find unique function calls within a function body.

    Args:
        function: AST function definition node.

    Returns:
        list: Unique function names in their order of appearance.
    """

    visitor = FunctionCallVisitor()

    for statement in function.body:
        visitor.visit(statement)

    return list(dict.fromkeys(
        call["name"] for call in visitor.calls
    ))

def get_call_details(function, all_functions):
    """
    Identify function calls and resolve their definitions.

    Separates the invocation style from the dependency origin.
    """

    visitor = FunctionCallVisitor()

    for statement in function.body:
        visitor.visit(statement)

    call_details = []

    for call in visitor.calls:

        name = call["name"]

        target = resolve_function_call(
            function,
            name,
            all_functions
        )

        # Determine the dependency origin.
        if target:
            dependency_type = "internal"

        elif (
            call["call_kind"] == "function"
            and hasattr(builtins, name)
        ):
            dependency_type = "builtin"

        else:
            dependency_type = "unknown"

        call_details.append({
            "name": name,
            "call_kind": call["call_kind"],
            "type": dependency_type,
            "target": target.qualified_name if target else None
        })

    return call_details

def resolve_function_call(function, call_name, all_functions):
    """
    Resolve a function call to its corresponding function definition.

    Supports:
        - Module-level function calls.
        - Recursive function calls.
        - Nested function calls.
        - Calls between functions in the same lexical scope.
        - Explicit self and cls method calls.
        - Explicit class-qualified calls.

    Does not assume that bare function calls inside classes
    automatically refer to class methods.
    """

    function_map = {
        item.qualified_name: item
        for item in all_functions
    }

    # Handle explicit self.method() and cls.method() calls.
    parts = call_name.split(".")

    if (
        len(parts) == 2
        and parts[0] in ("self", "cls")
        and function.class_owner
    ):

        target_name = (
            f"{function.class_owner}.{parts[1]}"
        )

        return function_map.get(target_name)

    # Handle explicitly qualified calls such as Example.method().
    if "." in call_name:
        return function_map.get(call_name)

    # Build the lexical scope chain.
    scopes = []

    # The current function scope contains its nested definitions.
    if function.scope == "function":
        scopes.append(function.qualified_name)

    # Search enclosing function scopes.
    parent = function.parent

    while parent:

        parent_function = function_map.get(parent)

        # Class scopes are not enclosing lexical function scopes.
        if parent_function is None:
            break

        scopes.append(parent_function.qualified_name)
        parent = parent_function.parent

    # Finally, search the module-level namespace.
    scopes.append("")

    for scope in scopes:

        target_name = (
            f"{scope}.{call_name}"
            if scope else call_name
        )

        target = function_map.get(target_name)

        if target:
            return target

    return None

def get_parameters(function):
    """
    Extract detailed information about function parameters.

    Args:
        function: AST function node.

    Returns:
        list: Parameter information including names, types,
              default values and parameter kinds.
    """

    parameters = []

    args = function.args

    positional_args = args.posonlyargs + args.args

    defaults_start = len(positional_args) - len(args.defaults)

    for index, arg in enumerate(positional_args):

        default_index = index - defaults_start

        default = None

        if default_index >= 0:
            default = ast.unparse(args.defaults[default_index])

        parameters.append({
            "name": arg.arg,
            "kind": (
                "positional_only"
                if index < len(args.posonlyargs)
                else "positional_or_keyword"
            ),
            "annotation": ast.unparse(arg.annotation)
            if arg.annotation else None,
            "default": default
        })

    if args.vararg:
        parameters.append({
            "name": args.vararg.arg,
            "kind": "var_positional",
            "annotation": ast.unparse(args.vararg.annotation)
            if args.vararg.annotation else None,
            "default": None
        })

    for arg, default in zip(args.kwonlyargs, args.kw_defaults):

        parameters.append({
            "name": arg.arg,
            "kind": "keyword_only",
            "annotation": ast.unparse(arg.annotation)
            if arg.annotation else None,
            "default": ast.unparse(default)
            if default is not None else None
        })

    if args.kwarg:
        parameters.append({
            "name": args.kwarg.arg,
            "kind": "var_keyword",
            "annotation": ast.unparse(args.kwarg.annotation)
            if args.kwarg.annotation else None,
            "default": None
        })

    return parameters

class ReturnValueVisitor(ast.NodeVisitor):
    """
    AST visitor that collects return statements
    while preserving their source order.
    """

    def __init__(self):
        self.return_values = []

    def visit_Return(self, node):
        if node.value is None:
            self.return_values.append(None)
        else:
            self.return_values.append(ast.unparse(node.value))

    def visit_FunctionDef(self, node):
        pass

    def visit_AsyncFunctionDef(self, node):
        pass

    def visit_Lambda(self, node):
        pass

def get_return_values(function):
    """
    Extract return statements from a function
    in their source order.

    Args:
        function: AST function node.

    Returns:
        list: Return expressions found in the function.
    """

    visitor = ReturnValueVisitor()

    for statement in function.body:
        visitor.visit(statement)

    return visitor.return_values

def get_dependencies(function, all_functions):
    """
    Identify dependencies on other functions
    defined in the analyzed source file.

    Args:
        function: AST function node.
        all_functions: List of all discovered function nodes.

    Returns:
        list: Qualified names of resolved function dependencies.
    """

    visitor = FunctionCallVisitor()

    for statement in function.body:
        visitor.visit(statement)

    dependencies = []

    for call in visitor.calls:

        target = resolve_function_call(
            function,
            call["name"],
            all_functions
        )

        if target and target.qualified_name not in dependencies:
            dependencies.append(target.qualified_name)

    return dependencies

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

def classify_import(module, local_modules=None):
    """
    Classify an imported module by its origin.

    Args:
        module: Name of the imported module.
        local_modules: Set of local project module names.

    Returns:
        str: Module category.
    """

    if not module:
        return "local"

    root_module = module.split(".")[0]

    if root_module in sys.stdlib_module_names:
        return "standard_library"

    if local_modules and root_module in local_modules:
        return "local"

    return "third_party"

def find_imports(source, local_modules=None):
    """
    Find all imports in Python source code.

    Args:
        source: Python source code as string.

    Returns:
        List of dictionaries containing import information.
    """

    tree = ast.parse(source)
    imports = []

    for node in ast.walk(tree):

        if isinstance(node, ast.Import):

            for alias in node.names:

                imports.append({
                    "module": alias.name,
                    "name": None,
                    "alias": alias.asname,
                    "type": "direct",
                    "lineno": node.lineno,
                    "category": classify_import(alias.name, local_modules),
                })

        elif isinstance(node, ast.ImportFrom):

            for alias in node.names:

                imports.append({
                    "module": node.module,
                    "name": alias.name,
                    "alias": alias.asname,
                    "type": "from",
                    "lineno": node.lineno,
                    "level": node.level,
                    "is_relative": node.level > 0,
                    "category": (
                        "local"
                        if node.level > 0
                        else classify_import(node.module, local_modules)
                    ),
                })

    imports.sort(key=lambda item: item["lineno"])

    return imports

def find_local_modules(file_path):
    """
    Find local Python modules in the directory of a source file.

    Args:
        file_path: Path to the Python source file.

    Returns:
        Set of local module names.
    """

    directory = Path(file_path).parent
    local_modules = set()

    for item in directory.iterdir():

        if item.is_file() and item.suffix == ".py":
            local_modules.add(item.stem)

        elif item.is_dir() and (item / "__init__.py").exists():
            local_modules.add(item.name)

    return local_modules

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
# Classes
def find_classes(source):
    """
    Find all class definitions and collect basic information.

    Args:
        source: Python source code as string.

    Returns:
        List of dictionaries containing class information.
    """

    tree = ast.parse(source)
    classes = []

    def get_base_name(base):
        """
        Get the name of a parent class.
        """

        return ast.unparse(base)

    def visit_class(node, parent_name=None):
        """
        Process a class definition, including nested classes.
        """

        qualified_name = (
            f"{parent_name}.{node.name}"
            if parent_name
            else node.name
        )

        class_info = {
            "name": node.name,
            "qualified_name": qualified_name,
            "lineno": node.lineno,
            "bases": [
                get_base_name(base)
                for base in node.bases
            ],
            "parent_classes": [],
            "external_bases": [],
            "methods": get_class_methods(node),
            "attributes": get_class_attributes(node),
            "instance_attributes": get_instance_attributes(node),
            "nested_classes": []
        }

        classes.append(class_info)

        for child in node.body:
            if isinstance(child, ast.ClassDef):
                class_info["nested_classes"].append(child.name)
                visit_class(child, qualified_name)

    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            visit_class(node)
    # Identify internal and external parent classes.
    class_names = {
        class_info["name"]
        for class_info in classes
    }

    qualified_class_names = {
        class_info["qualified_name"]
        for class_info in classes
    }

    for class_info in classes:
        for base in class_info["bases"]:
            if (
                base in class_names
                or base in qualified_class_names
            ):
                class_info["parent_classes"].append(base)
            else:
                class_info["external_bases"].append(base)
    return classes

def get_attribute_names(target):
    """
    Extract attribute names from an assignment target.
    """

    if isinstance(target, ast.Name):
        return [target.id]

    if isinstance(target, (ast.Tuple, ast.List)):
        names = []

        for element in target.elts:
            names.extend(get_attribute_names(element))

        return names

    return []

def get_class_attributes(node):

    """
    Find class-level attributes.
    """

    attributes = []

    for child in node.body:

        if isinstance(child, ast.Assign):
            for target in child.targets:
                attributes.extend(get_attribute_names(target))

        elif isinstance(child, ast.AnnAssign):
            attributes.extend(get_attribute_names(child.target))

    return attributes

def get_instance_attributes(node):
    """
    Find instance attributes assigned through self.
    """

    attributes = []

    for method in node.body:
        if not isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue

        for child in ast.walk(method):
            if isinstance(child, ast.Assign):
                targets = child.targets

            elif isinstance(child, ast.AnnAssign):
                targets = [child.target]

            elif isinstance(child, ast.AugAssign):
                targets = [child.target]

            else:
                continue

            for target in targets:
                if (
                    isinstance(target, ast.Attribute)
                    and isinstance(target.value, ast.Name)
                    and target.value.id == "self"
                ):
                    if target.attr not in attributes:
                        attributes.append(target.attr)

    return attributes

def get_class_methods(node):
    """
    Find methods defined directly inside a class.
    """

    methods = []

    for child in node.body:
        if not isinstance(
            child,
            (ast.FunctionDef, ast.AsyncFunctionDef)
        ):
            continue

        parameters = [
            arg.arg
            for arg in child.args.posonlyargs + child.args.args
        ]

        decorators = [
            ast.unparse(decorator)
            for decorator in child.decorator_list
        ]

        method_type = "instance"

        if "classmethod" in decorators:
            method_type = "class"

        elif "staticmethod" in decorators:
            method_type = "static"

        methods.append({
            "name": child.name,
            "lineno": child.lineno,
            "parameters": parameters,
            "decorators": decorators,
            "type": method_type,
            "is_special": (
                child.name.startswith("__")
                and child.name.endswith("__")
            )
        })

    return methods
