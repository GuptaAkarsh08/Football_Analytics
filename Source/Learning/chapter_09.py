from pyspark.sql import SparkSession
from pyspark.sql import functions as Func

spark = (
    SparkSession.builder \
    .appName('Chapter_08') \
    .master('local[*]') \
    .getOrCreate()
)

import time
def get_time(func):
    def inner_get_time() -> str:
        start_time = time.time()
        func()
        end_time = time.time()
        return (f"Execution Time: {(end_time - start_time)*1000}ms")
    print(inner_get_time())

# to read a parquet file
df_parquet = spark.read.format('parquet').load(r'/home/akarsh/Documents/Data_Engineering/Football_Analytics/Source/Data/Learning_Data_Outputs/sales_data.parquet')

# df_parquet.printSchema()
# df_parquet.show()

# to read multiple orc files
df_m_parquet = spark.read.format('parquet').load(r'/home/akarsh/Documents/Data_Engineering/Football_Analytics/Source/Data/Learning_Data_Outputs/dummy_files/parquet/*.parquet')
# df_m_parquet.show()


# to read a orc file
df_orc = spark.read.format('orc').load(r'/home/akarsh/Documents/Data_Engineering/Football_Analytics/Source/Data/Learning_Data_Outputs/dummy_files/sales_data.orc')

# df_orc.printSchema()
# df_orc.show()

# to read multiple orc files
df_m_orc = spark.read.format('orc').load(r'/home/akarsh/Documents/Data_Engineering/Football_Analytics/Source/Data/Learning_Data_Outputs/dummy_files/orc/*.orc')
# df_m_orc.show()


# Demonstration how columnar data format is better. See Execution Time
@get_time
def x():
    df = spark.read.format('parquet').load(r'/home/akarsh/Documents/Data_Engineering/Football_Analytics/Source/Data/Learning_Data_Outputs/sales_data.parquet')
    df.count()

@get_time
def x():
    df = spark.read.format('parquet').load(r'/home/akarsh/Documents/Data_Engineering/Football_Analytics/Source/Data/Learning_Data_Outputs/sales_data.parquet')
    df.select('trx_id').count()


# Read Recursively Files from folder
df_r_orc = spark.read.format('orc').option('recursiveFileLookup',True).load(r'/home/akarsh/Documents/Data_Engineering/Football_Analytics/Source/Data/Learning_Data_Outputs/dummy_files/')
df_r_orc.show()

# Summary : Learned about how to read parquet file, orc file, multiple parquet and orc file and recursivly file read
