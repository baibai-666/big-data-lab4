"""Generate reproducible synthetic baskets; not real supermarket records."""
from pathlib import Path
import random
from common import save_json

ITEMS = ['milk','bread','eggs','butter','beer','diaper','rice','oil','tea','coffee','apple','yogurt']
def generate():
    rng = random.Random(20241208)
    rows = []
    for _ in range(30000):
        basket = {x for x in ITEMS if rng.random() < 0.08}
        if rng.random() < 0.40:
            basket.update(['milk','bread','eggs'])
        if rng.random() < 0.30:
            basket.update(['beer','diaper'])
        if rng.random() < 0.22:
            basket.update(['rice','oil'])
        if not basket:
            basket.add(rng.choice(ITEMS))
        rows.append(' '.join(sorted(basket)))
    Path('data').mkdir(exist_ok=True)
    Path('data/transactions.txt').write_text('\n'.join(rows)+'\n', encoding='utf-8')
    save_json('data/metadata.json', {'source':'synthetic, not real sales data','seed':20241208,
        'transactions':len(rows),'items':ITEMS,'support_numerator':1,'support_denominator':5})
    # Duplicate products, empty lines, and a count exactly at the threshold.
    Path('data/edge.txt').write_text('a a b\na b\na c\nb c\nc d\n\n', encoding='utf-8')
if __name__ == '__main__':
    generate()
