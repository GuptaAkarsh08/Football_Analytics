import time
from pyspark.sql import SparkSession
from pathlib import Path
from pyspark.sql import functions as Func
from delta import configure_spark_with_delta_pip

builder = (
    SparkSession.builder
    .appName("Silver_live_events")
    .master("local[*]")
    .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
    .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
    .config('spark.sql.shuffle.partitions',"4")
    .config("spark.sql.session.timeZone", "UTC")
)
spark = configure_spark_with_delta_pip(
    builder,
    extra_packages=["org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.3"],   # Kafka padhne ke liye
).getOrCreate()

BASE = Path(__file__).resolve().parents[1]/'Data'
Bronze_path = str(BASE/'bronze'/'live_events')
Silver_path = str(BASE/'silver'/'live_events')
CheckPoint  = str(BASE/'checkpoints'/'silver_live_events')

kickoff_text = Func.concat_ws(" ", Func.col("match_date"), Func.substring("kick_off", 1, 8))   # "2022-12-01 19:00:00"
kickoff_secs = Func.unix_timestamp(kickoff_text)                                               # 1669921200

event_schema = """
    id string, index int, period int, minute int, second int,
    type string, team string, player string,
    location array<double>, shot_outcome string, pass_outcome string,
    match_id long, _sent_at string, match_date string, kick_off string
"""

# readStream builds a streaming DataFrame instead of reading a fixed snapshot.
# `format('delta')` selects Delta Lake as the source, and `load(Bronze_path)`
# points to the Bronze Delta table. The DataFrame represents data arriving over
# time; processing starts only when a streaming write query is started.
bronze = spark.readStream.format('delta').load(Bronze_path)

# print(bronze.columns)
# bronze.select('key','value','partition','offset','timestamp','_ingested_at').show(1,truncate=False)

parsed = (bronze
    .select(Func.from_json(Func.col("value"), event_schema).alias("e"), "offset", "_ingested_at")
    .select("e.*", "offset", "_ingested_at")
)

# print("② parsed:", parsed.columns)
# parsed.select("id", "period", "minute", "second", "type", "team", "player").show(5, truncate=False)

parsed = parsed.withColumn(
    "event_time",
    (kickoff_secs + Func.col("minute") * 60 + Func.col("second")).cast("timestamp")
)
# parsed = parsed.withColumn('event_time',(Func.lit(KICKOFF_EPOCH)+Func.col('minute')*60+Func.col('second')).cast('timestamp'))
parsed = parsed.where('period < 5')

parsed = parsed.withWatermark('event_time', '10 minutes').drop_duplicates(['id', 'event_time'])

silver = parsed.withColumn("_processed_at", Func.current_timestamp())

# likho — pehle availableNow se TEST (jo Bronze mein hai, padho aur ruko)
query = (silver.writeStream 
    .format("delta")
    .outputMode("append")
    .option("checkpointLocation", CheckPoint)
    .trigger(availableNow=True)
    .start(Silver_path))
query.awaitTermination()

# verify (normal batch read)
check = spark.read.format("delta").load(Silver_path)
print("silver rows:", check.count())
print("duplicate ids:", check.groupBy("id").count().where("count > 1").count())
check.where("type = 'Shot' AND shot_outcome = 'Goal'") \
     .select("minute", "second", "team", "player", "event_time").orderBy("event_time").show(truncate=False)

print("shot goals:", check.where("type = 'Shot' AND shot_outcome = 'Goal'").count())
print("own goals:", check.where("type = 'Own Goal For'").count())