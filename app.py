"""PakWeather Analytics — Streamlit dashboard for validated SQLite records."""
import pandas as pd
import plotly.express as px
import streamlit as st
from config import CITIES, DATA_DIR, MEASURES, SEASONS
from load import read_database
from pipeline import run_pipeline
from eda import monthly_summary, city_summary, seasonal_summary, correlation, extreme_days

st.set_page_config(page_title='PakWeather Analytics', page_icon='🌦️', layout='wide')
# Presentation only: ETL, data validation and database files are unchanged.
CITY_COLORS = {'Lahore': '#087F8C', 'Karachi': '#2563EB', 'Islamabad': '#8B5CF6',
               'Multan': '#D97706', 'Peshawar': '#DB2777'}
px.defaults.template = 'plotly_white'
px.defaults.color_discrete_map = CITY_COLORS
px.defaults.category_orders = {'city': list(CITIES)}

st.markdown("""
<style>
.stApp {background: #f3f7fb;}
[data-testid="stHeader"] {background: rgba(243,247,251,.92);}
.block-container {max-width: 1500px; padding-top: 2.7rem; padding-bottom: 2rem;}
[data-testid="stSidebar"] {background: #eaf2f7; border-right: 1px solid #dce6ed;}
[data-testid="stSidebar"] .stButton button {width: 100%; border-radius: 10px; font-weight: 650;}
[data-testid="stMetric"] {background: #fff; border: 1px solid #dce6ed; border-top: 3px solid #087f8c;
 border-radius: 14px; padding: 17px 15px; box-shadow: 0 4px 15px rgba(18,45,70,.045); min-height: 122px;}
[data-testid="stMetricLabel"] {color: #496276;}
[data-testid="stMetricValue"] {font-weight: 700; font-size: clamp(1.35rem, 2.35vw, 2.1rem); color: #142f43;}
[data-testid="stPlotlyChart"] {background: #fff; border: 1px solid #dce6ed; border-radius: 14px;
 padding: 6px 8px; box-shadow: 0 4px 16px rgba(18,45,70,.035); overflow: hidden;}
[data-testid="stTabs"] [data-baseweb="tab-list"] {gap: 5px; background: #fff; border: 1px solid #dce6ed;
 border-radius: 12px; padding: 5px; flex-wrap: wrap;}
[data-testid="stTabs"] [data-baseweb="tab"] {border-radius: 8px; padding: 8px 12px; height: auto; white-space: normal;}
[data-testid="stTabs"] [aria-selected="true"] {background: #e0f2f3; color: #075e68; font-weight: 700;}
[data-testid="stTabs"] [data-baseweb="tab-highlight"] {background: transparent;}
.pw-hero {position: relative; overflow: hidden; border-radius: 20px; padding: 29px 30px 27px;
 background: linear-gradient(115deg,#102c46 0%,#124d65 60%,#087f8c 100%); color: #fff;
 box-shadow: 0 10px 26px rgba(14,52,75,.14); margin-bottom: 16px;}
.pw-hero:after {content: ''; position: absolute; width: 220px; height: 220px; border: 1px solid rgba(255,255,255,.16);
 border-radius: 50%; right: -55px; top: -75px; box-shadow: 0 0 0 24px rgba(255,255,255,.04),0 0 0 52px rgba(255,255,255,.035); pointer-events:none;}
.pw-kicker {font-size: .73rem; font-weight: 700; letter-spacing: .14em; color: #b3e8e9; margin-bottom: 8px;}
.pw-title {font-size: clamp(1.65rem,3.2vw,2.7rem); line-height: 1.13; font-weight: 760; letter-spacing: -.035em; margin: 0 0 8px;}
.pw-sub {font-size: .98rem; color: #dcecf5; max-width: 650px; margin: 0 0 18px;}
.pw-pill {display: inline-block; border: 1px solid rgba(255,255,255,.28); color: #e5f8fb; border-radius: 99px;
 font-size: .72rem; padding: 5px 10px; margin: 0 5px 4px 0; background: rgba(255,255,255,.07);}
.pw-brand {font-size: 1.1rem; font-weight: 750; color: #133b51; margin-bottom: 1px;}
.pw-side-sub {color: #526b7d; font-size: .78rem; margin-bottom: 12px;}
@media(max-width: 640px){.pw-hero{padding:22px 19px}.block-container{padding-top:2.5rem;}}
</style>
<div class="pw-hero">
 <div class="pw-kicker">PAKISTAN / HISTORICAL WEATHER INTELLIGENCE</div>
 <div class="pw-title">PakWeather Analytics</div>
 <p class="pw-sub">Explore temperature, rainfall, humidity and seasonal patterns across five major Pakistani cities.</p>
 <span class="pw-pill">ETL + EDA</span><span class="pw-pill">Historical reanalysis</span><span class="pw-pill">Interactive analytics</span>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown('<div class="pw-brand">◉ PakWeather</div><div class="pw-side-sub">DATA EXPLORER · PROJECT 01</div>', unsafe_allow_html=True)
    st.header('01 · Data source')
    mode = st.radio('Dataset', ['Real weather (ERA5)', 'Synthetic demo — testing only'])
    demo = mode.startswith('Synthetic')
    destination = DATA_DIR / 'demo' if demo else DATA_DIR
    st.caption('Default extraction: 2021–2025, five cities. Data is stored locally in SQLite and CSV.')
    if st.button('Run ETL / rebuild dataset', type='primary'):
        status = st.empty()
        try:
            with st.spinner('Extracting and processing data…'):
                report = run_pipeline(demo=demo, progress=status.info)
            status.success(f"Saved {report['valid_daily_rows']:,} valid daily records.")
        except Exception as exc:
            status.error(f'ETL failed: {exc}. Existing database is not replaced on extraction failure.')

if demo:
    st.warning('SYNTHETIC DEMO — these values are generated for testing. Do not use them for real weather conclusions.')
try:
    df, report, rejected = read_database(destination)
except Exception as exc:
    # No automatic fallback to fake data.
    st.info('No readable dataset yet. Click Run ETL / rebuild dataset in the sidebar, or run python pipeline.py locally.')
    if not isinstance(exc, FileNotFoundError):
        st.error(str(exc))
    st.stop()

if bool(report.get('demo')) != demo:
    st.error('Dataset source does not match the selected mode. Rebuild the dataset.')
    st.stop()

st.caption(f"Source: {report['source']} | Requested period: {report['start']} to {report['end']} | Full dataset coverage: {report['coverage_pct']}%")
with st.sidebar:
    st.divider()
    st.header('02 · Filters')
    st.caption('Customize the charts and statistics.')
    cities = st.multiselect('Cities', list(CITIES), default=list(CITIES))
    start, end = pd.Timestamp(report['start']).date(), pd.Timestamp(report['end']).date()
    dates = st.date_input('Date range', value=(start, end), min_value=start, max_value=end)
    seasons = st.multiselect('Seasons', SEASONS, default=SEASONS)
if not isinstance(dates, (tuple, list)) or len(dates) != 2:
    st.info('Select both start and end dates.')
    st.stop()
filtered = df[df.city.isin(cities) & df.season.isin(seasons) & df.date.between(pd.Timestamp(dates[0]), pd.Timestamp(dates[1]))].copy()
if filtered.empty:
    st.warning('No validated records match these filters.')
    st.stop()

st.subheader('Weather overview')
st.caption(f"Showing {len(filtered):,} of {len(df):,} validated daily records · {len(cities)} selected cities · {len(seasons)} selected seasons")
a, b, c, d = st.columns(4)
a.metric('Daily city records', f'{len(filtered):,}')
b.metric('Mean temperature', f'{filtered.temperature_mean.mean():.1f} °C')
c.metric('Mean humidity', f'{filtered.humidity_mean.mean():.1f}%')
d.metric('Highest hourly temperature', f'{filtered.temperature_max.max():.1f} °C')


def chart(fig):
    # Keep color identity fixed when cities are filtered out.
    fig.update_layout(
        template='plotly_white', paper_bgcolor='#ffffff', plot_bgcolor='#ffffff',
        font=dict(family='Arial, sans-serif', size=12, color='#43596b'),
        title=dict(font=dict(size=17, color='#142f43'), x=0.03),
        margin=dict(l=20, r=20, t=68, b=40), height=395,
        legend=dict(orientation='h', yanchor='bottom', y=1.01, xanchor='right', x=1,
                    title_text=''), hoverlabel=dict(bgcolor='white', font_color='#142f43'),
        hovermode='closest')
    fig.update_xaxes(showgrid=False, linecolor='#dce6ed', zeroline=False, automargin=True)
    fig.update_yaxes(gridcolor='#e8eef4', zerolinecolor='#dce6ed', automargin=True)
    fig.update_traces(selector=dict(type='scatter', mode='lines+markers'), line=dict(width=2.5), marker=dict(size=5))
    st.plotly_chart(fig, use_container_width=True, config={'displaylogo': False, 'responsive': True})

trends, compare, explore, quality, records = st.tabs(['Trends', 'City comparison', 'Explore & extremes', 'Data quality', 'Records & export'])
with trends:
    st.subheader('Weather trends')
    st.caption('Explore monthly patterns across your selected cities and dates.')
    monthly = monthly_summary(filtered)
    chart(px.line(monthly, x='period', y='temperature_mean', color='city', markers=True,
                  title='Monthly mean temperature', labels={'period':'Month', 'temperature_mean':'Temperature (°C)'}))
    chart(px.bar(monthly, x='period', y='precipitation', color='city', barmode='group',
                 title='Monthly precipitation totals for retained days', labels={'period':'Month', 'precipitation':'Precipitation (mm)'}, hover_data=['days']))
    chart(px.line(monthly, x='period', y='humidity_mean', color='city', title='Monthly mean humidity',
                  labels={'period':'Month', 'humidity_mean':'Humidity (%)'}))
    st.caption('Monthly values reflect selected, validated days only; partial months and missing days can affect comparisons.')
with compare:
    st.subheader('Compare cities')
    st.caption('Compare validated observations for the selected period.')
    summary = city_summary(filtered)
    col1, col2 = st.columns(2)
    with col1:
        chart(px.bar(summary, x='city', y='temperature_mean', color='city', title='Mean temperature by city', labels={'temperature_mean':'Temperature (°C)'}))
    with col2:
        chart(px.bar(summary, x='city', y='precipitation', color='city', title='Total precipitation by city (retained days)', labels={'precipitation':'Precipitation (mm)'}, hover_data=['days']))
    st.dataframe(summary.round(2), hide_index=True, use_container_width=True)
    seasonal = seasonal_summary(filtered)
    chart(px.bar(seasonal, x='season', y='temperature_mean', color='city', barmode='group', category_orders={'season': SEASONS},
                 title='Seasonal temperature comparison', labels={'temperature_mean':'Temperature (°C)'}))
    chart(px.bar(seasonal, x='season', y='precipitation_daily_mean', color='city', barmode='group', category_orders={'season': SEASONS},
                 title='Mean daily precipitation by season', labels={'precipitation_daily_mean':'mm/day'}))
    st.caption('Seasons are defined for this project: Dec–Feb winter; Mar–Apr spring; May–Jun summer; Jul–Sep monsoon; Oct–Nov autumn.')
with explore:
    st.subheader('Distributions and relationships')
    measure = st.selectbox('Variable to explore', MEASURES, format_func=lambda x: x.replace('_', ' ').title())
    chart(px.histogram(filtered, x=measure, color='city', nbins=35, opacity=.65, barmode='overlay', title=f'Distribution: {measure.replace("_", " ").title()}'))
    chart(px.box(filtered, x='city', y=measure, color='city', title=f'Box plot: {measure.replace("_", " ").title()}'))
    chart(px.scatter(filtered, x='temperature_mean', y='humidity_mean', color='city', opacity=.5, title='Temperature vs humidity',
                     labels={'temperature_mean':'Temperature (°C)', 'humidity_mean':'Humidity (%)'}))
    chart(px.imshow(correlation(filtered), zmin=-1, zmax=1, color_continuous_scale='RdBu_r', text_auto='.2f', title='Pearson correlation heatmap'))
    st.caption('Correlation is association, not causation. Constant or insufficient data can produce undefined correlations.')
    st.subheader('Extreme-day exploration')
    hot = st.slider('Hot day threshold (°C)', 25, 55, 40)
    wet = st.slider('Wet day threshold (mm)', 1, 150, 25)
    extreme = extreme_days(filtered, hot, wet)
    st.write(f'{len(extreme):,} daily city records meet either threshold. These are project-defined thresholds, not official weather warnings.')
    st.dataframe(extreme.sort_values('temperature_max', ascending=False), hide_index=True, use_container_width=True)
with quality:
    st.subheader('ETL validation report (full dataset, not filtered)')
    a, b, c = st.columns(3)
    a.metric('Expected records', f"{report['expected_daily_rows']:,}")
    b.metric('Accepted', f"{report['valid_daily_rows']:,}")
    c.metric('Rejected', f"{report['rejected_daily_rows']:,}")
    st.progress(float(report['coverage_pct']) / 100, text=f"Full dataset coverage: {report['coverage_pct']}%")
    st.write('Incomplete days are rejected instead of filling missing rainfall with zero. Exact duplicates are removed; conflicting hourly duplicates are rejected.')
    st.json(report, expanded=False)
    st.dataframe(rejected, hide_index=True, use_container_width=True)
    st.download_button('Download rejected records', rejected.to_csv(index=False).encode(), 'rejected.csv', 'text/csv')
with records:
    st.subheader('Descriptive statistics')
    st.dataframe(filtered[MEASURES].describe().round(2), use_container_width=True)
    st.subheader('Validated daily records')
    st.dataframe(filtered, hide_index=True, use_container_width=True)
    filename = 'SYNTHETIC_demo_filtered.csv' if demo else 'pakweather_filtered.csv'
    st.download_button('Download filtered CSV', filtered.to_csv(index=False).encode(), filename, 'text/csv')

st.divider()
st.caption('Source: Open-Meteo Historical Weather API / Copernicus ERA5. Reanalysis estimates, not direct station observations. Temperature and wind extremes represent hourly sampled values.')
st.markdown('[Open-Meteo documentation](https://open-meteo.com/en/docs/historical-weather-api) · [ERA5 reference](https://doi.org/10.1002/qj.3803)')
