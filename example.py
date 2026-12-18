class Animal:

    def __init__(self, name):
        self.name = name

    def speak(self):
        def prepare_sound():
            return "sound"

        return prepare_sound()


class Dog(Animal):

    @staticmethod
    def identify():
        return "Dog"

    @classmethod
    def create(cls):
        return cls("Buddy")


def calculate(first, second):
    return first + second


async def fetch_data():
    pass