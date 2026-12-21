import ast
import builtins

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