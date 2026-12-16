
class Calculator:

    def calculate(self, data):
        return self.process(data)

    def process(self, data):
        return sum(data)


def outer_function():

    def inner_function():
        return 10

    return inner_function()