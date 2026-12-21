from pathlib import Path
import ast
import sys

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