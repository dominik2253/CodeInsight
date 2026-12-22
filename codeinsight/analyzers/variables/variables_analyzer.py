
import ast

FUNCTION_TYPES = (ast.FunctionDef, ast.AsyncFunctionDef)
COMPREHENSION_TYPES = (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)
NESTED_TYPES = FUNCTION_TYPES + (ast.Lambda, ast.ClassDef) + COMPREHENSION_TYPES

MODULE_SCOPE = "<module>"

ASSIGNMENT_TYPES = {
    "store": "assignment",
    "aug": "augmented_assignment",
    "decl": "annotation",
}
USAGE_TYPES = {
    "load": "read",
    "aug": "augmented_read",
    "del": "delete",
}


def _event(name, line, kind):
    return {"name": name, "line": line, "kind": kind}


def _collect_scope(root_nodes):
    """Projde vlastní scope (bez těla vnořených scope).

    Vrací události (store/aug/decl/load/del), vnořené scope uzly
    a deklarace global/nonlocal.
    """
    events = []
    nested = []
    declarations = {}  # name -> (classification, line)

    def visit(node):
        if isinstance(node, FUNCTION_TYPES + (ast.Lambda,)):
            # Dekorátory a výchozí hodnoty patří do vnějšího scope.
            for decorator in getattr(node, "decorator_list", []):
                visit(decorator)
            for default in node.args.defaults + node.args.kw_defaults:
                if default is not None:
                    visit(default)
            nested.append(node)
            return

        if isinstance(node, ast.ClassDef):
            for expression in node.decorator_list + node.bases:
                visit(expression)
            for keyword in node.keywords:
                visit(keyword.value)
            nested.append(node)
            return

        if isinstance(node, COMPREHENSION_TYPES):
            nested.append(node)
            return

        if isinstance(node, (ast.Global, ast.Nonlocal)):
            classification = "global" if isinstance(node, ast.Global) else "nonlocal"
            for name in node.names:
                declarations.setdefault(name, (classification, node.lineno))
            return

        if isinstance(node, ast.AugAssign):
            # `a += 1` je zápis i čtení.
            target = node.target
            if isinstance(target, ast.Name):
                events.append(_event(target.id, target.lineno, "aug"))
            elif _is_attribute_of_name(target):
                events.append(_event(_dotted(target), target.lineno, "aug"))
                visit(target.value)
            else:
                visit(target)
            visit(node.value)
            return

        if isinstance(node, ast.AnnAssign) and node.value is None:
            # `x: int` bez hodnoty je jen deklarace, ne přiřazení.
            if isinstance(node.target, ast.Name):
                events.append(_event(node.target.id, node.target.lineno, "decl"))
            else:
                visit(node.target)
            return

        if isinstance(node, ast.Name):
            events.append(_event(node.id, node.lineno, _kind_of(node.ctx)))
            return

        if _is_attribute_of_name(node):
            events.append(_event(_dotted(node), node.lineno, _kind_of(node.ctx)))
            visit(node.value)
            return

        for child in ast.iter_child_nodes(node):
            visit(child)

    for root in root_nodes:
        visit(root)

    return events, nested, declarations


def _kind_of(context):
    if isinstance(context, ast.Store):
        return "store"
    if isinstance(context, ast.Del):
        return "del"
    return "load"


def _is_attribute_of_name(node):
    return isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name)


def _dotted(node):
    return f"{node.value.id}.{node.attr}"


def _parameter_names(node):
    arguments = node.args
    names = [
        argument.arg
        for argument in (
            arguments.posonlyargs + arguments.args + arguments.kwonlyargs
        )
    ]
    if arguments.vararg:
        names.append(arguments.vararg.arg)
    if arguments.kwarg:
        names.append(arguments.kwarg.arg)
    return names


def _scope_roots(node):
    if isinstance(node, ast.Module):
        return node.body
    if isinstance(node, FUNCTION_TYPES + (ast.ClassDef,)):
        return node.body
    if isinstance(node, ast.Lambda):
        return [node.body]
    return list(ast.iter_child_nodes(node))  # comprehension


def _local_names(node, events, declarations):
    names = set()
    if isinstance(node, FUNCTION_TYPES + (ast.Lambda,)):
        names.update(_parameter_names(node))
    for event in events:
        if event["kind"] in ("store", "aug", "decl") and "." not in event["name"]:
            names.add(event["name"])
    return names - set(declarations)


