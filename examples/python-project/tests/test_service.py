import unittest

from src.example_app import Greeter


class GreeterTests(unittest.TestCase):
    def test_greet(self) -> None:
        self.assertEqual(Greeter().greet("Ada"), "Hello, Ada!")
