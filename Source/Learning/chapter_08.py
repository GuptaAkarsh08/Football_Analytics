from pyspark.sql import SparkSession
from pyspark.sql import functions as Func

spark = (
    SparkSession.builder \
    .appName('Chapter_08') \
    .master('local[*]') \
    .getOrCreate()
)

print(spark)
# To Read a csv file
df = spark.read.format("csv").option('header',True).option('inferschema',True).load(r"/home/akarsh/Documents/Data_Engineering/Football_Analytics/Source/Data/Learning_Data_Outputs/emp.csv")
# df.printSchema()
# df.show()

# Reading with schema - this will help spark to optimise the code because in that case it need to identify the meta data
# There are many options available in spark to read the csv.
# Mode - Permissive - Use Case: - If you want to extract the corrupted records from df and push them to some other location
_schema = "employee_id int, department_id int, name string, age int, gender string, salary double, hire_date date, _corrupt_record string"
df_schema = spark.read.format("csv").schema(_schema).option('header',True).load(r"/home/akarsh/Documents/Data_Engineering/Football_Analytics/Source/Data/Learning_Data_Outputs/emp.csv")

# df_schema.show()
# df_schema.where('_corrupt_record is not null').show()

_schema = "employee_id int, department_id int, name string, age int, gender string, salary double, hire_date date, bad_records string"
df_schema = spark.read.format("csv").schema(_schema).option('header',True).option('columnNameOfCorruptRecord',"bad_records").load(r"/home/akarsh/Documents/Data_Engineering/Football_Analytics/Source/Data/Learning_Data_Outputs/emp.csv")
# df_schema.show()

# handle bad records 
# mode - DROPMALFORMED - Use Case: - If you want to drop the corrupted records
_schema = "employee_id int, department_id int, name string, age int, gender string, salary double, hire_date date"
df_schema = spark.read.format("csv").schema(_schema).option('header',True).load(r"/home/akarsh/Documents/Data_Engineering/Football_Analytics/Source/Data/Learning_Data_Outputs/emp.csv")
# df_schema.show()

df_schema = spark.read.format("csv").schema(_schema).option('header',True).option('mode','DROPMALFORMED').load(r"/home/akarsh/Documents/Data_Engineering/Football_Analytics/Source/Data/Learning_Data_Outputs/emp.csv")
# df_schema.show()

# handle bad records - Use Case: - If you want to fail the processing until source data is not corrected. ex - finance[payments data]
# mode - FAILFAST
df_schema = spark.read.format("csv").schema(_schema).option('header',True).option('mode','FAILFAST').load(r"/home/akarsh/Documents/Data_Engineering/Football_Analytics/Source/Data/Learning_Data_Outputs/emp.csv")
# df_schema.show()

_schema = "employee_id int, department_id int, name string, age int, gender string, salary double, hire_date date, bad_records string"
_options = {
    "header": "true",
    "mode": "PERMISSIVE",
    "columnNameOfCorruptRecord": "bad_records"
}

df_schema = (spark.read.format("csv")
    .schema(_schema)
    .options(**_options)
    .load(r"/home/akarsh/Documents/Data_Engineering/Football_Analytics/Source/Data/Learning_Data_Outputs/emp.csv"))

df_schema.show(truncate=False)

input('press enter to stop the spark session')


# Summary: Learned about how spark read csv, different options and how we can use different mode to identify faulty records
