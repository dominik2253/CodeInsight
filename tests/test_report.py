from report import generate_report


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