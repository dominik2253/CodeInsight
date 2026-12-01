def calculate(a, b):
    """Calculate the sum of two numbers."""
    result = helper(a)
    return max(result, b)


def helper(value):
    """Multiply value by two."""
    return value * 2


def greet(name):
    """Print a greeting."""
    print(f"Hello {name}")
    print(f"Welcome {name}")


async def download_data(url):
    """Download data from a URL."""
    pass