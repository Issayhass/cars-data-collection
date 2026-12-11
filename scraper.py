"""Scraping (Selenium only) and cleaning functions for the two sources:
Dakar-Auto (cars) and Gaaraas (Dakar car listings)."""
import shutil
import pandas as pd


# ----------------------------------------------------------------------
# Browser
# ----------------------------------------------------------------------
def get_driver():
    """Launch a headless Chrome/Chromium browser (works locally and on Streamlit Cloud)."""
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.chrome.service import Service

    options = Options()
    options.add_argument('--headless=new')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--window-size=1920,1080')

    # On Streamlit Cloud, Chromium and its driver are installed by packages.txt
    chromium = shutil.which('chromium') or shutil.which('chromium-browser')
    chromedriver = shutil.which('chromedriver')
    if chromium and chromedriver:
        options.binary_location = chromium
        return webdriver.Chrome(service=Service(chromedriver), options=options)
    # Locally: Selenium finds the driver by itself
    return webdriver.Chrome(options=options)


# ----------------------------------------------------------------------
# Source 1: Dakar-Auto
# ----------------------------------------------------------------------
def scrape_dakar_auto(n_pages, on_page=None):
    """Scrape the first n_pages of Dakar-Auto cars. Returns the raw DataFrame."""
    from selenium.webdriver.common.by import By

    driver = get_driver()
    df = pd.DataFrame()
    try:
        for index_page in range(1, n_pages + 1):
            url = f'https://dakar-auto.com/senegal/voitures-4?&page={index_page}'
            driver.get(url)
            Containers = driver.find_elements(By.CSS_SELECTOR, 'div.listings-cards__list-item')
            # if the page is empty, we are after the last page: stop
            if len(Containers) == 0:
                break
            data = []
            for Container in Containers:
                try:
                    link = Container.find_element(By.CSS_SELECTOR, 'h2.listing-card__header__title a').get_attribute('href')
                    title = Container.find_element(By.CSS_SELECTOR, 'h2.listing-card__header__title a').text.strip()
                    brand = link.split('/')[-3].replace('-', ' ').title()
                    model = link.split('/')[-2].replace('-', ' ').upper()
                    year = title.split()[-1]
                    condition = Container.find_element(By.CSS_SELECTOR, 'small.badge').text.strip()
                    category = Container.find_element(By.CSS_SELECTOR, 'h4.listing-card__header__category').text.replace(condition, '').strip()
                    price = ' '.join(Container.find_element(By.CSS_SELECTOR, 'h3.listing-card__header__price').text.split())
                    mileage = Container.find_elements(By.XPATH, ".//i[contains(@class, 'icon-road-perspective')]/ancestor::li")
                    transmission = Container.find_elements(By.XPATH, ".//i[contains(@class, 'icon-gear-icon')]/ancestor::li")
                    fuel = Container.find_elements(By.XPATH, ".//i[contains(@class, 'icon-fuel')]/ancestor::li")
                    owner = Container.find_element(By.CSS_SELECTOR, 'p.time-author a').text.strip()
                    img_link = Container.find_element(By.TAG_NAME, 'img').get_attribute('src')
                    dic = {
                        'link': link,
                        'brand': brand,
                        'model': model,
                        'year': year,
                        'condition': condition,
                        'price': price,
                        'mileage': mileage[0].text.strip() if mileage else None,
                        'transmission': transmission[0].text.strip() if transmission else None,
                        'fuel': fuel[0].text.strip() if fuel else None,
                        'owner': owner,
                        'img_link': img_link,
                        'category': category,
                    }
                    data.append(dic)
                except Exception:
                    pass
            DF = pd.DataFrame(data)
            df = pd.concat([df, DF], axis=0).reset_index(drop=True)
            if on_page:
                on_page(index_page, n_pages)
    finally:
        driver.quit()
    return df


