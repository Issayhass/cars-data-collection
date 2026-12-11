# Cars data collection (Dakar-Auto and Gaaraas)

Streamlit app: live scraping (Selenium), raw data download (Web Scraper), dashboard (SQL database), evaluation forms (Kobo and Google Forms).

## Files
- `app.py`: the Streamlit application
- `scraper.py`: Selenium scraping and cleaning functions
- `requirements.txt`, `packages.txt`: Python packages and Chromium for Streamlit Cloud
- `data/Dakar_auto.db`: SQL database (tables `Cars_table` and `Gaaraas_table`)
- `data/dakar_auto_raw.csv`, `data/gaaraas_raw.csv`: raw data from the Web Scraper extension

## Run locally
    pip install -r requirements.txt
    streamlit run app.py
