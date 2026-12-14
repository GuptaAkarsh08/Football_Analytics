import json
from pathlib import Path
from pyspark.sql import SparkSession
from pyspark.sql import functions as Func
from pyspark.sql.window import Window as w
from delta import configure_spark_with_delta_pip

BASE = Path(__file__).resolve().parents[1] / "Data"

builder = (
    SparkSession.builder
    .appName("Silver_Scorers")
    .master("local[*]")
    .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
    .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
    .config("spark.sql.session.timeZone", "UTC") 
)
spark = configure_spark_with_delta_pip(
    builder
).getOrCreate()


# read bronze data
BRONZE_PATH = str(BASE / "bronze" / "scorers")
df = spark.read.format("delta").load(BRONZE_PATH)
print("rows:", df.count())
data = json.loads(df.select("value").first()[0])
# print("TOP KEYS:", list(data.keys()))
# print("how many scorers:", len(data["scorers"]))
# print("ONE SCORER KEYS:", list(data["scorers"][0].keys()))
# print("PLAYER KEYS:", list(data["scorers"][0]["player"].keys()))
# print("TEAM KEYS:", list(data["scorers"][0]["team"].keys()))


scorers_schema = """
    competition struct<code: string, name: string>,
    scorers array<struct<
        player: struct<id: int, name: string, nationality: string, position: string>,
        team: struct<id: int, name: string>,
        playedMatches: int,
        goals: int,
        assists: int,
        penalties: int
    >>
"""

parsed = df.withColumn("s", Func.from_json(Func.col("value"), scorers_schema))
parsed.select(
    Func.col('s.competition.code').alias('league'),
    Func.size('s.scorers').alias('n_scorers'),
    "offset"
).show()

step1 = parsed.select(
    Func.col("s.competition.code").alias("league"),
    Func.explode("s.scorers").alias("p"),
    "offset",
    "_ingested_at"
)

print("rows after explode:", step1.count())
step1.select("league", "p.player.name", "p.team.name", "p.goals", "offset").show(15, truncate=False)

w_latest = w.partitionBy("league", "p.player.id").orderBy(Func.col("offset").desc())

silver = (step1
    .withColumn("rn", Func.row_number().over(w_latest))
    .where("rn = 1")
    .drop("rn")
    .select(
        "league",
        Func.col("p.player.id").alias("player_id"),
        Func.col("p.player.name").alias("player_name"),
        Func.col("p.player.nationality").alias("nationality"),
        Func.col("p.player.position").alias("position"),
        Func.col("p.team.id").alias("team_id"),
        Func.col("p.team.name").alias("team_name"),
        Func.col("p.playedMatches").alias("played"),
        Func.col("p.goals").alias("goals"),
        Func.coalesce(Func.col("p.assists"), Func.lit(0)).alias("assists"),
        Func.coalesce(Func.col("p.penalties"), Func.lit(0)).alias("penalties"),
        "_ingested_at"
    )
    .withColumn("_source", Func.lit("football-data.org"))
    .withColumn("_processed_at", Func.current_timestamp())
)

print("rows after dedupe:", silver.count())
silver.where("league = 'PD'").orderBy(Func.col("goals").desc()).show(truncate=False)


SILVER_PATH = str(BASE / "silver" / "scorers")

(silver.write
    .format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .save(SILVER_PATH))

check = spark.read.format("delta").load(SILVER_PATH)
print("silver rows:", check.count())
check.groupBy("league").count().orderBy("league").show()
check.where("assists IS NULL OR penalties IS NULL").count()