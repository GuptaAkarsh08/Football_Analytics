from pathlib import Path
from pyspark.sql import SparkSession
from pyspark.sql.window import Window
from pyspark.sql.types import StructField,StructType,StringType,IntegerType
from pyspark.sql.functions import col, current_timestamp,from_json,to_timestamp,row_number
from pyspark.sql import functions as Func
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
BRONZE_PATH = str(BASE / "bronze" / "matches")
df = spark.read.format("delta").load(BRONZE_PATH)
# print("Bronze Data count",df.count())
# df.printSchema()

# define the structure
match_schema = StructType([
    StructField("id", IntegerType()),
    StructField("utcDate", StringType()),
    StructField("status", StringType()),
    StructField("matchday", IntegerType()),
    StructField("homeTeam", StructType([
        StructField("name", StringType())
    ])),
    StructField("awayTeam", StructType([
        StructField("name", StringType())
    ])),
    StructField("score", StructType([
        StructField("fullTime", StructType([
            StructField("home", IntegerType()),
            StructField("away", IntegerType())
        ]))
    ])),
])


parsed = df.withColumn("match", from_json(col("value"), match_schema))
# parsed.select("match").printSchema()
# parsed.select("match").show(truncate=False)

parsed = (
    parsed
    .withColumn("match_id",   col("match.id"))
    .withColumn("utc_date",   col("match.utcDate"))
    .withColumn("status",     col("match.status"))
    .withColumn("matchday",   col("match.matchday"))
    .withColumn("home_team",  col("match.homeTeam.name"))
    .withColumn("away_team",  col("match.awayTeam.name"))
    .withColumn("home_goals", col("match.score.fullTime.home"))
    .withColumn("away_goals", col("match.score.fullTime.away"))
)

silver = parsed.select(
    "match_id", "utc_date", "status", "matchday",
    "home_team", "away_team", "home_goals", "away_goals",
    "_ingested_at"
)
# silver.show(truncate=False)
# silver.printSchema()

silver = silver.withColumn('utc_date',to_timestamp(col('utc_date')))
# silver.printSchema()

# silver.show(truncate=False)
silver = silver.where("status == 'FINISHED'")
# silver.show(truncate=False)


# using window functions
w = Window.partitionBy('match_id').orderBy(col('_ingested_at').desc())

silver = (
    silver
    .withColumn("rn", row_number().over(w))
    .where("rn = 1")
    .drop("rn")
)
# print("Silver count:", silver.count())

silver = silver.withColumn(
    "result",
    Func.when(Func.col('home_goals')>Func.col('away_goals'),"Home_Win")
    .when(Func.col('home_goals')<Func.col('away_goals'),"Away_Win")
    .otherwise('Draw')
)

newsilver = silver.groupBy('result').count().show()

silver = silver.withColumn('_source',Func.lit('Football_Data.org')).withColumn('_processed_at',Func.current_timestamp())
print(silver.count())


SILVER_PATH = str(BASE / "silver" / "matches")
silver.write.format("delta") \
    .mode("overwrite") \
    .option("overwriteSchema", "true") \
    .save(SILVER_PATH)
print("Silver written:", spark.read.format("delta").load(SILVER_PATH).count())