"""Bounded local model benchmark and quality-aware routing. Synthetic inputs only."""
import argparse
import json
import math
import statistics
from pathlib import Path
from nexus_runtime import local_generate
from nexus_eval_metrics import run as score_cases


def benchmark(models, cases, *, port=11434, timeout=10):
    if not isinstance(models, list) or not 1 <= len(models) <= 3 or any(not isinstance(m, str) or not m for m in models) or len(set(models)) != len(models):
        raise ValueError('One to three unique model names required')
    if not isinstance(cases, list) or not 1 <= len(cases) <= 12:
        raise ValueError('One to twelve synthetic cases required')
    ids = set()
    for c in cases:
        if not isinstance(c, dict) or set(c) != {'id', 'prompt', 'expected'} or any(not isinstance(v, str) or not v.strip() or len(v.encode()) > 4096 for v in c.values()) or c['id'] in ids:
            raise ValueError('Invalid or duplicate benchmark case')
        ids.add(c['id'])
    if type(port) is not int or not 1 <= port <= 65535 or not 0 < timeout <= 30:
        raise ValueError('Invalid connection settings')
    results = []
    for model in models:
        rows = []; completed = []; latencies = []; token_counts = []
        for case in cases:
            try:
                response = local_generate(model, case['prompt'], port=port, timeout=timeout)
                latency = response['latency_ms']
                if not isinstance(latency, (int, float)) or not math.isfinite(latency) or latency < 0:
                    raise ValueError('Invalid latency')
                metric = score_cases({'cases':[{'id':case['id'], 'actual':response['response'], 'expected':case['expected'], 'latency_ms':latency}]})['cases'][0]
                counts = [response.get('prompt_tokens'), response.get('output_tokens')]
                tokens = sum(counts) if all(type(n) is int and n >= 0 for n in counts) else None
                rows.append({'id':case['id'],'status':'completed','exact':metric['exact'],'f1':metric['f1'],'latency_ms':latency,'tokens':tokens})
                completed.append(metric); latencies.append(latency); token_counts.append(tokens)
            except (OSError, ValueError, RuntimeError, KeyError, TypeError, json.JSONDecodeError) as exc:
                rows.append({'id':case['id'],'status':'failed','error_type':type(exc).__name__})
        full = len(completed) == len(cases)
        results.append({'model':model,'completed':len(completed),'total':len(cases),'complete':full,'mean_f1':statistics.mean(r['f1'] for r in completed) if full else None,'exact_rate':statistics.mean(r['exact'] for r in completed) if full else None,'mean_latency_ms':statistics.mean(latencies) if full else None,'total_tokens':sum(token_counts) if full and all(n is not None for n in token_counts) else None,'cases':rows})
    return {'scope':'local endpoint observations; not independent benchmark or billing data','models':results}


def choose(report, *, min_f1=0.8, max_latency_ms=3000):
    if not 0 <= min_f1 <= 1 or not math.isfinite(max_latency_ms) or max_latency_ms <= 0:
        raise ValueError('Invalid routing threshold')
    candidates = [r for r in report['models'] if r['complete'] and r['mean_f1'] >= min_f1 and r['mean_latency_ms'] <= max_latency_ms]
    if not candidates:
        return {'status':'no_eligible_model','model':None}
    winner = min(candidates, key=lambda r:(r['mean_latency_ms'],-r['mean_f1'],r['model']))
    return {'status':'selected','model':winner['model'],'mean_f1':winner['mean_f1'],'mean_latency_ms':winner['mean_latency_ms']}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('dataset',type=Path); p.add_argument('--model',action='append',required=True)
    p.add_argument('--port',type=int,default=11434); p.add_argument('--timeout',type=float,default=10)
    args=p.parse_args()
    if args.dataset.stat().st_size > 65536: raise ValueError('Dataset too large')
    report=benchmark(args.model,json.loads(args.dataset.read_text()),port=args.port,timeout=args.timeout)
    report['routing']=choose(report)
    print(json.dumps(report,indent=2,allow_nan=False))
    return 0 if all(r['complete'] for r in report['models']) else 1

if __name__=='__main__': raise SystemExit(main())
