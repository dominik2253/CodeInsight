from codeinsight.analyzer import load_source, validate_source


source = load_source("example.py")

if validate_source(source):
    print("Source code is valid!")