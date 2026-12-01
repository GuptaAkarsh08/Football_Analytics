from pyspark.sql import SparkSession
from pyspark.sql.types import StructField,StructType,StringType,IntegerType
from pyspark.sql.functions import col,expr,cast,lit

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
    ["020", "102", "Meera Chopra",   "32", "Female", "53000", "2018-11-01"],
]

emp_schema = "employee_id string, department_id string, name string, age string, gender string, salary string, hire_date string"
emp_df = spark.createDataFrame(data = emp_data,schema = emp_schema)

new_emp_df = emp_df.select('employee_id','department_id','name','age','gender',col('salary').cast('double'),'hire_date')
new_emp_df = emp_df.withColumn('tax',col('salary')*0.2)
new_emp_df = new_emp_df.withColumn('Column_1',lit(1)).withColumn('Column_2',lit(2))
# rename a new column
new_emp_df.show()
new_emp_df = new_emp_df.withColumnRenamed("employee_id","Empl Id")
# drop a column
new_emp_df = new_emp_df.drop("Column_1","Column_2")
new_emp_df.show()
# apply filter to a column
new_emp_df = new_emp_df.where('tax > 10000')
new_emp_df.show()
new_emp_df = new_emp_df.limit(5)
new_emp_df.show()

# add multiple columns

data = {
    "New_Tax": col("salary").cast("double") * 0.4,
    "Joining_Location": lit("NOIDA"),
    "LOB": lit("HEALTHCARE"),
}

new_emp_df = new_emp_df.withColumns(data)
new_emp_df.show()

# Summary - Chapter 3: Learned about withcolumn, rename a new column , drop a column, filter the values , add multiple columns