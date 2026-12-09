import unittest
from usage_budget import estimate


def row(i=1000000, c=0, o=1000000, model='example-model'):
    return dict(model=model, input_tokens=i, cached_input_tokens=c, output_tokens=o)


def run(rows, budget='10', rates=None):
    return estimate({'rates': {'example-model': dict(input_tokens='2', cached_input_tokens='0.5', output_tokens='6')} if rates is None else rates, 'usage':rows, 'budget_usd':budget})


class UsageTests(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(run([row()])['estimated_total_usd'], '8.000000')

    def test_cached(self):
        self.assertEqual(run([row(c=500000)])['estimated_total_usd'], '7.250000')

    def test_zero(self):
        self.assertEqual(run([])['estimated_total_usd'], '0.000000')

    def test_budget_equal(self):
        self.assertFalse(run([row()], '8')['over_budget'])

    def test_budget_exceeded(self):
        self.assertTrue(run([row()], '7')['over_budget'])
        self.assertEqual(run([row()], '7')['remaining_usd'], '-1.000000')

    def test_multiple(self):
        self.assertEqual(run([row(), row()])['estimated_total_usd'], '16.000000')

    def test_multiple_models(self):
        rates = {m: dict(input_tokens='1', cached_input_tokens='0', output_tokens='2') for m in ('example-model','other')}
        r = run([row(), row(model='other')], rates=rates)
        self.assertEqual(r['by_model_usd'], {'example-model':'3.000000','other':'3.000000'})

    def test_cache_bound(self):
        with self.assertRaises(ValueError): run([row(c=1000001)])

    def test_invalid_tokens(self):
        for value in (-1, True, 1.5, 10**12+1):
            with self.subTest(value=value), self.assertRaises(ValueError): run([row(i=value)])

    def test_unknown_model(self):
        with self.assertRaises(ValueError): run([row(model='other')])

    def test_invalid_rate(self):
        for value in ('NaN','Infinity','-1','0.00000000000001','bad','0E+9999999','1e2',1):
            with self.subTest(value=value), self.assertRaises(ValueError): run([], value)

    def test_no_double_count(self):
        self.assertEqual(run([row(c=1000000,o=0)])['estimated_total_usd'], '0.500000')

    def test_round_after_sum(self):
        rates = {'example-model':dict(input_tokens='0.2',cached_input_tokens='0',output_tokens='0')}
        self.assertEqual(run([row(i=1,o=0)]*3,rates=rates)['estimated_total_usd'],'0.000001')

    def test_schema(self):
        with self.assertRaises(ValueError): run([dict(row(),extra='not allowed')])

    def test_large(self):
        r=run([row(i=10**12,o=10**12)])
        self.assertEqual(r['estimated_total_usd'],'8000000.000000')
