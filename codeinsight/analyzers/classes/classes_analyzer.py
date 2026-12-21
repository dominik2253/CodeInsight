import ast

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
