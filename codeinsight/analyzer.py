from pathlib import Path
import ast

def load_source(file_path):
    """
    Load Python source code from a file.

    Args:
        file_path: Path to the Python file.

    Returns:
        str: Source code.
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