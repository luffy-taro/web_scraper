import asyncio
import sys
from crawl import crawl_site_async


def print_report(pages, base_url):
    print(f"""=============================
  REPORT for {base_url}
=============================""")
    for k, v in pages.items():
        print(f"Found {v} internal links to {k}")

async def main():
    if len(sys.argv) < 2:
        print("no website provided")
        sys.exit(1)

    max_concurrency = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    max_pages = int(sys.argv[3]) if len(sys.argv) > 3 else 20

    if len(sys.argv) > 4:
        print("too many arguments provided")
        sys.exit(1)


    BASE_URL = sys.argv[1]
    print(f"starting crawl of: {BASE_URL}")
    pages = await crawl_site_async(BASE_URL, max_concurrency, max_pages)
    print_report(pages, BASE_URL)
    sys.exit(0)

if __name__ == "__main__":
    asyncio.run(main())