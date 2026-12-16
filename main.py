from codeinsight.analyzer import analyze_source
from report import generate_report, save_report


def main():
    """Run CodeInsight analysis and generate a report."""

    # Analyze source file
    result = analyze_source("example.py")

    # Generate formatted report
    report = generate_report(result)

    # Display report in terminal
    print(report)

    # Save report to file
    save_report(report, "report.txt")


if __name__ == "__main__":
    main()
