import time
from pathlib import Path
from pyspark.sql import functions as Func
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, current_timestamp
from delta import configure_spark_with_delta_pip

builder = (SparkSession.builder
    .appName("Bronze_live_events")
    .master("local[*]")
    .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
    .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
    .config("spark.sql.session.timeZone", "UTC"))

spark = configure_spark_with_delta_pip(
    builder,
    extra_packages=["org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.3"],   # Kafka padhne ke liye
).getOrCreate()

BASE = Path(__file__).resolve().parents[1] / "Data"
BRONZE_PATH = str(BASE / "bronze" / "live_events")
CHECKPOINT = str(BASE / "checkpoints" / "bronze_live_events")

# ─── 1. KAFKA SE PADHO (lagatar) ─────────────────────────────
raw = (spark.readStream
    .format("kafka")
    .option("kafka.bootstrap.servers", "localhost:9092")
    .option("subscribe", "raw.live_events")
    .option("startingOffsets", "earliest")
    .load())

# ─── 2. BYTES → TEXT + METADATA ──────────────────────────────
bronze = raw.select(
    col("key").cast("string").alias("key"),
    col("value").cast("string").alias("value"),
    col("topic"), col("partition"), col("offset"), col("timestamp"),
    current_timestamp().alias("_ingested_at"),
)

# ─── 3. DELTA MEIN LIKHO — HAR 10 SECOND ─────────────────────
query = (bronze.writeStream
    .format("delta")
    .outputMode("append")
    .option("checkpointLocation", CHECKPOINT)
    .trigger(processingTime="10 seconds")
    .start(BRONZE_PATH))

# ─── 4. HAR BATCH KA HISAAB ──────────────────────────────────
print("Streaming started... (Ctrl+C se band karo)")
while query.isActive:
    time.sleep(10)
    p = query.lastProgress
    if p:
        print(f"batch {p['batchId']}: {p['numInputRows']} naye events")