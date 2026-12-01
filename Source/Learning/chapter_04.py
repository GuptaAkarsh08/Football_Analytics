from pyspark.sql import SparkSession
from pyspark.sql.types import StructField,StructType,StringType,IntegerType
from pyspark.sql.functions import col,expr,cast,lit,when,regexp_replace,to_date,current_timestamp,coalesce,date_format,year

spark = (
    SparkSession.builder \
    .appName('Chapter_02') \
    .master('local[*]') \
    .getOrCreate()
)

emp_data = [
    ["001", "101", "Aarav Sharma",   "30", "Male",   "50000", "2015-01-01"],
    ["002", "101", "Priya Verma",    "25", "Female", "45000", "2016-02-15"],
    ["003", "102", "Rohan Mehta",    "35", "Male",   "55000", "2014-05-01"],
    ["004", "102", "Ananya Iyer",    "28", "Female", "48000", "2017-09-30"],
    ["005", "103", "Vikram Singh",   "40", "Male",   "60000", "2013-04-01"],
    ["006", "103", "Sneha Reddy",    "32", "Female", "52000", "2018-07-01"],
    ["007", "101", "Karan Kapoor",   "42", "Male",   "70000", "2012-03-15"],
    ["008", "102", "Neha Gupta",     "29", "Female", "51000", "2019-10-01"],
    ["009", "103", "Arjun Nair",     "33", "Male",   "58000", "2016-06-01"],
    ["010", "104", "Pooja Joshi",    "27", "Female", "47000", "2018-08-01"],
    ["011", "104", "Rahul Desai",    "38", "Male",   "65000", "2015-11-01"],
    ["012", "105", "Kavya Menon",    "31", "Female", "54000", "2017-02-15"],
    ["013", "106", "Siddharth Rao",  "45", "Male",   "75000", "2011-07-01"],
    ["014", "107", "Ishita Bose",    "26", "Female", "46000", "2019-01-01"],
    ["015", "106", "Manish Yadav",   "37", "Male",   "63000", "2014-09-30"],
    ["016", "107", "Ritika Malhotra","30", "Female", "49000", "2018-04-01"],
    ["017", "105", "Nikhil Jain",    "34", "Male",   "57000", "2016-03-15"],
    ["018", "104", "Divya Pillai",   "29", "Female", "50000", "2017-06-01"],
    ["019", "103", "Aditya Kulkarni","36", "Male",   "62000", "2015-08-01"],
    ["020", "102", "Meera Chopra",   "32", "", "53000", "2018-11-01"],
]

emp_schema = "employee_id string, department_id string, name string, age string, gender string, salary string, hire_date string"
emp_df = spark.createDataFrame(data = emp_data,schema = emp_schema)
# using when function
new_emp_df = emp_df.withColumn(
    "new_gender",
    when(col('gender') == 'Male','M')
    .when(col('gender') == 'Female','F')
    .otherwise(None)
)
# new_emp_df.show(5)
# using when function with expr

new_emp_df = emp_df.withColumn(
    "new_gender",
    expr("CASE WHEN gender = 'Male' THEN 'M' WHEN gender = 'Female' THEN 'F' ELSE NULL END")
)
# new_emp_df.show(5)

# using regex_replace
new_emp_df = new_emp_df.withColumn("Updt_Name",regexp_replace('name','J','P'))
# new_emp_df.show()

# using to_date function
new_emp_df = new_emp_df.withColumn('hire_date',to_date(col('hire_date'),'yyy-MM-dd'))
# new_emp_df.show()

# add current Timestamp
new_emp_df = new_emp_df.withColumn('current_timestamp',current_timestamp())
# new_emp_df.show(truncate=False)

# Filling Null values
new_emp_df = new_emp_df.withColumn('Updt_gender_data',coalesce(col('new_gender'),lit('NA')))
# new_emp_df.show()

# renaming name and new_gender and dropping name,gender
new_emp_df = new_emp_df.drop('name','gender','new_gender').withColumnRenamed('updt_Name','name').withColumnRenamed('Updt_gender_data','gender')
# new_emp_df.show()

# using date_fomrat
new_emp_df = (
    new_emp_df
    .withColumn("New_Date", date_format(col("hire_date"), "MM-dd-yyyy"))
    .withColumn("Hired_Year", year(col("hire_date")))
)
new_emp_df.show()
# saving the file
new_emp_df.coalesce(1).write.option('header',True).mode('overwrite').format('csv').save('/home/akarsh/Documents/Data Engineering/Football_Analytics/Source/Data/LearnIng_Data_Outputs/emp_04.csv')

# Summary: learned about when function, when function using expr, using regex_replace,to_date,Current_timestamp,date-format
