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