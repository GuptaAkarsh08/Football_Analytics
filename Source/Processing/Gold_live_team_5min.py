from pathlib import Path
from pyspark.sql import SparkSession
from pyspark.sql import functions as Func
from delta import configure_spark_with_delta_pip
from delta.tables import DeltaTable

builder = (
    SparkSession.builder
    .appName("Gold_live_team_5min")
    .master("local[*]")
    .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
    .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
    .config("spark.sql.session.timeZone", "UTC")
    .config("spark.sql.shuffle.partitions", "4")
)
spark = configure_spark_with_delta_pip(builder).getOrCreate()

BASE = Path(__file__).resolve().parents[1] / 'Data'
Silver_Path = str(BASE / 'silver' / 'live_events')
Gold_Path = str(BASE / 'gold' / 'live_team_5min')
CheckPoint = str(BASE / 'checkpoints' / 'gold_live_team_5min')

# Silver ko stream ki tarah padho (test: ek batch mein ek file)
silver = spark.readStream.format('delta').load(Silver_Path)

# watermark — TEST ke liye 3 hours, baad mein wapas '10 minutes'
silver = silver.withWatermark('event_time', '10 minutes')

# 5-min windows — streaming DataFrame (nal 🚰)
gold_stream = silver.groupBy(                                  # ← FIX: naam saaf (Gold → gold_stream)
    Func.window('event_time', '5 minutes'),
    Func.col('match_id'),
    Func.col('team')
).agg(
    Func.expr("sum(case when type = 'Pass' then 1 else 0 end)").alias('Passes'),
    Func.expr("sum(case when type = 'Shot' then 1 else 0 end)").alias('Shots'),
    Func.expr("sum(case when type = 'Shot' and shot_outcome = 'Goal' then 1 else 0 end)").alias('Goals'),
    Func.expr("sum(case when type = 'Foul Committed' then 1 else 0 end)").alias('Fouls_Committed'),
)

def merge_to_gold(batch_df, batch_id):
    session = batch_df.sparkSession

    # pehla batch: table nahi hai → bana do
    if not DeltaTable.isDeltaTable(session, Gold_Path):
        batch_df.write.format('delta').mode('overwrite').save(Gold_Path)
        print(f"batch {batch_id}: Gold table banayi, {batch_df.count()} rows")
        return

    # baaki batches: MERGE
    batch_df.createOrReplaceTempView('batch_df')
    session.sql(f"""
        MERGE INTO delta.`{Gold_Path}` AS gold
        USING batch_df AS batch
        ON  gold.window   = batch.window
        AND gold.match_id = batch.match_id
        AND gold.team     = batch.team
        WHEN MATCHED     THEN UPDATE SET *
        WHEN NOT MATCHED THEN INSERT *
    """)                                                       # ← FIX: delta.`path` bina space
    print(f"batch {batch_id}: {batch_df.count()} windows merge ki")   # ← FIX: MERGE ke baad bhi print

query = (gold_stream.writeStream
    .outputMode("update")
    .foreachBatch(merge_to_gold)
    .option("checkpointLocation", CheckPoint)
    .trigger(availableNow=True)
    .start())
query.awaitTermination()

# ---- verify ----
check_gold = spark.read.format('delta').load(Gold_Path)
total_goals = check_gold.agg(Func.sum('Goals')).first()[0]
print(f"Total Goals in Gold Table: {total_goals}")
print('Gold Rows:', check_gold.count())

dups = check_gold.groupBy('window', 'match_id', 'team').count().where('count > 1').count()   # ← FIX: duplicate check
print('duplicate windows:', dups)

check_gold.orderBy('window.start', 'team') \
    .select('team', 'window.start', 'window.end', 'Shots', 'Goals') \
    .show(60, truncate=False)

check_gold.groupBy("match_id").agg(Func.sum("Goals").alias("goals")).orderBy("match_id").show(20)