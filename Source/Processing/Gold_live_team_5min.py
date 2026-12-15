from pathlib import Path
from pyspark.sql import SparkSession
from pyspark.sql import functions as Func
from delta import configure_spark_with_delta_pip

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

BASE = Path(__file__).resolve().parents[1]/'Data'
Silver_Path = str(BASE/'silver'/'live_events')
Gold_Path = str(BASE/'gold'/'live_team_5min')
CheckPoint = str(BASE/'checkpoints'/'gold_live_team_5min')

Kickoff_Epoch = 1671375600
Gold = spark.readStream.format('delta').load(Silver_Path)

Gold = Gold.withWatermark('event_time', '10 minutes')

Gold = Gold.groupBy(
    Func.window('event_time','5 minutes'),
    Func.col('match_id'),
    Func.col('team')
    ).agg(Func.expr("sum(case when type = 'Pass' then 1 else 0 end)").alias('Passes'),
          Func.expr("sum(case when type = 'Shot' then 1 else 0 end)").alias('Shots'),
          Func.expr("sum(case when type = 'Shot' and shot_outcome='Goal' then 1 else 0 end)").alias('Goals'),
          Func.expr("sum(case when type = 'Foul Committed' then 1 else 0 end)").alias('Fouls_Committed')
    )

query = (Gold.writeStream
         .format('delta')
         .outputMode('append')
         .option('checkpointLocation',CheckPoint)
         .trigger(availableNow=True)
         .start(Gold_Path)).awaitTermination()

check_gold = spark.read.format('delta').load(Gold_Path)
total_goals = check_gold.agg(Func.sum('Goals').alias('Total_Goals')).first()[0]
print(f"Total Goals in Gold Table: {total_goals}")
print('Gold Rows',check_gold.count())
check_gold.orderBy('window.start','team').select('team', 'window.start', 'window.end', 'Shots', 'Goals').show(60, truncate=False)