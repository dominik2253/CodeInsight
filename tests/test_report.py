from report import (generate_report, save_report)


def test_generate_report_header():
    analysis_result = {
        "file": "example.py",
        "functions": [],
        "dependency_graph": {
            "functions": [],
            "dependencies": [],
        },
        "cycles": [],
    }

    report = generate_report(analysis_result)

    assert "CODEINSIGHT ANALYSIS REPORT" in report
    assert "File: example.py" in report
    assert "Functions found: 0" in report
    assert "Dependencies found: 0" in report
    assert "Cycles detected: 0" in report

def test_generate_report_function_overview():
    analysis_result = {
        "file": "example.py",
        "functions": [
            {
                "qualified_name": "calculate",
                "type": "regular",
                "line": 5,
                "scope": "module",
                "parameters": [
                    {"name": "price"},
                    {"name": "tax"},
                ],
                "return_values": ["total"],
                "calls": ["sum"],
            }
        ],
        "dependency_graph": {
            "functions": ["calculate"],
            "dependencies": [],
        },
        "cycles": [],
    }

    report = generate_report(analysis_result)

    assert "Name: calculate" in report
    assert "Type: regular" in report
    assert "Line: 5" in report
    assert "Scope: module" in report
    assert "Parameters: price, tax" in report
    assert "Returns: total" in report
    assert "Calls: sum" in report

def test_generate_report_dependencies():
    analysis_result = {
        "file": "example.py",
        "functions": [],
        "dependency_graph": {
            "functions": ["first", "second"],
            "dependencies": [
                {
                    "source": "first",
                    "target": "second",
                    "name": "second",
                    "type": "internal",
                },
            ],
        },
        "cycles": [],
    }

    report = generate_report(analysis_result)

    assert "DEPENDENCY ANALYSIS" in report
    assert "first -> second (internal)" in report

def test_generate_report_cycles():
    analysis_result = {
        "file": "example.py",
        "functions": [],
        "dependency_graph": {
            "functions": [],
            "dependencies": [],
        },
        "cycles": [
            ["first", "second", "third", "first"],
        ],
    }

    report = generate_report(analysis_result)

    assert "DETECTED CYCLES" in report
    assert "first -> second -> third -> first" in report

def test_generate_report_without_cycles():
    analysis_result = {
        "file": "example.py",
        "functions": [],
        "dependency_graph": {
            "functions": [],
            "dependencies": [],
        },
        "cycles": [],
    }

    report = generate_report(analysis_result)

    assert "No cycles detected." in report

def test_save_report(tmp_path):
    report = "CODEINSIGHT ANALYSIS REPORT\nFunctions found: 2"

    output_path = tmp_path / "report.txt"

    save_report(report, output_path)

    assert output_path.exists()

    saved_report = output_path.read_text(encoding="utf-8")

    assert saved_report == report

def test_generate_report_structure_tree():
    analysis_result = {
        "file": "example.py",
        "functions": [],
        "dependency_graph": {
            "functions": [],
            "dependencies": [],
        },
        "cycles": [],
        "structure_tree": {
            "name": "example.py",
            "type": "module",
            "children": [
                {
                    "name": "calculate",
                    "type": "function",
                    "children": [],
                }
            ],
        },
    }

    report = generate_report(analysis_result)

    assert "SOURCE CODE STRUCTURE" in report
    assert "example.py" in report
    assert "calculate" in report

def test_generate_report_without_structure_tree():
    analysis_result = {
        "file": "example.py",
        "functions": [],
        "dependency_graph": {
            "functions": [],
            "dependencies": [],
        },
        "cycles": [],
    }

    report = generate_report(analysis_result)

    assert "SOURCE CODE STRUCTURE" in report
    assert "Structure tree not available." in report

def test_generate_report_empty_structure_tree():
    analysis_result = {
        "file": "example.py",
        "functions": [],
        "dependency_graph": {
            "functions": [],
            "dependencies": [],
        },
        "cycles": [],
        "structure_tree": [],
    }

    report = generate_report(analysis_result)

    assert "Structure tree not available." in report


def test_generate_report_imports():
    analysis_result = {
        "file": "example.py",
        "functions": [],
        "dependency_graph": {
            "functions": [],
            "dependencies": [],
        },
        "cycles": [],
        "imports": [
            {
                "module": "os",
                "name": None,
                "alias": None,
                "type": "direct",
                "lineno": 1,
                "category": "standard_library",
            },
            {
                "module": "numpy",
                "name": None,
                "alias": "np",
                "type": "direct",
                "lineno": 2,
                "category": "third_party",
            },
            {
                "module": "helpers",
                "name": None,
                "alias": None,
                "type": "direct",
                "lineno": 3,
                "category": "local",
            },
        ],
    }

    report = generate_report(analysis_result)

    assert "IMPORT ANALYSIS" in report
    assert "STANDARD LIBRARY" in report
    assert "os" in report
    assert "THIRD PARTY" in report
    assert "numpy" in report
    assert "as np" in report
    assert "LOCAL MODULES" in report
    assert "helpers" in report


def test_generate_report_import_details():
    analysis_result = {
        "file": "example.py",
        "functions": [],
        "dependency_graph": {
            "functions": [],
            "dependencies": [],
        },
        "cycles": [],
        "imports": [
            {
                "module": "collections",
                "name": "Counter",
                "alias": "Count",
                "type": "from",
                "lineno": 5,
                "category": "standard_library",
            },
        ],
    }

    report = generate_report(analysis_result)

    assert "collections" in report
    assert "Counter" in report
    assert "as Count" in report
    assert "Line: 5" in report


def test_generate_report_without_imports():
    analysis_result = {
        "file": "example.py",
        "functions": [],
        "dependency_graph": {
            "functions": [],
            "dependencies": [],
        },
        "cycles": [],
    }

    report = generate_report(analysis_result)

    assert "IMPORT ANALYSIS" in report
    assert "No imports found." in report
