"""Estimate model token costs using caller-provided hypothetical USD rates."""
import argparse
import json
import re
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext
from pathlib import Path

FIELDS = ('input_tokens', 'cached_input_tokens', 'output_tokens')


def rate(value):
    if not isinstance(value, str) or not re.fullmatch(r'[0-9]{1,7}(?:\.[0-9]{1,12})?', value, re.ASCII):
        raise ValueError('rate must be a decimal string')
    try:
        number = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError('invalid decimal rate') from exc
    if not number.is_finite() or not 0 <= number <= 1000000 or number.as_tuple().exponent < -12:
        raise ValueError('rate out of bounds')
    return number


def money(value):
    return format(value.quantize(Decimal('0.000001'), rounding=ROUND_HALF_UP), 'f')


def estimate(payload):
    if not isinstance(payload, dict) or set(payload) != {'rates', 'usage', 'budget_usd'}:
        raise ValueError('invalid input fields')
    rates, usage = payload['rates'], payload['usage']
    if not isinstance(rates, dict) or not 1 <= len(rates) <= 1000 or not isinstance(usage, list) or len(usage) > 100000:
        raise ValueError('invalid rates or usage')
    with localcontext() as ctx:
        ctx.prec = 60
        budget = rate(payload['budget_usd'])
        parsed = {}
        for model, values in rates.items():
            if not isinstance(model, str) or not model.strip() or len(model) > 128 or not isinstance(values, dict) or set(values) != set(FIELDS):
                raise ValueError('invalid model rates')
            parsed[model] = {field: rate(values[field]) for field in FIELDS}
        totals = {model: Decimal(0) for model in parsed}
        for row in usage:
            if not isinstance(row, dict) or set(row) != {'model', *FIELDS}:
                raise ValueError('invalid usage fields')
            model = row['model']
            if not isinstance(model, str) or model not in parsed:
                raise ValueError('unknown model')
            if any(type(row[field]) is not int or not 0 <= row[field] <= 10**12 for field in FIELDS):
                raise ValueError('invalid token count')
            if row['cached_input_tokens'] > row['input_tokens']:
                raise ValueError('cached tokens exceed total input')
            uncached = row['input_tokens'] - row['cached_input_tokens']
            costs = (uncached * parsed[model]['input_tokens'] +
                     row['cached_input_tokens'] * parsed[model]['cached_input_tokens'] +
                     row['output_tokens'] * parsed[model]['output_tokens']) / Decimal(1000000)
            totals[model] += costs
        total = sum(totals.values(), Decimal(0))
        return {'currency': 'USD', 'records': len(usage), 'estimated_total_usd': money(total),
                'budget_usd': money(budget), 'over_budget': total > budget,
                'remaining_usd': money(budget - total),
                'by_model_usd': {m: money(v) for m, v in sorted(totals.items())}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    args = parser.parse_args()
    try:
        if not args.input.is_file():
            raise ValueError('regular file required')
        with args.input.open('rb') as handle:
            data = handle.read(8_000_001)
        if len(data) > 8_000_000:
            raise ValueError('input too large')
        print(json.dumps(estimate(json.loads(data)), indent=2))
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(2, f'Invalid input: {type(exc).__name__}\n')


if __name__ == '__main__':
    main()
