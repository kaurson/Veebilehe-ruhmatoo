from datetime import datetime
from pathlib import Path
import sqlite3
import time
import feedparser
import requests
from bs4 import BeautifulSoup
from curl_cffi import requests as browser_requests
from newspaper import Article, Config

ARTICLES_PER_FEED = 8
REQUEST_DELAY_SECONDS = 1
BROWSER_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)
REQUEST_HEADERS = {
    "User-Agent": BROWSER_UA,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}
# These publishers answer a normal requests client with 403 or a bot check.
BROWSER_CLIENT_DOMAINS = (
    "theguardian.com",
    "ft.com",
    "forbes.com",
    "bloomberg.com",
    "marketwatch.com",
    "wsj.com",
    "barrons.com",
)
BLOCKED_PAGE_MARKERS = (
    "try unlimited access",
    "subscribe to read",
    "sign in to continue",
    "enable javascript",
    "access denied",
    "just a moment",
    "verify you are human",
    "px-captcha",
)

DB_NAME = Path(__file__).resolve().parent.parent / "rss_database.db"

# Earlier rows sit further down the homepage. Finance sources are last so they lead the feed.
RSS_FEEDS = [
    ("CNBC Top News", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=100003114", 4),
    ("FT Markets", "https://www.ft.com/markets?format=rss", 5),
    ("Bloomberg Markets", "https://feeds.bloomberg.com/markets/news.rss", 5),
    ("Forbes Business", "https://www.forbes.com/business/feed/", 5),
    ("MarketWatch Top Stories", "https://feeds.marketwatch.com/marketwatch/topstories", 5),
    ("NPR Economy", "https://feeds.npr.org/1017/rss.xml", 6),
    ("NPR Business", "https://feeds.npr.org/1006/rss.xml", 6),
    ("CoinDesk", "https://www.coindesk.com/arc/outboundfeeds/rss/", 6),
    ("DW Business", "https://rss.dw.com/rdf/rss-en-bus", 6),
    ("Euronews Business", "https://www.euronews.com/rss?level=theme&name=business", 6),
    ("BBC Business", "https://feeds.bbci.co.uk/news/business/rss.xml", 8),
    ("Guardian Economics", "https://www.theguardian.com/business/economics/rss", 6),
    ("Guardian Markets", "https://www.theguardian.com/business/stock-markets/rss", 6),
    ("Guardian Business", "https://www.theguardian.com/business/rss", 8),
    ("Fortune", "https://fortune.com/feed/fortune-feeds/?id=3230629", 8),
    ("CNBC Earnings", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=15839135", 8),
    ("CNBC Economy", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=20910258", 8),
    ("CNBC Business", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=10001147", 8),
    ("CNBC Finance", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=10000664", 10),
]


def init_db():
  conn = sqlite3.connect(DB_NAME)
  cursor = conn.cursor()
  cursor.execute(
      """
        CREATE TABLE IF NOT EXISTS articles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            link TEXT UNIQUE,
            published TEXT,
            summary TEXT,
            full_text TEXT,
            source TEXT,
            author TEXT
        )
    """
  )
  existing = {row[1] for row in cursor.execute("PRAGMA table_info(articles)")}
  for column in ("full_text", "author"):
    if column not in existing:
      cursor.execute(f"ALTER TABLE articles ADD COLUMN {column} TEXT")
  conn.commit()
  conn.close()


def purge_db():
  init_db()
  conn = sqlite3.connect(DB_NAME)
  cursor = conn.cursor()
  cursor.execute("DELETE FROM articles")
  cursor.execute("DELETE FROM sqlite_sequence WHERE name = 'articles'")
  conn.commit()
  conn.close()
  print("Database purged. All articles removed.")


def article_config():
  config = Config()
  config.request_timeout = 20
  config.headers = dict(REQUEST_HEADERS)
  return config


def html_to_text(html):
  soup = BeautifulSoup(html or "", "html.parser")
  for tag in soup(["script", "style"]):
    tag.decompose()
  return " ".join(soup.get_text(" ", strip=True).split())


def entry_text(entry):
  parts = []
  for content in entry.get("content") or []:
    parts.append(html_to_text(content.get("value") or ""))
  parts.append(html_to_text(entry.get("summary") or entry.get("description") or ""))
  parts = [part for part in parts if part]
  return max(parts, key=len) if parts else ""


def usable_article_text(text):
  cleaned = " ".join((text or "").split())
  if len(cleaned) < 180:
    return False
  opening = cleaned[:500].lower()
  return not any(marker in opening for marker in BLOCKED_PAGE_MARKERS)


def text_from_html(url, html):
  article = Article(url)
  article.download(input_html=html, ignore_read_more=True)
  article.parse()
  text = (article.text or "").strip()
  if usable_article_text(text):
    return text
  return None


def needs_browser_client(url):
  return any(domain in url for domain in BROWSER_CLIENT_DOMAINS)


def download_with_browser(url):
  response = browser_requests.get(url, impersonate="chrome", timeout=20)
  if response.status_code != 200 or not response.text:
    return None
  return text_from_html(url, response.text)


def download_article_text(url):
  if needs_browser_client(url):
    return download_with_browser(url)

  article = Article(url, config=article_config())
  try:
    article.download()
    article.parse()
    text = (article.text or "").strip()
    if usable_article_text(text):
      return text
  except Exception as error:
    print(f"  -> Page download blocked, retrying in a browser client: {error}")

  return download_with_browser(url)


def fetch_feed(url):
  headers = dict(REQUEST_HEADERS)
  headers["Accept"] = "application/rss+xml, application/xml, text/xml, */*"
  response = requests.get(url, headers=headers, timeout=20)
  body = response.content or b""
  if response.status_code >= 400 or not body.lstrip().startswith(b"<"):
    print(f"  -> Feed blocked for the default client ({response.status_code}), retrying in a browser client...")
    response = browser_requests.get(url, impersonate="chrome", timeout=20)
    body = response.content or b""
  return feedparser.parse(body)


def fetch_and_store_rss():
  init_db()
  conn = sqlite3.connect(DB_NAME)
  cursor = conn.cursor()

  new_articles_count = 0

  for source_name, url, limit in RSS_FEEDS:
    print(f"Fetching feed: {source_name}...")
    feed = fetch_feed(url)
    if not feed.entries:
      print(f"  -> No articles in {source_name}")
      continue

    for entry in feed.entries[:limit or ARTICLES_PER_FEED]:
      title = entry.get("title", "No Title")
      link = entry.get("link", "")
      published = entry.get(
          "published", entry.get("updated", datetime.now().isoformat())
      )
      summary = html_to_text(entry.get("summary") or entry.get("description") or "")
      author = entry.get("author", "Unknown")
      feed_text = entry_text(entry)

      if not link:
        continue

      cursor.execute("SELECT id FROM articles WHERE link = ?", (link,))
      if cursor.fetchone():
        continue

      print(f"  -> Extracting full text for: {title[:50]}...")
      try:
        full_text = download_article_text(link)
      except Exception as error:
        print(f"  -> Error downloading full text from {link}: {error}")
        full_text = None

      if full_text:
        print(f"     page text, {len(full_text)} chars")
      else:
        full_text = feed_text or summary
        print(f"     page blocked, stored feed text ({len(full_text)} chars)")

      time.sleep(REQUEST_DELAY_SECONDS)

      try:
        cursor.execute(
            """
                    INSERT INTO articles (title, link, published, summary, full_text, source, author)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
            (
                title,
                link,
                published,
                summary,
                full_text,
                source_name,
                author,
            ),
        )
        new_articles_count += 1
        conn.commit()
      except Exception as error:
        print(f"Error saving to DB: {error}")

  conn.close()
  print(
      f"Sync complete! Processed and added {new_articles_count} new articles."
  )


if __name__ == "__main__":
  fetch_and_store_rss()
