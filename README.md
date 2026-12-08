# 实验四：并行化 Apriori 频繁项集挖掘

对同一份模拟购物篮数据，分别使用单机 Python 和 Spark RDD 实现 Apriori，并比较全部频繁项集和支持计数。未调用 MLlib 的现成挖掘算法。

## 数据

固定随机种子 20241208，生成 30000 条交易、12 种商品。每行一条交易，商品名以空格分隔；同一交易内去重，空行忽略。最小支持度为 20%，即计数不少于 6000。数据为模拟生成，不代表真实销售情况。

## 运行

需要 Linux、Java 11、Python 3.10 和 Spark 3.5.3。

```bash
export JAVA_HOME=/usr/lib/jvm/java-11-openjdk-amd64
export SPARK_HOME=/path/to/spark-3.5.3-bin-hadoop3
bash run.sh
```

run.sh 在同一主机启动一个 Master 和两个 Worker，每个 Worker 分配 2 核；任务完成或失败后自动停止本次启动的服务。端口 7079、7081、7082、8090、8091、8092 需要空闲。单机伪分布式环境共享本地输入文件；多台机器部署时需使用所有节点都能访问的存储。

## 文件

- generate_data.py：生成主数据和边界测试数据。
- common.py：输入规则、候选集连接剪枝、结果输出。
- serial_apriori.py：单机串行 Apriori。
- spark_apriori.py：广播候选集，用 RDD 分区匹配并通过 reduceByKey 汇总计数。
- verify.py：独立枚举所有子集校验结果，比较 CSV 文件并检查实际参与计算的执行器。
- run.sh：运行全部实验并保存日志。
- result.csv：本次完整的 13 个频繁项集及计数。

## 实测结果

共得到 7 个频繁一项集、5 个二项集、1 个三项集。串行和并行的项集、计数以及排序后的 CSV 完全一致；独立穷举校验通过。边界数据有 5 条有效交易，包含重复商品、空行和恰好达到阈值的项集，得到 8 个频繁项集，两种实现均通过检查。两个 Executor 都实际执行了任务。

主结果文件 SHA-256：1407c53da49a01c8b4795a32ba55be3e215da6eaccd39f5e0a4eb4c02a6a3d96。

单次挖掘阶段：串行 0.029736 秒，Spark 1.378718 秒。从数据已读入内存或 RDD 缓存物化后开始计时，包含候选生成和计数，不含集群启动、输入加载和文件写出。这个数据量下调度与通信开销较明显，不能据此推断大数据或多机环境的加速比。

运行后 results 目录包含两份 CSV、各层统计、校验结果、执行器信息和 Spark 事件日志。

## 参考

- [Spark 3.5.3 RDD Programming Guide](https://archive.apache.org/dist/spark/docs/3.5.3/rdd-programming-guide.html)
- [Spark 3.5.3 Standalone Mode](https://archive.apache.org/dist/spark/docs/3.5.3/spark-standalone.html)
