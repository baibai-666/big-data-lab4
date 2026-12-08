"""Shared input rules, Apriori candidate generation and canonical output."""
from itertools import combinations
from pathlib import Path
import csv
import json

def parse_transaction(line):
    # A product is counted at most once in each basket; blank lines are ignored.
    return tuple(sorted(set(line.strip().split())))

def candidates(previous, k):
    previous = set(previous)
    items = sorted(previous)
    result = set()
    for i, a in enumerate(items):
        for b in items[i + 1:]:
            if a[:-1] != b[:-1]:
                continue
            merged = tuple(sorted(set(a) | set(b)))
            if len(merged) == k and all(s in previous for s in combinations(merged, k-1)):
                result.add(merged)
    return sorted(result)

def save_result(path, counts):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['itemset', 'count'])
        for itemset in sorted(counts, key=lambda x: (len(x), x)):
            writer.writerow([' '.join(itemset), counts[itemset]])

def save_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
