from collections import Counter
from itertools import combinations
from pathlib import Path
from time import perf_counter
import argparse
from common import parse_transaction, candidates, save_result, save_json

def mine(transactions, min_count):
    started = perf_counter()
    counts = Counter((item,) for tx in transactions for item in tx)
    frequent = {x:n for x,n in counts.items() if n >= min_count}
    result = dict(frequent)
    levels = [{'k':1,'candidates':len(counts),'frequent':len(frequent)}]
    k = 2
    while frequent:
        cand = set(candidates(frequent, k))
        if not cand:
            break
        counts = Counter(s for tx in transactions for s in combinations(tx,k) if s in cand)
        frequent = {s:counts[s] for s in cand if counts[s] >= min_count}
        result.update(frequent)
        levels.append({'k':k,'candidates':len(cand),'frequent':len(frequent)})
        k += 1
    return result, levels, perf_counter()-started

if __name__ == '__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('input');ap.add_argument('output');ap.add_argument('--denominator', type=int,default=5)
    args=ap.parse_args()
    if args.denominator <= 0: ap.error('denominator must be positive')
    tx=[t for line in Path(args.input).read_text(encoding='utf-8').splitlines() if (t:=parse_transaction(line))]
    if not tx: ap.error('dataset contains no nonempty transactions')
    minimum=(len(tx)+args.denominator-1)//args.denominator
    result,levels,seconds=mine(tx,minimum)
    save_result(args.output,result)
    save_json(args.output+'.json', {'transactions':len(tx),'min_count':minimum,'levels':levels,
        'frequent_total':len(result),'mining_seconds':seconds,'input_preloaded':True})
    print(f'SERIAL transactions={len(tx)} frequent={len(result)} seconds={seconds:.6f}', flush=True)
