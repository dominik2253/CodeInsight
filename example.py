def calculate(data):
    cleaned = clean_data(data)
    return calculate_average(cleaned)


def clean_data(data):
    return data.strip()


def calculate_average(data):
    return sum(data) / len(data)