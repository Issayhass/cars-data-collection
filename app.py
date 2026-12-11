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

GREEN = '#0B7A4B'
GOLD = '#F2B705'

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

# ----------------------------------------------------------------------
# Style (CSS)
# ----------------------------------------------------------------------
st.markdown(f"""
<style>
.block-container {{ padding-top: 2rem; }}
.hero {{
    background: linear-gradient(135deg, {GREEN} 0%, #13A06F 60%, {GOLD} 130%);
    padding: 2rem 2.4rem; border-radius: 18px; color: white; margin-bottom: 1.4rem;
}}
.hero h1 {{ color: white; margin: 0 0 .4rem 0; font-size: 2.2rem; }}
.hero p  {{ color: rgba(255,255,255,.93); margin: 0; font-size: 1.08rem; }}
.page-title {{ border-left: 6px solid {GOLD}; padding-left: .8rem; margin-bottom: .2rem; }}
.card {{
    border: 1px solid #E1EAE4; border-radius: 14px; padding: 1.1rem 1.2rem;
    background: #FFFFFF; box-shadow: 0 2px 8px rgba(11,122,75,.08); min-height: 150px;
}}
.card h4 {{ margin: 0 0 .4rem 0; color: {GREEN}; }}
.card p  {{ margin: 0; color: #46564D; font-size: .95rem; }}
div[data-testid="stMetric"] {{
    background: #FFFFFF; border: 1px solid #E1EAE4; border-left: 5px solid {GREEN};
    border-radius: 12px; padding: .8rem 1rem; box-shadow: 0 2px 8px rgba(11,122,75,.07);
}}
section[data-testid="stSidebar"] {{ border-right: 1px solid #E1EAE4; }}
.stButton > button, .stDownloadButton > button {{ border-radius: 10px; }}
</style>
""", unsafe_allow_html=True)


