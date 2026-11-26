"""A7: completar la misma agregación en ambos motores. Leer docs/EXPERIMENTOS.md."""
def pandas_agregar(df):
    """Solo power; agrupar por machine_id y hora UTC.
    Devolver DataFrame: machine_id, hour (YYYY-MM-DD HH:00:00), mean_power, n.
    n cuenta observaciones. Ordenar machine_id/hour y reiniciar índice.
    """
    import pandas as pd

    power = df.loc[df['variable'].eq('power'),
                   ['machine_id', 'timestamp_utc', 'value']].copy()
    power['hour'] = pd.to_datetime(power['timestamp_utc'], utc=True).dt.floor('h')
    result = (power.groupby(['machine_id', 'hour'], as_index=False)
              .agg(mean_power=('value', 'mean'), n=('value', 'size'))
              .sort_values(['machine_id', 'hour'])
              .reset_index(drop=True))
    result['hour'] = result['hour'].dt.strftime('%Y-%m-%d %H:00:00')
    return result[['machine_id', 'hour', 'mean_power', 'n']]

def spark_agregar(df):
    """Mismo contrato que pandas_agregar. Recibe Spark DataFrame, devuelve pandas.
    Usar operaciones Spark antes de recoger la agregación con toPandas().
    """
    from pyspark.sql import functions as F

    result = (df.filter(F.col('variable') == 'power')
              .withColumn('hour_ts', F.date_trunc('hour', F.to_timestamp('timestamp_utc')))
              .groupBy('machine_id', 'hour_ts')
              .agg(F.avg('value').alias('mean_power'), F.count('*').alias('n'))
              .select(
                  'machine_id',
                  F.date_format('hour_ts', 'yyyy-MM-dd HH:00:00').alias('hour'),
                  'mean_power',
                  'n',
              )
              .orderBy('machine_id', 'hour'))
    return result.toPandas().reset_index(drop=True)
