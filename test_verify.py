from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from verify import compare


class Restore(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.a, self.b = (Path(tmp.name) / x for x in ('a', 'b'))
        for root in (self.a, self.b):
            (root / 'docs').mkdir(parents=True)
            (root / 'docs/data').write_bytes(b'123')

    def test_equal(self):
        self.assertEqual(compare(self.a, self.b), [])

    def test_same_size(self):
        (self.b / 'docs/data').write_bytes(b'124')
        self.assertEqual(compare(self.a, self.b), [('changed', 'docs/data')])

    def test_rename(self):
        (self.b / 'docs/data').rename(self.b / 'other')
        self.assertEqual(compare(self.a, self.b), [('missing', 'docs/data'), ('extra', 'other')])

    def test_overlap(self):
        for dest in (self.a, self.a / 'docs'):
            with self.assertRaises(ValueError):
                compare(self.a, dest)

    def test_empty_reference(self):
        (self.a / 'docs/data').unlink()
        with self.assertRaises(ValueError):
            compare(self.a, self.b)
