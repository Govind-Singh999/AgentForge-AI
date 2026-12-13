import unittest
import test_nexus_v06 as harness

class FramingTests(unittest.TestCase):
    # Reuse the original HTTP harness, without inheriting its 19 test methods.
    setUp=harness.APITests.setUp
    tearDown=harness.APITests.tearDown
    raw=harness.APITests.raw
    def test_duplicate_top_level(self):
        status,_=self.raw('/v1/memory/put','{"ident":"x","text":"audit policy","consent":false,"consent":true}')
        self.assertEqual(status,400)
        self.assertFalse(self.c.call('memory/search',question='audit policy')['evidence'])
    def test_duplicate_nested(self):
        self.assertEqual(self.raw('/v1/evaluation/score','{"cases":[{"id":"x","actual":"no","actual":"yes","expected":"yes"}]}')[0],400)
    def test_valid_request(self):
        self.assertTrue(self.c.call('memory/put',ident='x',text='audit policy',consent=True)['stored'])

