from pyspark.sql import SparkSession
from pyspark.sql import functions as Func

spark = (
    SparkSession.builder \
    .appName('Chapter_07') \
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

dept_data = [
    ["101", "Sales",                    "Mumbai",    "India",       "1000000"],
    ["102", "Marketing",                "Bengaluru", "India",       "900000"],
    ["103", "Finance",                  "London",    "UK",          "1200000"],
    ["104", "Engineering",              "Noida",     "India",       "1500000"],
    ["105", "Human Resources",          "Pune",      "India",       "800000"],
    ["106", "Research and Development", "Singapore", "Singapore",   "1100000"],
    ["107", "Customer Service",         "Sydney",    "Australia",   "950000"],
    ["108", "Legal",                    "Dubai",     "UAE",         "700000"],
]

emp_schema = "employee_id string, department_id string, name string, age string, gender string, salary string, hire_date string"
dept_schema = "department_id string, department_name string,city string,country string,budget string"

# to create dataframes
emp_df = spark.createDataFrame(data = emp_data,schema = emp_schema)
dept_df = spark.createDataFrame(data = dept_data,schema = dept_schema)

# printing the dataframes
# emp_df.show()
# dept_df.show()

# get num of partitions for emp
# print(emp_df.rdd.getNumPartitions())
# print(dept_df.rdd.getNumPartitions())

# repartition of data using repartition and coalesce
new_emp_df = emp_df.repartition(18)
# print(new_emp_df.rdd.getNumPartitions())
new_emp_df = emp_df.coalesce(8)
# print(new_emp_df.rdd.getNumPartitions())
new_emp_df = emp_df.repartition(12,'department_id')
# print(new_emp_df)

# Find the partition info for partition and repartition
new_emp_df = emp_df.repartition(4,'department_id')
new_emp_df = new_emp_df.withColumn('partiton_num',Func.spark_partition_id())
# print(new_emp_df.rdd.getNumPartitions())
# new_emp_df.show()

# Inner Join Datasets
# query - select e.emp,d.department_name,d.department_id,e.salary from emp e inner join department d on e.department_id = d.department_id
df_joined = emp_df.alias("e").join(dept_df.alias("d"),how='inner',on=emp_df.department_id==dept_df.department_id)
# df_joined.select("e.name","e.age","e.salary","d.department_id","d.department_name").show()

# Left Join Datasets
# query - select e.emp,d.department_name,d.department_id,e.salary from emp e left outer join department d on e.department_id = d.department_id
df_joined_left = emp_df.alias("e").join(dept_df.alias("d"),how='left_outer',on=emp_df.department_id==dept_df.department_id)
df_joined = df_joined_left.select("e.name","e.age","e.salary","d.department_id","d.department_name")
# df_joined_left.select("e.name","e.age","e.salary","d.department_id","d.department_name").show()


# write the final dataset
df_joined.coalesce(1) \
.write \
.option("header", True) \
.mode("overwrite") \
.format('csv') \
.save('/home/akarsh/Documents/Data_Engineering/Football_Analytics/Source/Data/Learning_Data_Outputs/emp_07.csv')


# Bonus TIP
# Joins with cascading conditions
# Join with Department_id and only for departments 101 and 102
# Join with not null/null conditions

new_df = emp_df.alias("e").join(dept_df.alias("d"),how="left_outer",on=(emp_df.department_id == dept_df.department_id)&(emp_df.department_id == '101')|(emp_df.department_id == '102')&(emp_df.salary.isNotNull()))

new_df.show()

# Summary: Learned about repartitions and coalesce, repartitions using column,Inner Join, Left Outer Join, Join with cascading conditions,Join with Department_id and only for departments 101 and 102,Join with not null/null conditions