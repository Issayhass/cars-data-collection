import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

from scraper import scrape_dakar_auto, clean_dakar_auto, scrape_gaaraas, clean_gaaraas

# ----------------------------------------------------------------------
# Settings
# ----------------------------------------------------------------------
st.set_page_config(page_title='Cars data collection', page_icon='🚗', layout='wide')

BASE = Path(__file__).parent
DATA = BASE / 'data'
DB_PATH = DATA / 'Dakar_auto.db'

KOBO_URL = 'https://ee.kobotoolbox.org/x/i2gCB4rD'
GOOGLE_FORM_URL = 'https://docs.google.com/forms/d/e/1FAIpQLSdVSYVbQKVq8rMFlBShkoUYHTmixfEDR2U9og3R3npe1KGPlw/viewform'

SOURCES = {
    'Dakar-Auto (cars in Senegal)': {
        'scrape': scrape_dakar_auto, 'clean': clean_dakar_auto,
        'table': 'Cars_table', 'scraped_table': 'Scraped_Cars_table',
        'raw_csv': 'dakar_auto_raw.csv', 'max_pages': 30,
    },
    'Gaaraas (Dakar car listings)': {
        'scrape': scrape_gaaraas, 'clean': clean_gaaraas,
        'table': 'Gaaraas_table', 'scraped_table': 'Scraped_Gaaraas_table',
        'raw_csv': 'gaaraas_raw.csv', 'max_pages': 13,
    },
}


@st.cache_data
def read_table(table):
    """Read a table of the SQL database."""
    conn = sqlite3.connect(DB_PATH)
    try:
        return pd.read_sql_query(f'SELECT * FROM {table}', conn)
    finally:
        conn.close()


@st.cache_data
def read_raw_preview(path):
    """Preview (20 rows) and size of a raw CSV file."""
    preview = pd.read_csv(path, nrows=20)
    n_rows = sum(1 for _ in open(path, encoding='utf-8')) - 1
    return preview, n_rows


def to_csv(df):
    return df.to_csv(index=False).encode('utf-8')


# ----------------------------------------------------------------------
# Sidebar
# ----------------------------------------------------------------------
st.sidebar.title('🚗 Cars data collection')
page = st.sidebar.radio('Navigation', [
    'Home', 'Scrape data', 'Raw data (no-code)', 'Dashboard', 'Evaluation forms'])

# ----------------------------------------------------------------------
# Home
# ----------------------------------------------------------------------
if page == 'Home':
    st.title('Cars data collection app')
    st.write(
        'This application collects and shows data on cars for sale in Senegal, '
        'from two sources: **Dakar-Auto** and **Gaaraas**.')
    st.markdown(
        '- **Scrape data**: scrape several pages live with Selenium and clean the data.\n'
        '- **Raw data (no-code)**: download the raw data collected with the Web Scraper extension.\n'
        '- **Dashboard**: explore the cleaned data stored in the SQL database.\n'
        '- **Evaluation forms**: give your feedback (Kobo or Google Forms).')

# ----------------------------------------------------------------------
# Scrape data (Selenium, several pages)
# ----------------------------------------------------------------------
elif page == 'Scrape data':
    st.title('Scrape data over multiple pages')
    st.caption('Scraping is done with Selenium. Keep the number of pages small: each page takes a few seconds.')

    source_name = st.selectbox('Source', list(SOURCES.keys()))
    source = SOURCES[source_name]
    n_pages = st.number_input('Number of pages to scrape', min_value=1, max_value=source['max_pages'], value=2)

    if st.button('Start scraping'):
        progress = st.progress(0.0, text='Starting the browser...')

        def on_page(i, total):
            progress.progress(i / total, text=f'Page {i} / {total}')

        try:
            raw = source['scrape'](int(n_pages), on_page)
            st.session_state['scraped_raw'] = raw
            st.session_state['scraped_clean'] = source['clean'](raw)
            st.session_state['scraped_source'] = source_name
            progress.empty()
        except Exception as e:
            progress.empty()
            st.error('The scraping could not be done in this environment '
                     '(the browser may not be available on the server).')
            st.exception(e)

    if st.session_state.get('scraped_source') == source_name and 'scraped_clean' in st.session_state:
        raw = st.session_state['scraped_raw']
        clean = st.session_state['scraped_clean']
        st.success(f'{len(raw)} ads scraped, {len(clean)} ads after cleaning.')
        st.subheader('Cleaned data')
        st.dataframe(clean, use_container_width=True)
        col1, col2 = st.columns(2)
        col1.download_button('Download the cleaned data (CSV)', to_csv(clean),
                             file_name='scraped_clean.csv', mime='text/csv')
        if col2.button('Save in the SQL database'):
            DATA.mkdir(exist_ok=True)
            conn = sqlite3.connect(DB_PATH)
            clean.to_sql(source['scraped_table'], conn, index=False, if_exists='replace')
            conn.close()
            st.success(f"Saved in the table {source['scraped_table']} of Dakar_auto.db")