def hero(title, subtitle):
    st.markdown(f'<div class="hero"><h1>{title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)


def page_title(title, caption=None):
    st.markdown(f'<h2 class="page-title">{title}</h2>', unsafe_allow_html=True)
    if caption:
        st.caption(caption)


def card(icon, title, text):
    return f'<div class="card"><h4>{icon} {title}</h4><p>{text}</p></div>'


# ----------------------------------------------------------------------
# Data functions
# ----------------------------------------------------------------------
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


def fmt(n):
    return f'{n:,.0f}'.replace(',', ' ')


# ----------------------------------------------------------------------
# Sidebar
# ----------------------------------------------------------------------
PAGES = ['🏠 Home', '🔎 Scrape data', '📥 Raw data (no-code)', '📊 Dashboard', '📝 Evaluation forms']

st.sidebar.markdown('## 🚗 Cars data collection')
st.sidebar.caption('Dakar-Auto and Gaaraas')
page = st.sidebar.radio('Navigation', PAGES, label_visibility='collapsed')
st.sidebar.divider()
st.sidebar.caption('Data collection exam project')

# ----------------------------------------------------------------------
# Home
# ----------------------------------------------------------------------
if page == PAGES[0]:
    hero('🚗 Cars data collection',
         'Scrape, download and explore the cars for sale in Senegal, from <b>Dakar-Auto</b> and <b>Gaaraas</b>.')

    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(card('🔎', 'Scrape data', 'Scrape several pages live with Selenium and get the cleaned data.'), unsafe_allow_html=True)
    c2.markdown(card('📥', 'Raw data', 'Download the raw data collected with the Web Scraper extension (no-code).'), unsafe_allow_html=True)
    c3.markdown(card('📊', 'Dashboard', 'Explore the cleaned data stored in the SQL database with charts and filters.'), unsafe_allow_html=True)
    c4.markdown(card('📝', 'Evaluation forms', 'Give your feedback with the Kobo form or the Google Form.'), unsafe_allow_html=True)

    st.markdown('### The data at a glance')
    try:
        _, n_da = read_raw_preview(DATA / 'dakar_auto_raw.csv')
        _, n_ga = read_raw_preview(DATA / 'gaaraas_raw.csv')
        n_cars = len(read_table('Cars_table'))
        n_gaa = len(read_table('Gaaraas_table'))
        m1, m2, m3, m4 = st.columns(4)
        m1.metric('Dakar-Auto, raw (Web Scraper)', fmt(n_da))
        m2.metric('Gaaraas, raw (Web Scraper)', fmt(n_ga))
        m3.metric('Dakar-Auto, cleaned (Selenium)', fmt(n_cars))
        m4.metric('Gaaraas, cleaned (Selenium)', fmt(n_gaa))
    except Exception:
        st.info('The data files are not available yet.')

# ----------------------------------------------------------------------
# Scrape data (Selenium, several pages)
# ----------------------------------------------------------------------
elif page == PAGES[1]:
    page_title('🔎 Scrape data over multiple pages',
               'Scraping is done with Selenium. Keep the number of pages small: each page takes a few seconds.')

    with st.container(border=True):
        col_a, col_b = st.columns([2, 1])
        source_name = col_a.selectbox('Source', list(SOURCES.keys()))
        source = SOURCES[source_name]
        n_pages = col_b.number_input('Number of pages to scrape', min_value=1, max_value=source['max_pages'], value=2)
        start = st.button('🚀 Start scraping', type='primary')

    if start:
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
        col1.download_button('⬇️ Download the cleaned data (CSV)', to_csv(clean),
                             file_name='scraped_clean.csv', mime='text/csv')
        if col2.button('💾 Save in the SQL database'):
            DATA.mkdir(exist_ok=True)
            conn = sqlite3.connect(DB_PATH)
            clean.to_sql(source['scraped_table'], conn, index=False, if_exists='replace')
            conn.close()
            st.success(f"Saved in the table {source['scraped_table']} of Dakar_auto.db")

# ----------------------------------------------------------------------
# Raw data (Web Scraper, no-code)
# ----------------------------------------------------------------------
elif page == PAGES[2]:
    page_title('📥 Raw data collected with Web Scraper (no-code)',
               'These files were scraped with the Web Scraper Chrome extension and are not cleaned.')

    for source_name, source in SOURCES.items():
        with st.container(border=True):
            st.subheader(source_name)
            path = DATA / source['raw_csv']
            if path.exists():
                preview, n_rows = read_raw_preview(path)
                c1, c2 = st.columns(2)
                c1.metric('Rows', fmt(n_rows))
                c2.metric('Columns', preview.shape[1])
                st.caption('Preview of the first 20 rows')
                st.dataframe(preview, use_container_width=True)
                st.download_button(f'⬇️ Download {source["raw_csv"]}', path.read_bytes(),
                                   file_name=source['raw_csv'], mime='text/csv')
            else:
                st.warning(f'The file data/{source["raw_csv"]} was not found.')

# ----------------------------------------------------------------------
# Dashboard (cleaned data from the SQL database)
# ----------------------------------------------------------------------
elif page == PAGES[3]:
    page_title('📊 Dashboard of the cleaned data', 'Data cleaned with Selenium and read from the SQL database.')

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
    k1, k2, k3, k4 = st.columns(4)
    k1.metric('Number of ads', fmt(len(data)))
    k2.metric('Median price (FCFA)', fmt(data['price'].median()) if data['price'].notna().any() else '-')
    k3.metric('Median mileage (km)', fmt(data['mileage'].median()) if data['mileage'].notna().any() else '-')
    k4.metric('Number of brands', data['brand'].nunique())

    c1, c2 = st.columns(2)
    with c1.container(border=True):
        st.subheader('Top 10 brands')
        st.caption('Number of ads')
        st.bar_chart(data['brand'].value_counts().head(10), color=GREEN)
    with c2.container(border=True):
        st.subheader('Median price by brand')
        st.caption('Top 10 brands, FCFA')
        top = data['brand'].value_counts().head(10).index
        st.bar_chart(data[data['brand'].isin(top)].groupby('brand')['price'].median().sort_values(ascending=False),
                     color=GOLD)

    c3, c4 = st.columns(2)
    category_col = 'fuel' if 'fuel' in data.columns else 'gearbox'
    other_col = 'category' if 'category' in data.columns else 'region'
    with c3.container(border=True):
        st.subheader(f'Ads by {category_col}')
        st.bar_chart(data[category_col].value_counts(), color=GREEN)
    with c4.container(border=True):
        st.subheader(f'Ads by {other_col}')
        st.bar_chart(data[other_col].value_counts().head(10), color=GOLD)

    with st.container(border=True):
        st.subheader('Price by year of the car')
        scatter = data[['year', 'price']].dropna()
        scatter = scatter[scatter['year'].between(1950, 2035)]
        st.scatter_chart(scatter, x='year', y='price', color=GREEN)

    with st.expander('Show the data'):
        st.dataframe(data, use_container_width=True)
        st.download_button('⬇️ Download the filtered data (CSV)', to_csv(data),
                           file_name='filtered_data.csv', mime='text/csv')

# ----------------------------------------------------------------------
# Evaluation forms
# ----------------------------------------------------------------------
elif page == PAGES[4]:
    page_title('📝 Evaluate the application',
               'Your feedback helps us improve the application. Filling in a form takes about 5 to 10 minutes.')

    c1, c2 = st.columns(2)
    with c1.container(border=True):
        st.subheader('Kobo form')
        st.write('Evaluation form made with KoboToolbox.')
        st.link_button('Open the Kobo form', KOBO_URL, type='primary', use_container_width=True)
    with c2.container(border=True):
        st.subheader('Google Form')
        st.write('The same evaluation form made with Google Forms.')
        st.link_button('Open the Google Form', GOOGLE_FORM_URL, type='primary', use_container_width=True)
