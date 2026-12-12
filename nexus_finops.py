"""Local usage reconciliation. Estimates from explicit rates, never an invoice."""
from decimal import Decimal, localcontext
from usage_budget import estimate, rate, money, FIELDS
from nexus_memory import identifier


def reconcile(events, rates, budget_usd):
    """Each unique attempt belongs to a task. Unknown usage prevents complete cost claims."""
    if not isinstance(events, list) or len(events) > 10000:
        raise ValueError('Invalid events')
    # Validate rates and budget even if all records are unknown.
    estimate({'rates': rates, 'usage': [], 'budget_usd': budget_usd})
    usage, seen, completed, tasks = [], set(), set(), set()
    unknown = 0
    for event in events:
        if not isinstance(event, dict) or set(event) != {'attempt_id','task_id','model','status',*FIELDS}:
            raise ValueError('Invalid attempt fields')
        attempt, task = identifier(event['attempt_id']), identifier(event['task_id'])
        if attempt in seen or event['status'] not in ('succeeded','failed') or not isinstance(event['model'],str) or event['model'] not in rates:
            raise ValueError('Invalid or duplicate attempt')
        seen.add(attempt); tasks.add(task)
        if event['status']=='succeeded': completed.add(task)
        for k in FIELDS:
            v=event[k]
            if v is not None and (type(v) is not int or not 0 <= v <= 10**12): raise ValueError('Invalid token count')
        if event['input_tokens'] is not None and event['cached_input_tokens'] is not None and event['cached_input_tokens'] > event['input_tokens']:
            raise ValueError('Cached tokens exceed input')
        if any(event[k] is None for k in FIELDS): unknown+=1; continue
        usage.append({k:event[k] for k in ('model',*FIELDS)})
    report=estimate({'rates':rates,'usage':usage,'budget_usd':budget_usd})
    # Compute unrounded numerator for cost per successful task.
    with localcontext() as ctx:
        ctx.prec=60
        total=sum(((r['input_tokens']-r['cached_input_tokens'])*rate(rates[r['model']]['input_tokens'])+r['cached_input_tokens']*rate(rates[r['model']]['cached_input_tokens'])+r['output_tokens']*rate(rates[r['model']]['output_tokens']))/Decimal(1000000) for r in usage)
        per=money(total/len(completed)) if completed and not unknown else None
    return {'scope':'caller supplied rates; estimated, not invoiced or enforced','attempts':len(events),'tasks':len(tasks),'successful_tasks':len(completed),'unknown_usage_attempts':unknown,'complete':unknown==0,'known_cost_usd':report['estimated_total_usd'],'total_cost_usd':report['estimated_total_usd'] if not unknown else None,'cost_per_successful_task_usd':per,'budget_status':'over_budget' if report['over_budget'] else 'unknown' if unknown else 'within_budget'}
