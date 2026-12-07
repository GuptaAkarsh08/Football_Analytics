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

# print(json.dumps(json.loads(first_value), indent=2)[:3000])


standings_schema = """
    competition struct<code: string, name: string>,
    season struct<startDate: string, currentMatchday: int>,
    standings array<struct<
        type: string,
        table: array<struct<
            position: int,
            team: struct<id: int, name: string>,
            playedGames: int,
            won: int,
            draw: int,
            lost: int,
            points: int,
            goalsFor: int,
            goalsAgainst: int,
            goalDifference: int
        >>
    >>
"""

parsed = df.withColumn("s", Func.from_json(Func.col("value"), standings_schema))

# 1st explode: standings list → har standings ki ek row
step1 = parsed.select(
    Func.col("s.competition.code").alias("league"),
    Func.explode("s.standings").alias("st"),
    "offset",
    "_ingested_at"
).where("st.type = 'TOTAL'")

# 2nd explode: table list → har team ki ek row
step2 = step1.select(
    "league",
    Func.explode("st.table").alias("t"),
    "offset",
    "_ingested_at"
)

# print("rows after explode:", step2.count())
# step2.select("league", "t.position", "t.team.name", "t.points", "offset").show(50, truncate=False)


w_latest = w.partitionBy("league", "t.team.id").orderBy(Func.col("offset").desc())

silver = (step2
    .withColumn("rn", Func.row_number().over(w_latest))
    .where("rn = 1")
    .drop("rn")
    .select(
        "league",
        Func.col("t.position").alias("position"),
        Func.col("t.team.id").alias("team_id"),
        Func.col("t.team.name").alias("team_name"),
        Func.col("t.playedGames").alias("played"),
        Func.col("t.won").alias("won"),
        Func.col("t.draw").alias("draw"),
        Func.col("t.lost").alias("lost"),
        Func.col("t.goalsFor").alias("goals_for"),
        Func.col("t.goalsAgainst").alias("goals_against"),
        Func.col("t.goalDifference").alias("goal_diff"),
        Func.col("t.points").alias("points"),
        "_ingested_at"
    )
    .withColumn("_source", Func.lit("football-data.org"))
    .withColumn("_processed_at", Func.current_timestamp())
)

# print("rows after dedupe:", silver.count())
# silver.orderBy("position").show(50, truncate=False)


SILVER_PATH = str(BASE / "silver" / "standings")

(silver.write
    .format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .save(SILVER_PATH))

# verify: wapas padh ke dekho
check = spark.read.format("delta").load(SILVER_PATH)
print("silver rows:", check.count())
check.groupBy("league").count().orderBy("league").show()