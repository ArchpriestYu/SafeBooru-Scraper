import mysql.connector
from playwright.sync_api import sync_playwright, Playwright
from rich import print
from urllib.parse import urljoin
import os
from dotenv import load_dotenv, find_dotenv
load_dotenv(find_dotenv())

db = mysql.connector.connect(
    host = 'localhost',
    user = os.getenv('DATABASE_USER'),
    password = os.getenv('DATABASE_PASSWORD'),
    database = 'miyabiart',
)
mycursor = db.cursor()

def run(playwright: Playwright):
    startUrl = 'https://safebooru.org/index.php?page=post&s=list&tags=hoshimi_miyabi'
    browser = playwright.chromium.launch()
    page = browser.new_page()
    pid = 0
    page.goto(startUrl)
    
    while True:
        page.goto(f'{startUrl}&pid={pid}')
        postLinks = [
            urljoin(page.url, a.get_attribute('href'))
            for a in page.locator('span.thumb a').all()
        ]
        if not postLinks:  # no posts left
            break
        print(f'pid={pid}: {len(postLinks)} posts')

        for link in postLinks:
            page.goto(link) #go to each thumbail (post)
            image = page.locator('img#image')
            if image.count() == 0:
                print('No image, skipping:', link)
                page.wait_for_timeout(1500)
                continue
            ImageSource = image.get_attribute('src')
            ArtLink = urljoin(page.url, ImageSource)
            ArtSource = None
            source = page.locator('#stats li', has_text='Source:')
            if source.count() > 0:  # if source section exists
                a = source.first.locator('a')
                if a.count() > 0:  # if it has a link
                    ArtSource = a.first.get_attribute('href')
                else:
                      ArtSource = source.first.inner_text()

            mycursor.execute(
                'INSERT IGNORE INTO Arts (BooruLink, SrcLink) VALUES (%s, %s)',
                (ArtLink, ArtSource)
            )
            db.commit()
            if mycursor.rowcount == 0:
                print('Not saved:', ArtLink)
                mycursor.execute('SHOW WARNINGS')
                print(mycursor.fetchall()) 
            page.wait_for_timeout(1500)
        pid += 42


with sync_playwright() as playwright:
    run(playwright)

