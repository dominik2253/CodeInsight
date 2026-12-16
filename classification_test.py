
def regular_function():
    pass


async def async_function():
    pass


def outer_function():

    def nested_function():
        pass

    return nested_function()


class Calculator:

    def add(self, a, b):
        return a + b

    @staticmethod
    def multiply(a, b):
        return a * b

    @classmethod
    def create(cls):
        return cls()

    async def async_method(self):
        return self.add(1, 2)
    
def helper():
    return 10


def process():
    value = helper()
    return len([value])


class Calculator:

    def add(self):
        return 10

    def calculate(self):
        return self.add()