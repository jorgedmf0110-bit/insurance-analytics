# Copy into a Fabric PySpark notebook with a dedicated default Lakehouse.
# Upload the two synthetic CSVs to Files/insurance first.
from pyspark.sql import functions as F

def save(df,name):
    df.write.format('delta').mode('overwrite').saveAsTable('demo_ins_'+name)

def load(name):
    return spark.read.option('header',True).option('inferSchema',True).csv('Files/insurance/'+name+'.csv')

raw=load('quotes')
pol=load('policies')
save(raw,'bronze_quotes')
save(pol,'bronze_policies')
q=raw.distinct()
assert q.count()==q.select('id').distinct().count()
silver=q.filter('eur > 0').withColumn('province',F.coalesce(F.initcap(F.trim('province')),F.lit('Unknown')))
save(q.filter('eur <= 0 OR eur IS NULL'),'rejects')
save(silver,'silver_quotes')
assert pol.join(silver,'id','left_anti').count()==0
gold=(silver.join(pol,'id','left')
      .withColumn('won',F.col('policy').isNotNull().cast('int'))
      .withColumn('lost',F.when(F.col('event')=='exit',1).otherwise(0)))
assert gold.count()==silver.count()
save(gold,'gold')
save(gold.groupBy('channel',F.date_format('day','yyyy-MM').alias('month')).agg(
    F.count('*').alias('quotes'),F.sum('won').alias('sales'),F.sum('lost').alias('exits'),
    F.sum(F.col('won')*F.col('eur')).alias('written')),'monthly')
