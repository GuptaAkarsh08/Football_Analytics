import json
from pathlib import Path
from pyspark.sql import SparkSession
from pyspark.sql import functions as Func
from pyspark.sql.types import StructField,StructType,StringType,IntegerType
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

Bronze_path = str(BASE / "bronze" / "teams")
df = spark.read.format('delta').load(Bronze_path)
print(type(df))
# print("DataFrame Columns:",df.columns)

data = json.loads(df.select('value').first()[0])

# print("Data Keys",data.keys())

teams_schema = """
    competition struct<code: string, name: string>,
    teams array<struct<
        id: int,
        name: string,
        shortName: string,
        tla: string,
        area: struct<name: string>,
        founded: int,
        venue: string,
        clubColors: string,
        website: string,
        coach: struct<name: string>
    >>
"""

parsed = df.withColumn('Teams_Data',Func.from_json(Func.col('value'),teams_schema))
# parsed.select('Teams_Data').show(truncate=False)


step1 = parsed.select(
    Func.col('Teams_Data.competition.code').alias('league'),
    Func.explode('Teams_Data.teams').alias('t'),
    "offset",
    "_ingested_at"
)

w_latest = w.partitionBy("league", "t.id").orderBy(Func.col("offset").desc())

silver = (step1
    .withColumn("rn", Func.row_number().over(w_latest))
    .where("rn = 1")
    .drop("rn")
    .select(
        "league",
        Func.col("t.id").alias("team_id"),
        Func.col("t.name").alias("team_name"),
        Func.col("t.shortName").alias("short_name"),
        Func.col("t.tla").alias("tla"),
        Func.col("t.area.name").alias("country"),
        Func.col("t.founded").alias("founded"),
        Func.col("t.venue").alias("venue"),
        Func.col("t.clubColors").alias("club_colors"),
        Func.col("t.website").alias("website"),
        Func.col("t.coach.name").alias("coach_name"),
        "_ingested_at"
    )
    .withColumn("_source", Func.lit("football-data.org"))
    .withColumn("_processed_at", Func.current_timestamp())
)

print("rows:", silver.count())
silver.show(2, truncate=False)


print("rows after dedupe:", silver.count())
silver.where("league = 'PL'").orderBy("team_name").show(20, truncate=False)

SILVER_PATH = str(BASE / "silver" / "teams")

(silver.write
    .format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .save(SILVER_PATH))

check = spark.read.format("delta").load(SILVER_PATH)
print("silver rows:", check.count())
check.groupBy("league").count().orderBy("league").show()