def clean_dakar_auto(df):
    """Cleaning of the Dakar-Auto data (same steps as the notebook)."""
    df = df.copy()
    if df.empty:
        return df
    # remove duplicates (one ad = one link), then drop the link
    df = df.drop_duplicates(subset='link').reset_index(drop=True)
    df = df.drop(columns='link')
    # keep only the digits of price and mileage
    df['price'] = df['price'].str.replace(r'\D', '', regex=True)
    df['mileage'] = df['mileage'].str.replace(r'\D', '', regex=True)
    # remove extra spaces in the text variables
    for col in ['brand', 'model', 'condition', 'transmission', 'fuel', 'owner', 'category']:
        df[col] = df[col].str.replace(r'\s+', ' ', regex=True).str.strip()
    # remove the word 'Par' in front of the owner name
    df['owner'] = df['owner'].str.replace(r'^Par\s+', '', regex=True)
    # convert the variables
    df['price'] = pd.to_numeric(df['price'], errors='coerce')
    df['mileage'] = pd.to_numeric(df['mileage'], errors='coerce')
    df['year'] = pd.to_numeric(df['year'], errors='coerce')
    return df


# ----------------------------------------------------------------------
# Source 2: Gaaraas
# ----------------------------------------------------------------------
def scrape_gaaraas(n_pages, on_page=None):
    """Scrape the first n_pages of Gaaraas listings. Returns the raw DataFrame."""
    from selenium.webdriver.common.by import By

    driver = get_driver()
    df = pd.DataFrame()
    try:
        for index_page in range(1, n_pages + 1):
            url = f'https://www.gaaraas.com/fr/users/dakar-auto?page={index_page}'
            driver.get(url)
            Containers = driver.find_elements(By.CSS_SELECTOR, 'a.common-ad-card')
            if len(Containers) == 0:
                break
            data = []
            for Container in Containers:
                try:
                    link = Container.get_attribute('href')
                    title = Container.find_element(By.CSS_SELECTOR, 'div.specification-section h4').get_attribute('title').strip()
                    price = Container.find_elements(By.CSS_SELECTOR, 'span.price')
                    mileage = Container.find_elements(By.CSS_SELECTOR, 'div.ad-vehicle-mileage div.value')
                    gearbox = Container.find_elements(By.CSS_SELECTOR, 'div.transmission span')
                    region = Container.find_element(By.CSS_SELECTOR, 'div.location').text.strip()
                    dic = {
                        'link': link,
                        'title': title,
                        'price': price[0].text.strip() if price else None,
                        'mileage': mileage[0].text.strip() if mileage else None,
                        'gearbox': gearbox[0].text.strip() if gearbox else None,
                        'region': region,
                    }
                    data.append(dic)
                except Exception:
                    pass
            DF = pd.DataFrame(data)
            df = pd.concat([df, DF], axis=0).reset_index(drop=True)
            if on_page:
                on_page(index_page, n_pages)
    finally:
        driver.quit()
    return df


TWO_WORDS_BRANDS = ['Land Rover', 'Alfa Romeo', 'Aston Martin', 'Rolls Royce', 'Great Wall']


def clean_gaaraas(df):
    """Cleaning of the Gaaraas data (same steps as the notebook)."""
    df = df.copy()
    if df.empty:
        return df
    df = df.drop_duplicates(subset='link').reset_index(drop=True)
    df = df.drop(columns='link')
    # split the title: year, brand, model
    df['year'] = df['title'].str.split().str[0]
    df['brand'] = df['title'].str.split().str[1]
    df['model'] = df['title'].str.split().str[2:].str.join(' ')
    for b in TWO_WORDS_BRANDS:
        mask = df['title'].str.contains(f'^\\d+ {b} ', regex=True)
        df.loc[mask, 'brand'] = b
        df.loc[mask, 'model'] = df.loc[mask, 'title'].str.replace(f'^\\d+ {b} ', '', regex=True)
    df = df.drop(columns='title')
    # keep only the digits of price and mileage
    df['price'] = df['price'].str.replace(r'\D', '', regex=True)
    df['mileage'] = df['mileage'].str.replace(r'\D', '', regex=True)
    # remove extra spaces and normalise the special dash (Mercedes-Benz)
    for col in ['brand', 'model', 'gearbox', 'region']:
        df[col] = df[col].str.replace(r'\s+', ' ', regex=True).str.strip()
    df['brand'] = df['brand'].str.replace('‒', '-', regex=False)
    # convert the variables
    df['price'] = pd.to_numeric(df['price'], errors='coerce')
    df['mileage'] = pd.to_numeric(df['mileage'], errors='coerce')
    df['year'] = pd.to_numeric(df['year'], errors='coerce')
    return df[['brand', 'model', 'year', 'price', 'mileage', 'gearbox', 'region']]
