from pyspark.sql import SparkSession
from pyspark.sql import functions as Func
from pyspark.sql.window import Window as w 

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

# union of df1 and df2
emp_data = emp_data_1.union(emp_data_2)
# emp_data.show()

# Get Unique Data
# select unique emp.* from emp
emp_data_unique = emp_data.distinct()
# emp_data_unique.show()

# use distinct in column
# query - select distinct department_id from emp_data
emp_col_distinct = emp_data.select(Func.col('department_id')).distinct()
# emp_col_distinct.show()

# Window Functions 
# query - select *, max(salary) over (partition by department_id order by salary desc) as max_salary from emp_unique
window_spec = w.partitionBy(Func.col('department_id')).orderBy(Func.col('salary').desc())
max_func = Func.max(Func.col('salary')).over(window_spec)
new_emp_data = emp_data.withColumn("Max_Salary",max_func)
# new_emp_data.show()

# Window Functions - 2nd highest salary of each department
# query - select *,row_number() over (partition by department_id order by salary desc) as rn from emp_data where rn = 2
window_spec = w.partitionBy(Func.col('department_id')).orderBy(Func.col('salary').desc())
row_number_fn = Func.row_number().over(window_spec).alias('rn')
new_emp_data = emp_data.withColumn('2nd Highest Salary',row_number_fn).where('rn=2') 
# new_emp_data.show()

# Window Functions - Using expr
# query - select *,row_number() over (partition by department_id order by salary desc) as rn from emp_data where rn = 2
new_emp_data_expr = new_emp_data.withColumn('2nd Highest Salary',Func.expr('row_number() over (partition by department_id order by salary desc)')).where('rn=2')
new_emp_data_expr.show()

# Bonus Tip: Create a Databrics Commnunity Edition
# Already created :-)

# Summary: - Learned about distinct function on overall DF, distinct Function on Seperate Column, Window Functions Usage MAX/ROW_NUMBER , Window functions using EXPR