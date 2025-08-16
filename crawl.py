import asyncio
import time
from urllib.parse import urlparse, urljoin
from bs4 import BeautifulSoup
import requests
import aiohttp

def normalize_url(url : str) -> str:
    urlparsed = urlparse(url)
    return urlparsed.netloc + urlparsed.path


def get_urls_from_html(html_body: str, base_url: str) -> list:
    soup = BeautifulSoup(html_body, 'html.parser')
    urls = []
    for a_tag in soup.find_all('a', href=True):
        href = a_tag['href']
        if href.startswith('http'):
            urls.append(href)
        else:
            absolute_url = urljoin(base_url, href)
            urls.append(absolute_url)
    return urls


def get_html(url):
    try:
        response = requests.get(url)
        response.raise_for_status()  # Raise an error for bad responses
        # Ensure the response is in text format
        if response.headers.get('Content-Type') and 'text/html' not in response.headers['Content-Type']:
            raise ValueError(f"Expected HTML content, got {response.headers['Content-Type']}")
        
        return response.text
    except requests.RequestException as e:
        print(f"Error fetching {url}: {e}")
        return None
    

class AsyncCrawler:
    def __init__(self, base_url, max_concurrency=1, max_pages=1) -> None:
        self.base_url = base_url
        self.base_domain = urlparse(base_url).netloc
        self.pages = {}
        self.lock = asyncio.Lock()
        self.max_concurrency = max_concurrency
        self.semaphore = asyncio.Semaphore(self.max_concurrency)
        self.session = None
        self.max_pages = max_pages

    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.session.close()

    async def add_page_visit(self, normalized_url):
        async with self.lock:
            if normalized_url in self.pages:
                self.pages[normalized_url] += 1
                return False
            else:
                self.pages[normalized_url] = 1
                return True

    async def get_html(self, url):
        try:
            async with self.session.get(url) as response:
                if response.status >= 400:
                    print(f"Error fetching {url}: {response.status}")
                    return None
                
                content_type = response.headers.get("content-type", "")
                if "text/html" not in content_type:
                    raise Exception(f"got non-HTML response: {content_type}")

                return await response.text()

        except Exception as e:
            print(f"Error fetching {url}: {e}")
            return None


    async def crawl_page(self, current_url):
        current_url_obj = urlparse(current_url)
        if current_url_obj.netloc != self.base_domain:
            # crawl only the given domain
            return

        normalized = normalize_url(current_url)

        if self.max_pages and len(self.pages) >= self.max_pages:
            print("Reached maximum number of pages to crawl.")
            return

        if not await self.add_page_visit(normalized):
            return

        async with self.semaphore:
            print(
                f"Crawling {current_url} (Active: {self.max_concurrency - self.semaphore._value})"
            )
            html_body = await self.get_html(current_url)
            if html_body is None:
                return
            urls = get_urls_from_html(html_body, self.base_url)


        tasks = []
        for next_url in urls:
            # print(next_url)
            task = asyncio.create_task(self.crawl_page(next_url))
            tasks.append(task)
        if tasks:
            await asyncio.gather(*tasks)

    async def crawl(self):
        await self.crawl_page(self.base_url)
        return self.pages



async def crawl_site_async(url, max_concurrency, max_pages):
    async with AsyncCrawler(url, max_concurrency, max_pages) as crawler:
        return await crawler.crawl()