def _free_events(node):
    """Události, které vnořený scope posílá ven (nejsou jeho lokální)."""
    events, nested, declarations = _collect_scope(_scope_roots(node))
    local_names = _local_names(node, events, declarations)

    free = [
        event for event in events
        if "." not in event["name"] and event["name"] not in local_names
    ]
    for child in nested:
        free.extend(
            event for event in _free_events(child)
            if event["name"] not in local_names
        )
    return free


def _build_variable(name, classification, scope, defined_line, own_events,
                    outer_events, parameter_line=None):
    assignments = []
    usages = []

    if parameter_line is not None:
        assignments.append({"line": parameter_line, "type": "assignment"})

    for event in own_events + outer_events:
        if event["name"] != name:
            continue
        kind = event["kind"]
        if kind in ASSIGNMENT_TYPES:
            assignments.append({
                "line": event["line"],
                "type": ASSIGNMENT_TYPES[kind],
            })
        if kind in USAGE_TYPES:
            usages.append({
                "line": event["line"],
                "type": USAGE_TYPES[kind],
            })

    if not assignments:
        assignments_line = defined_line
    else:
        assignments_line = assignments[0]["line"]

    return {
        "name": name,
        "classification": classification,
        "scope": scope,
        "defined_at": assignments_line,
        "assignments": assignments,
        "usages": sorted(usages, key=lambda item: item["line"]),
    }


def _analyze_scope(node, scope_name, module_level=False):
    """Vrátí proměnné jednoho scope (funkce nebo modulu)."""
    events, nested, declarations = _collect_scope(_scope_roots(node))
    local_names = _local_names(node, events, declarations)

    # Události z vnořených scope, které sahají do tohoto scope.
    outer_events = []
    for child in nested:
        outer_events.extend(_free_events(child))

    variables = []

    if module_level:
        # Modul vlastní i proměnné zapsané přes `global` z funkcí.
        names = set(local_names)
        names.update(
            event["name"] for event in outer_events
            if event["kind"] in ("store", "aug")
        )
        outer = outer_events
        classification = "module"
        ordered = _in_order(names, events + outer_events)
        for name in ordered:
            variables.append(_build_variable(
                name, classification, scope_name, 0, events, outer,
            ))
    else:
        parameters = _parameter_names(node)
        parameter_set = set(parameters)
        function_outer = [
            event for event in outer_events
            if event["name"] in local_names or event["name"] in declarations
        ]

        for name in parameters:
            variables.append(_build_variable(
                name, "parameter", scope_name, node.lineno,
                events, function_outer, parameter_line=node.lineno,
            ))

        others = (local_names - parameter_set) | set(declarations)
        # Parametr, který se v těle znovu přiřadí, už je uvedený výše.
        others -= parameter_set
        for name in _in_order(others, events + function_outer):
            classification = (
                declarations[name][0] if name in declarations else "local"
            )
            variables.append(_build_variable(
                name, classification, scope_name,
                declarations[name][1] if name in declarations else node.lineno,
                events, function_outer,
            ))

    # Atributy (`self.v = 1`) hledáme jen v rámci jednoho scope.
    attribute_names = {
        event["name"] for event in events
        if "." in event["name"] and event["kind"] in ("store", "aug")
    }
    for name in _in_order(attribute_names, events):
        variables.append(_build_variable(
            name, "attribute", scope_name, node.lineno, events, [],
        ))

    return variables


def _in_order(names, events):
    """Seřadí jména podle prvního výskytu v kódu."""
    first_line = {}
    for event in events:
        if event["name"] in names:
            first_line.setdefault(event["name"], event["line"])
    return sorted(names, key=lambda name: (first_line.get(name, 0), name))


def analyze_variables(source):
    tree = ast.parse(source)

    # Proměnné na úrovni modulu.
    variables = _analyze_scope(tree, MODULE_SCOPE, module_level=True)

    # Každá funkce (i vnořená, metody, async) se analyzuje zvlášť.
    for function in ast.walk(tree):
        if isinstance(function, FUNCTION_TYPES):
            variables.extend(_analyze_scope(function, function.name))

    return variables