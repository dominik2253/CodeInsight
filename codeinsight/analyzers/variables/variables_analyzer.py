
import ast

def analyze_variables(source):
    tree = ast.parse(source)
    variables = []

    for function in ast.walk(tree):
        if not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue

        assigned_names = {}

        # Najdeme parametry funkce.
        parameter_names = {
            argument.arg
            for argument in (
                function.args.posonlyargs
                + function.args.args
                + function.args.kwonlyargs
            )
        }
        if function.args.vararg:
            parameter_names.add(function.args.vararg.arg)

        if function.args.kwarg:
            parameter_names.add(function.args.kwarg.arg)

        # Přidáme parametry mezi nalezené proměnné.
        for name in parameter_names:
            assigned_names.setdefault(name, []).append(function.lineno)

        # Najdeme všechna běžná přiřazení proměnných.
        for node in ast.walk(function):
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
                assigned_names.setdefault(node.id, []).append(node.lineno)

        # Zpracujeme nalezené proměnné.
        for name, assignment_lines in assigned_names.items():
            usages = []

            for node in ast.walk(function):
                if (
                    isinstance(node, ast.Name)
                    and isinstance(node.ctx, ast.Load)
                    and node.id == name
                ):
                    usages.append({
                        "line": node.lineno,
                        "type": "read",
                    })

            variables.append({
                "name": name,
                "classification": (
                "parameter" 
                if name in parameter_names else "local"
                ),
                "scope": function.name,
                "defined_at": assignment_lines[0],
                "assignments": [
                    {
                        "line": line,
                        "type": "assignment",
                    }
                    for line in assignment_lines
                ],
                "usages": sorted(usages, key=lambda item: item["line"]),
            })

    return variables