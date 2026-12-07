"""Extract historical hourly data from Open-Meteo using HTTP GET."""
import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from config import API_URL, CITIES, HOURLY


def extract_city(city, start, end, session=None):
    lat, lon = CITIES[city]
    params = {'latitude': lat, 'longitude': lon, 'start_date': start, 'end_date': end,
              'hourly': ','.join(HOURLY), 'timezone': 'Asia/Karachi', 'models': 'era5',
              'temperature_unit': 'celsius', 'wind_speed_unit': 'kmh', 'precipitation_unit': 'mm'}
    client = session or requests
    response = client.get(API_URL, params=params, timeout=(10, 90))
    response.raise_for_status()
    payload = response.json()
    if payload.get('error') or 'hourly' not in payload:
        raise ValueError(f'API error for {city}: {payload.get("reason", "hourly data missing")}')
    hourly = payload['hourly']
    # DataFrame rejects unequal array lengths; missing keys are not silently ignored.
    frame = pd.DataFrame({k: hourly[k] for k in ['time', *HOURLY]})
    frame['city'] = city
    return frame


def extract_all(start, end, progress=print):
    """Request each city/year separately to keep responses small."""
    frames = []
    with requests.Session() as session:
        retry = Retry(total=2, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504],
                      allowed_methods=['GET'], respect_retry_after_header=False)
        session.mount('https://', HTTPAdapter(max_retries=retry))
        for city in CITIES:
            for year in range(pd.Timestamp(start).year, pd.Timestamp(end).year + 1):
                a = max(start, f'{year}-01-01')
                b = min(end, f'{year}-12-31')
                progress(f'Extracting {city}: {a} to {b}')
                frames.append(extract_city(city, a, b, session))
    return pd.concat(frames, ignore_index=True)
