import json
from pathlib import Path
from pyspark.sql import SparkSession
from pyspark.sql import functions as Func
from pyspark.sql.window import Window as w
from delta import configure_spark_with_delta_pip

BASE = Path(__file__).resolve().parents[1] / "Data"

builder = (
    SparkSession.builder
    .appName("Silver_matches")
    .master("local[*]")
    .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
    .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
    .config("spark.sql.session.timeZone", "UTC") 
)
spark = configure_spark_with_delta_pip(
    builder
).getOrCreate()


# read bronze data
BRONZE_PATH = str(BASE / "bronze" / "standings")
df = spark.read.format("delta").load(BRONZE_PATH)

first_value = df.select("value").first()[0]
print(json.dumps(json.loads(first_value), indent=2)[:3000])