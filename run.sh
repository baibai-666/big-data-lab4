#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export JAVA_HOME=${JAVA_HOME:-/usr/lib/jvm/java-11-openjdk-amd64}
export SPARK_HOME=${SPARK_HOME:-$HOME/lab3-runtime/spark-3.5.3-bin-hadoop3}
export SPARK_LOCAL_IP=127.0.0.1
export PYSPARK_PYTHON=python3
export SPARK_LOG_DIR="$HOME/lab4-state/logs"
export SPARK_PID_DIR="$HOME/lab4-state/pids"
export SPARK_WORKER_DIR="$HOME/lab4-state/work"
mkdir -p results "$SPARK_LOG_DIR" "$SPARK_PID_DIR" "$SPARK_WORKER_DIR" "$HOME/lab4-state/events"
cleanup(){
  SPARK_IDENT_STRING=lab4w2 "$SPARK_HOME/sbin/stop-worker.sh" || true
  SPARK_IDENT_STRING=lab4w1 "$SPARK_HOME/sbin/stop-worker.sh" || true
  SPARK_IDENT_STRING=lab4master "$SPARK_HOME/sbin/stop-master.sh" || true
}
trap cleanup EXIT
python3 generate_data.py
python3 serial_apriori.py data/transactions.txt results/serial.csv | tee results/serial.log
python3 serial_apriori.py data/edge.txt results/edge-serial.csv | tee results/edge-serial.log
SPARK_IDENT_STRING=lab4master "$SPARK_HOME/sbin/start-master.sh" --host 127.0.0.1 --port 7079 --webui-port 8090
SPARK_IDENT_STRING=lab4w1 "$SPARK_HOME/sbin/start-worker.sh" --host 127.0.0.1 --port 7081 --webui-port 8091 --cores 2 --memory 1536m spark://127.0.0.1:7079
SPARK_IDENT_STRING=lab4w2 "$SPARK_HOME/sbin/start-worker.sh" --host 127.0.0.1 --port 7082 --webui-port 8092 --cores 2 --memory 1536m spark://127.0.0.1:7079
python3 - <<'PY'
import json,time,urllib.request
for _ in range(60):
    try:
        with urllib.request.urlopen('http://127.0.0.1:8090/json/',timeout=2) as r:state=json.load(r)
        if len([w for w in state['workers'] if w['state']=='ALIVE'])==2:
            open('results/master.json','w').write(json.dumps(state,indent=2));break
    except OSError:pass
    time.sleep(1)
else:raise RuntimeError('Spark workers did not register')
PY
"$SPARK_HOME/bin/spark-submit" --master spark://127.0.0.1:7079 --executor-cores 2 --total-executor-cores 4 --executor-memory 512m --driver-memory 1g --conf spark.driver.host=127.0.0.1 --conf spark.eventLog.dir="file://$HOME/lab4-state/events" --py-files common.py spark_apriori.py data/transactions.txt results/spark.csv --edge-input data/edge.txt --edge-output results/edge-spark.csv > results/spark.log 2>&1
python3 verify.py | tee results/verification.log
{ date -Is; uname -a; java -version; free -h; } > results/environment.txt 2>&1
jps > results/java-processes.txt
cp "$HOME"/lab4-state/events/* results/
