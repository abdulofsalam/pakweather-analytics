"""Reusable exploratory analysis functions; no hardcoded findings."""
from config import MEASURES


def monthly_summary(df):
    data = df.assign(period=df.date.dt.to_period('M').dt.to_timestamp())
    return data.groupby(['city', 'period'], as_index=False).agg(
        temperature_mean=('temperature_mean', 'mean'), precipitation=('precipitation', 'sum'),
        humidity_mean=('humidity_mean', 'mean'), days=('date', 'count'))


def city_summary(df):
    return df.groupby('city', as_index=False).agg(days=('date', 'count'),
        temperature_mean=('temperature_mean', 'mean'), temperature_max=('temperature_max', 'max'),
        precipitation=('precipitation', 'sum'), humidity_mean=('humidity_mean', 'mean'),
        wind_speed_max=('wind_speed_max', 'max'))


def seasonal_summary(df):
    return df.groupby(['city', 'season'], as_index=False).agg(
        temperature_mean=('temperature_mean', 'mean'), precipitation_daily_mean=('precipitation', 'mean'), days=('date', 'count'))


def correlation(df):
    return df[MEASURES].corr(method='pearson')


def extreme_days(df, hot_threshold=40, wet_threshold=25):
    return df[(df.temperature_max >= hot_threshold) | (df.precipitation >= wet_threshold)].copy()
