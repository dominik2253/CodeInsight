from codeinsight.analyzer import (
    find_imports,
    find_local_modules,
)

def test_find_imports_single_direct_import():
    source = "import os"

    result = find_imports(source)

    assert len(result) == 1
    assert result[0]["module"] == "os"
    assert result[0]["name"] is None
    assert result[0]["alias"] is None
    assert result[0]["type"] == "direct"
    assert result[0]["lineno"] == 1


def test_find_imports_multiple_direct_imports():
    source = """
import os
import sys
"""

    result = find_imports(source)

    assert len(result) == 2
    assert result[0]["module"] == "os"
    assert result[1]["module"] == "sys"


def test_find_imports_direct_import_alias():
    source = "import numpy as np"

    result = find_imports(source)

    assert len(result) == 1
    assert result[0]["module"] == "numpy"
    assert result[0]["alias"] == "np"


def test_find_imports_from_import():
    source = "from pathlib import Path"

    result = find_imports(source)

    assert len(result) == 1
    assert result[0]["module"] == "pathlib"
    assert result[0]["name"] == "Path"
    assert result[0]["type"] == "from"


def test_find_imports_multiple_names():
    source = "from collections import defaultdict, Counter"

    result = find_imports(source)

    assert len(result) == 2
    assert result[0]["name"] == "defaultdict"
    assert result[1]["name"] == "Counter"


def test_find_imports_empty():
    source = """
def calculate():
    return 10
"""

    result = find_imports(source)

    assert result == []


def test_find_imports_multiple_modules_on_one_line():
    source = "import os, sys"

    result = find_imports(source)

    assert len(result) == 2
    assert result[0]["module"] == "os"
    assert result[1]["module"] == "sys"


def test_find_imports_relative_import():
    source = "from .utils import helper"

    result = find_imports(source)

    assert len(result) == 1
    assert result[0]["module"] == "utils"
    assert result[0]["name"] == "helper"


def test_find_imports_wildcard():
    source = "from module import *"

    result = find_imports(source)

    assert len(result) == 1
    assert result[0]["module"] == "module"
    assert result[0]["name"] == "*"


def test_find_imports_multiple_aliases():
    source = "from collections import defaultdict as dd, Counter as C"

    result = find_imports(source)

    assert len(result) == 2
    assert result[0]["name"] == "defaultdict"
    assert result[0]["alias"] == "dd"
    assert result[1]["name"] == "Counter"
    assert result[1]["alias"] == "C"


def test_find_imports_inside_function():
    source = """
def calculate():
    import math
    from pathlib import Path
"""

    result = find_imports(source)

    assert len(result) == 2
    assert result[0]["module"] == "math"
    assert result[1]["module"] == "pathlib"


def test_find_imports_relative_level():
    source = "from ..utils import helper"

    result = find_imports(source)

    assert result[0]["level"] == 2
    assert result[0]["is_relative"] is True


def test_find_imports_absolute_level():
    source = "from pathlib import Path"

    result = find_imports(source)

    assert result[0]["level"] == 0
    assert result[0]["is_relative"] is False

def test_classify_standard_library_import():
    source = "import os"

    result = find_imports(source)

    assert result[0]["category"] == "standard_library"


def test_classify_third_party_import():
    source = "import numpy"

    result = find_imports(source)

    assert result[0]["category"] == "third_party"


def test_classify_standard_library_from_import():
    source = "from pathlib import Path"

    result = find_imports(source)

    assert result[0]["category"] == "standard_library"


def test_classify_multiple_import_categories():
    source = """
import os
import requests
"""

    result = find_imports(source)

    assert result[0]["category"] == "standard_library"
    assert result[1]["category"] == "third_party"

def test_classify_local_import_automatically():
    source = "from codeinsight.analyzer import find_functions"
    result = find_imports(source, local_modules={"codeinsight"})

    assert result[0]["category"] == "local"

def test_classify_local_import_with_explicit_modules():
    source = "from codeinsight.analyzer import find_functions"
    result = find_imports(source, local_modules={"codeinsight"})

    assert result[0]["category"] == "local"

def test_find_local_modules(tmp_path):
    helper_file = tmp_path / "helpers.py"
    helper_file.write_text("")

    source_file = tmp_path / "example.py"
    source_file.write_text("")

    result = find_local_modules(source_file)

    assert "helpers" in result;
