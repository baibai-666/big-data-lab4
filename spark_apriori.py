from itertools import combinations
from operator import add
from time import perf_counter
import argparse
import json
from pathlib import Path
from urllib.request import urlopen
from pyspark import SparkConf, SparkContext
from common import parse_transaction, candidates, save_result, save_json

def emit_candidates(partition, broadcast, k):
    allowed = broadcast.value
    for tx in partition:
        for subset in combinations(tx,k):
            if subset in allowed:
                yield subset, 1

def run(sc, source, output, denominator):
    tx=sc.textFile(str(Path(source).resolve()), minPartitions=4).map(parse_transaction).filter(bool).cache()
    n=tx.count()
    if not n: raise ValueError('dataset contains no nonempty transactions')
    min_count=(n+denominator-1)//denominator
    partitions=tx.getNumPartitions()
    started=perf_counter()
    singles=tx.flatMap(lambda t: [((x,),1) for x in t]).reduceByKey(add,4).collectAsMap()
    frequent={s:int(v) for s,v in singles.items() if v>=min_count}
    result=dict(frequent)
    levels=[{'k':1,'candidates':len(singles),'frequent':len(frequent)}]
    k=2
    while frequent:
        cand=set(candidates(frequent,k))
        if not cand: break
        bc=sc.broadcast(cand)
        counts=(tx.mapPartitions(lambda part: emit_candidates(part,bc,k))
            .reduceByKey(add,4).filter(lambda pair: pair[1]>=min_count).collectAsMap())
        frequent={s:int(v) for s,v in counts.items()}
        bc.destroy()
        result.update(frequent)
        levels.append({'k':k,'candidates':len(cand),'frequent':len(frequent)})
        k+=1
    seconds=perf_counter()-started
    save_result(output,result)
    save_json(output+'.json',{'transactions':n,'min_count':min_count,'levels':levels,
        'frequent_total':len(result),'mining_seconds':seconds,'input_preloaded':True,
        'master':sc.master,'application_id':sc.applicationId,'partitions':partitions})
    tx.unpersist()
    print(f'SPARK transactions={n} frequent={len(result)} seconds={seconds:.6f}',flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('input');ap.add_argument('output')
    ap.add_argument('--denominator',type=int,default=5)
    ap.add_argument('--edge-input');ap.add_argument('--edge-output')
    a=ap.parse_args()
    if a.denominator<=0:ap.error('denominator must be positive')
    sc=SparkContext(conf=SparkConf().setAppName('Lab4-Apriori').set('spark.eventLog.enabled','true'))
    sc.setLogLevel('WARN')
    try:
        run(sc,a.input,a.output,a.denominator)
        # Capture real executor state while this application is still alive.
        with urlopen(sc.uiWebUrl+'/api/v1/applications/'+sc.applicationId+'/executors',timeout=15) as response:
            save_json('results/executors.json',json.load(response))
        if a.edge_input:run(sc,a.edge_input,a.edge_output,5)
    finally:sc.stop()
