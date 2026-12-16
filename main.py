"""
from codeinsight.analyzer import analyze_source

result = analyze_source("example.py")

print("FILE:", result["file"])

print("\nFUNCTIONS:")
for function in result["functions"]:
    print(function)

print("\nDEPENDENCY GRAPH:")
print(result["dependency_graph"])

print("\nDETECTED CYCLES:")
if result["cycles"]:
    for cycle in result["cycles"]:
        print(" -> ".join(cycle))
else:
    print("No cycles detected.")
"""
from codeinsight.analyzer import analyze_source
from report import generate_report

result = analyze_source("example.py")

report = generate_report(result)

print(report)

report = generate_report(result)