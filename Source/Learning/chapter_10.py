from pyspark.sql import SparkSession
from pyspark.sql import functions as Func

spark = (
    SparkSession.builder \
    .appName('Chapter_08') \
    .master('local[*]') \
    .getOrCreate()
)

# How to read a single line json file
df_json_single = spark.read.format("json").load(r'/home/akarsh/Documents/Data_Engineering/Football_Analytics/Source/Data/Learning_Data_Outputs/chapter_10_single.json')
df_json_single.printSchema()
# df_json_single.show()

# How to read a multi line json file
df_json_multiline = spark.read.format("json").option('multiline',True).load(r'/home/akarsh/Documents/Data_Engineering/Football_Analytics/Source/Data/Learning_Data_Outputs/chapter_10.json')
df_json_multiline.printSchema()
# df_json_multiline.show(truncate=False)

# To print the complete json data of singleline json
df_text = spark.read.format('text').load(r'/home/akarsh/Documents/Data_Engineering/Football_Analytics/Source/Data/Learning_Data_Outputs/chapter_10_single.json')
# df_text.show(truncate=False) 

# Not Verified # To print the complete json data of multiline json
df_text_multiline = spark.read.format('text').option('wholetext',True).load(r'/home/akarsh/Documents/Data_Engineering/Football_Analytics/Source/Data/Learning_Data_Outputs/chapter_10.json')
# df_text_multiline.show(truncate=False) 

# with schema
_schema = "customer_id string, order_id string, contact array<long>"

df_json_schema = spark.read.format("json").schema(_schema).load(r'/home/akarsh/Documents/Data_Engineering/Football_Analytics/Source/Data/Learning_Data_Outputs/chapter_10_single.json')
# df_json_schema.show()

_schema_new = "contact array<string>, customer_id string, order_id string, order_line_items array<struct<amount:double, item_id:string, qty:long>>"

df_schema_new = (spark.read.format("json")
    .schema(_schema_new)
    .option("multiLine", True)
    .load(r"/home/akarsh/Documents/Data_Engineering/Football_Analytics/Source/Data/Learning_Data_Outputs/chapter_10_single.json"))

# df_schema_new.printSchema()
# df_schema_new.show(truncate=False)

# use from_json function - if you want to parse the data from particular column use this
_schema_new = "contact array<string>, customer_id string, order_id string, order_line_items array<struct<amount:double, item_id:string, qty:long>>"
df_expanded = df_text.withColumn('parsed',Func.from_json(df_text.value,_schema_new))
# df_expanded.printSchema()
# df_expanded.show()

# use to_json fucntion - if have parse data and want to convert it into string use this
df_unparsed = df_expanded.withColumn("unparsed",Func.to_json(df_expanded.parsed))
# df_unparsed.printSchema()
# df_unparsed.show(truncate=False)

# Get values from Parsed Json
df_1 = df_expanded.select('parsed.*')
df_1.show()

# use explode function
df_2 = df_1.withColumn("unpacked_line_items",Func.explode('order_line_items'))
df_2.show()
df_3 = df_2.select('contact','customer_id','order_id','unpacked_line_items.*')
df_3.show()
# if you want to extract a single field
df_4 = df_2.select('contact','customer_id','order_id','unpacked_line_items.item_id')
df_4.show()

# unpack array fields
df_final = df_3.withColumn('ALL_Contacts',Func.explode('contact'))
df_final.drop('contact').withColumnRenamed('ALL_Contacts','Contacts').show()

# Summary: Learned about how to read singleline json, multiline json, print complete data of singlelinejson,print complete data of multilinejson,use of schema and complex schema, from_json, to_json, Parsed Json, use of explode.