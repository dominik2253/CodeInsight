
def process():
    return "global"


class DataProcessor:

    def process(self):
        return "class"

    def calculate(self):
        return self.process()


def calculate_data(data):

    def clean_data(data):
        return [x for x in data if x > 0]

    def calculate_average(data):
        return sum(data) / len(data)

    cleaned = clean_data(data)

    return calculate_average(cleaned)
