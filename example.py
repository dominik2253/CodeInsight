def clean_data(data):
    return [x for x in data if x > 0]


def calculate_average(data):
    cleaned = clean_data(data)
    return sum(cleaned) / len(cleaned)