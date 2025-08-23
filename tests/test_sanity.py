import unittest

class TestSanity(unittest.TestCase):
 
    def setUp(self):
        pass
 
    def test_numbers(self):
        self.assertEqual(1, 1)
 
    def test_strings(self):
        self.assertEqual('aaa','aaa')
 
if __name__ == '__main__':
    unittest.main()