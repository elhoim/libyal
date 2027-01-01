"""Tests for the test and tool options."""

import unittest

from yaldevtools import options

from tests import test_lib


class OptionsTest(test_lib.BaseTestCase):
    """Test and tool options tests."""

    def testInitialize(self):
        """Tests the __init__ function."""
        test_options = options.Options()
        self.assertEqual(vars(test_options), {})


if __name__ == "__main__":
    unittest.main()
