from pyspark.sql import SparkSession
from pyspark.sql.types import StructField,StructType,StringType,IntegerType
from pyspark.sql.functions import col,expr,cast,lit,when,regexp_replace,to_date,current_timestamp,coalesce,date_format,year,desc,asc,count
from pyspark.sql import functions as Func
spark = (
    SparkSession.builder \
    .appName('Chapter_02') \
    .master('local[*]') \
    .getOrCreate()
)


emp_data_1 = [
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
]

emp_data_2 = [
    ["011", "104", "Rahul Desai",    "38", "Male",   "65000", "2015-11-01"],
    ["012", "105", "Kavya Menon",    "31", "Female", "54000", "2017-02-15"],
    ["013", "106", "Siddharth Rao",  "45", "Male",   "75000", "2011-07-01"],
    ["014", "107", "Ishita Bose",    "26", "Female", "46000", "2019-01-01"],
    ["015", "106", "Manish Yadav",   "37", "Male",   "63000", "2014-09-30"],
    ["016", "107", "Ritika Malhotra","30", "Female", "49000", "2018-04-01"],
    ["017", "105", "Nikhil Jain",    "34", "Male",   "57000", "2016-03-15"],
    ["018", "104", "Divya Pillai",   "29", "",       "50000", "2017-06-01"],
    ["019", "103", "Aditya Kulkarni","36", "Male",   "62000", "2015-08-01"],
    ["020", "102", "Meera Chopra",   "32", "Female", "53000", "2018-11-01"],
]

emp_schema = "employee_id string, department_id string, name string, age string, gender string, salary string, hire_date string"

emp_data_1 = spark.createDataFrame(data=emp_data_1, schema=emp_schema)
emp_data_2 = spark.createDataFrame(data=emp_data_2, schema=emp_schema)

# display the df's
# emp_data_1.show()
# emp_data_2.show()

# display the schema
# emp_data_1.printSchema()
# emp_data_2.printSchema()

# To get the Count of number of records in dataframe
emp_data_1.count()

# union and union all
# select * from table1 union select * from table2 [condition - all the column and their data types should be same]
new_emp_df = emp_data_1.union(emp_data_2)
# new_emp_df.show() 

# bonus tip union by name
# spark helps us to combine two dataframes even though their columns are in different order
new_emp_df_union_by_name = emp_data_1.unionByName(emp_data_2)
new_emp_df_union_by_name.show()

# sort the dataframe
# query - select * from new_emp_df order by salary desc
new_emp_df_desc = new_emp_df.orderBy(col('salary').desc())
new_emp_df_asc = new_emp_df.orderBy(col('salary').asc())
# new_emp_df_asc.show()

# Aggregate the dataframe use function "COUNT"
# query - select dept_id,count(employee_id) as total_dept_count from new_emp_df_asc group by dept_id
new_emp_df_count = new_emp_df_asc.groupBy(col('department_id')).agg(count('employee_id').alias('Total_Dept_Count'))
# new_emp_df_count.show()

# Aggregate the dataframe use function "SUM"
# query - select dept_id,sum(salary) as total_salary from emp_sorted group by dept_id
new_emp_df_total = new_emp_df.groupBy(col('department_id')).agg(Func.sum(col('salary')).cast('int').alias('Total_Salary'))
# new_emp_df_total.show()

# Aggegate the dataframe use Clause "having"
# query - select dept_id,avg(salary) as total_salary from emp_sorted group by dept_id having avg >=50000
new_emp_df_filtered = new_emp_df.groupBy(col('department_id')).agg(Func.sum(col('salary')).cast('int').alias('Total_Salary')).where('Total_Salary > 100000')
# new_emp_df_filtered.show()


# Summary - Learned about functions union/unionAll/unionByName , orderBy Desc/Asc , Aggregate Count/Sum/Avg , shape of Dataframe


