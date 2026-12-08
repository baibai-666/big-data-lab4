"""Independent exhaustive oracle: no Apriori pruning or shared counting code."""
from collections import Counter
from itertools import combinations
from pathlib import Path
import csv,hashlib,json

def check(source,serial,spark):
    tx=[tuple(sorted(set(line.split()))) for line in Path(source).read_text().splitlines() if line.strip()]
    count=Counter()
    for basket in tx:
        for k in range(1,len(basket)+1):
            count.update(combinations(basket,k))
    expected={s:n for s,n in count.items() if n*5>=len(tx)}
    def read(path):
        with open(path,newline='') as f:
            return {tuple(row['itemset'].split()):int(row['count']) for row in csv.DictReader(f)}
    assert read(serial)==expected==read(spark),'itemset/count mismatch'
    assert Path(serial).read_bytes()==Path(spark).read_bytes(),'canonical files differ'
    return {'transactions':len(tx),'frequent_itemsets':len(expected),'oracle_equal':True,
        'serial_spark_byte_equal':True,'result_sha256':hashlib.sha256(Path(serial).read_bytes()).hexdigest(),
        'input_sha256':hashlib.sha256(Path(source).read_bytes()).hexdigest()}

main=check('data/transactions.txt','results/serial.csv','results/spark.csv')
edge=check('data/edge.txt','results/edge-serial.csv','results/edge-spark.csv')
executors=json.loads(Path('results/executors.json').read_text())
workers=[e for e in executors if e['id']!='driver' and e['totalTasks']>0]
assert len(workers)>=2, 'need at least two executors that actually performed tasks'
master=json.loads(Path('results/master.json').read_text())
assert len([w for w in master['workers'] if w['state']=='ALIVE'])>=2
ev={'main':main,'edge':edge,'active_executors_with_tasks':len(workers),
    'executor_tasks':{e['id']:e['totalTasks'] for e in workers},'all_passed':True}
Path('results/verification.json').write_text(json.dumps(ev,indent=2)+'\n')
print(json.dumps(ev,indent=2))
print('LAB4 ALL CHECKS PASSED')
