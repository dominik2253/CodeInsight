from codeinsight.analyzer import format_structure_tree

def generate_report(analysis_result):
    """
    Generate a readable text report from analysis results.

    Args:
        analysis_result: Results returned by analyze_source().

    Returns:
        str: Formatted analysis report.
    """
    structure_tree = analysis_result.get("structure_tree")
    # Extract general information.
    file_name = analysis_result["file"]
    functions = analysis_result["functions"]
    dependency_graph = analysis_result["dependency_graph"]
    cycles = analysis_result["cycles"]

    # Count analyzed elements.
    function_count = len(functions)
    dependency_count = len(dependency_graph["dependencies"])
    cycle_count = len(cycles)

    # Build report header.
    report = []

    report.append("=" * 50)
    report.append("CODEINSIGHT ANALYSIS REPORT")
    report.append("=" * 50)

    report.append(f"File: {file_name}")
    report.append(f"Functions found: {function_count}")
    report.append(f"Dependencies found: {dependency_count}")
    report.append(f"Cycles detected: {cycle_count}")

    # Add import analysis.
    report.append("")
    report.append("=" * 50)
    report.append("IMPORT ANALYSIS")
    report.append("=" * 50)

    imports = analysis_result.get("imports", [])

    if not imports:
        report.append("No imports found.")
    else:
        import_categories = {
            "standard_library": "STANDARD LIBRARY",
            "third_party": "THIRD PARTY",
            "local": "LOCAL MODULES",
        }

        for category, title in import_categories.items():
            category_imports = [
                item for item in imports
                if item["category"] == category
            ]

            if not category_imports:
                continue

            report.append("")
            report.append(title)

            for item in category_imports:
                module = item["module"]
                name = item["name"]
                alias = item["alias"]
                import_type = item["type"]
                line = item["lineno"]

                if import_type == "from":
                    import_text = f"from {module} import {name}"
                else:
                    import_text = f"import {module}"

                if alias:
                    import_text += f" as {alias}"

                report.append(f"  {import_text} (Line: {line})")

    # Add function overview.
    report.append("")
    report.append("=" * 50)
    report.append("FUNCTION OVERVIEW")
    report.append("=" * 50)

    for function in functions:
        report.append("")
        report.append(f"Name: {function['qualified_name']}")
        report.append(f"Type: {function['type']}")
        report.append(f"Line: {function['line']}")
        report.append(f"Scope: {function['scope']}")

        parameters = function["parameters"]

        if parameters:
            parameter_names = [
                parameter["name"]
                for parameter in parameters
            ]
            report.append(f"Parameters: {', '.join(parameter_names)}")
        else:
            report.append("Parameters: None")

        # Return values
        return_values = function["return_values"]

        if return_values:
            report.append(
                f"Returns: {', '.join(return_values)}"
            )
        else:
            report.append("Returns: None")
        
        # Function calls
        calls = function["calls"]

        if calls:
            report.append(f"Calls: {', '.join(calls)}")
        else:
            report.append("Calls: None")


    # Add dependency analysis.
    report.append("")
    report.append("=" * 50)
    report.append("DEPENDENCY ANALYSIS")
    report.append("=" * 50)

    for dependency in dependency_graph["dependencies"]:
        source = dependency["source"]
        name = dependency["name"]
        dependency_type = dependency["type"]

        report.append(
            f"{source} -> {name} ({dependency_type})"
        )

    # Add cycle analysis.
    report.append("")
    report.append("=" * 50)
    report.append("DETECTED CYCLES")
    report.append("=" * 50)

    if cycles:
        for cycle in cycles:
            report.append(" -> ".join(cycle))
    else:
        report.append("No cycles detected.")

    # Add source code structure.
    report.append("")
    report.append("=" * 50)
    report.append("SOURCE CODE STRUCTURE")
    report.append("=" * 50)

    if structure_tree:
        structure_output = format_structure_tree(structure_tree)
        report.append(structure_output)
    else:
        report.append("Structure tree not available.")

    return "\n".join(report)

def save_report(report, output_path):
    """
    Save the generated report to a text file.

    Args:
        report: Formatted report text.
        output_path: Destination path for the report.
    """
    with open(output_path, "w", encoding="utf-8") as file:
        file.write(report)