# ----------------------------------------------------------------------
# Raw data (Web Scraper, no-code)
# ----------------------------------------------------------------------
elif page == 'Raw data (no-code)':
    st.title('Raw data collected with Web Scraper (no-code)')
    st.caption('These files were scraped with the Web Scraper Chrome extension and are not cleaned.')

    for source_name, source in SOURCES.items():
        st.subheader(source_name)
        path = DATA / source['raw_csv']
        if path.exists():
            preview, n_rows = read_raw_preview(path)
            st.write(f'{n_rows:,} rows, {preview.shape[1]} columns (preview of the first 20 rows)'.replace(',', ' '))
            st.dataframe(preview, use_container_width=True)
            st.download_button(f'Download {source["raw_csv"]}', path.read_bytes(),
                               file_name=source['raw_csv'], mime='text/csv')
        else:
            st.warning(f'The file data/{source["raw_csv"]} was not found.')

# ----------------------------------------------------------------------
# Dashboard (cleaned data from the SQL database)
# ----------------------------------------------------------------------
elif page == 'Dashboard':
    st.title('Dashboard of the cleaned data')

    if not DB_PATH.exists():
        st.warning('The database data/Dakar_auto.db was not found.')
        st.stop()

    source_name = st.selectbox('Source', list(SOURCES.keys()))
    source = SOURCES[source_name]
    try:
        df = read_table(source['table'])
    except Exception as e:
        st.error(f"The table {source['table']} could not be read.")
        st.exception(e)
        st.stop()

    # filters
    st.sidebar.header('Filters')
    brands = sorted(df['brand'].dropna().unique())
    selected_brands = st.sidebar.multiselect('Brand', brands)
    years = df['year'][df['year'].between(1950, 2035)].dropna()
    if not years.empty:
        y_min, y_max = int(years.min()), int(years.max())
        year_range = st.sidebar.slider('Year', y_min, y_max, (y_min, y_max))
    else:
        year_range = (1950, 2035)
    data = df.copy()
    if selected_brands:
        data = data[data['brand'].isin(selected_brands)]
    data = data[data['year'].between(year_range[0], year_range[1]) | data['year'].isna()]

    # key numbers
    k1, k2, k3 = st.columns(3)
    k1.metric('Number of ads', f'{len(data):,}'.replace(',', ' '))
    k2.metric('Median price (FCFA)', f"{data['price'].median():,.0f}".replace(',', ' ') if data['price'].notna().any() else '-')
    k3.metric('Median mileage (km)', f"{data['mileage'].median():,.0f}".replace(',', ' ') if data['mileage'].notna().any() else '-')

    c1, c2 = st.columns(2)
    with c1:
        st.subheader('Top 10 brands (number of ads)')
        st.bar_chart(data['brand'].value_counts().head(10))
    with c2:
        st.subheader('Median price by brand (top 10 brands, FCFA)')
        top = data['brand'].value_counts().head(10).index
        st.bar_chart(data[data['brand'].isin(top)].groupby('brand')['price'].median().sort_values(ascending=False))

    c3, c4 = st.columns(2)
    category_col = 'fuel' if 'fuel' in data.columns else 'gearbox'
    other_col = 'category' if 'category' in data.columns else 'region'
    with c3:
        st.subheader(f'Ads by {category_col}')
        st.bar_chart(data[category_col].value_counts())
    with c4:
        st.subheader(f'Ads by {other_col}')
        st.bar_chart(data[other_col].value_counts().head(10))

    st.subheader('Price by year of the car')
    scatter = data[['year', 'price']].dropna()
    scatter = scatter[scatter['year'].between(1950, 2035)]
    st.scatter_chart(scatter, x='year', y='price')

    with st.expander('Show the data'):
        st.dataframe(data, use_container_width=True)
        st.download_button('Download the filtered data (CSV)', to_csv(data),
                           file_name='filtered_data.csv', mime='text/csv')

# ----------------------------------------------------------------------
# Evaluation forms
# ----------------------------------------------------------------------
elif page == 'Evaluation forms':
    st.title('Evaluate the application')
    st.write('Your feedback helps us improve the application. Choose one of the two forms (about 5 to 10 minutes).')
    c1, c2 = st.columns(2)
    c1.link_button('Open the Kobo form', KOBO_URL, use_container_width=True)
    c2.link_button('Open the Google Form', GOOGLE_FORM_URL, use_container_width=True)
