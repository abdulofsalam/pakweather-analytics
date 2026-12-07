# Vercel deployment add-on

Copy `export_web.py` and the `web/` folder into the existing PakWeather project root (the folder containing `app.py` and `data/weather.db`). Keep all original Python files, database and Streamlit app.

In the original project terminal run:

```powershell
.\.venv\Scripts\python.exe export_web.py
.\.venv\Scripts\python.exe -m http.server 8000 --directory web
```

Open http://localhost:8000. Test the five tabs and filters. Ctrl+C stops the preview.

The exporter uses the real SQLite weather table and quality report, rejects synthetic data and copies the locally installed Plotly JavaScript bundle into `web/`. Commit both `web/weather.json` and `web/plotly.min.js` along with the source files. No external CDN or API calls are needed for the online dashboard.

```powershell
git add export_web.py web README-VERCEL.md
git status
git commit -m "Add Vercel-ready weather dashboard"
git push
```

On Vercel import your existing GitHub repository. Set Root Directory to `web`, Framework Preset to `Other`, leave Build Command empty (disable any override that invokes a build), and set Output Directory to `.` if needed. Deploy. Use the production URL Vercel assigns. Test it in a private browser window.

This static frontend performs interactive EDA on the exported, validated dataset. ETL continues to run locally in Python, with Pandas, Pydantic and SQLite; the original Streamlit application retains its Run ETL button. To refresh the Vercel dataset, rerun the real pipeline and exporter, then commit and push the updated snapshot. No server-side SQLite writes or live ETL trigger on Vercel. Do not submit a demo dataset as real data.
