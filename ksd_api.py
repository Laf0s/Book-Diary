import requests
import logging
import json

from bs4 import BeautifulSoup

from models.models import Book
from api_base import BaseBookService
from concurrent.futures import ThreadPoolExecutor


logger = logging.getLogger(__name__)


class KsdPageParser:
    @staticmethod
    def parse_product_json(soup: BeautifulSoup) -> dict:
        script = soup.find("script", type="application/ld+json")
        if not script: return {}
        try:
            data = json.loads(script.text)
            return data if data.get("@type") == "Product" else {}
        except json.JSONDecodeError:
            return {}

    @staticmethod
    def find_value_by_label(container, label_text: str) -> str:
        if not container:
            return ""
        label_node = container.find(string=lambda t: t and label_text.lower() in t.lower())
        if label_node:
            value_node = label_node.find_next(["div", "p", "a"])
            if value_node:
                return value_node.text.strip()
        return ""

    @classmethod
    def extract_book_details(cls, book_soup: BeautifulSoup, base_url: str) -> dict:
        data = cls.parse_product_json(book_soup)

        title = data.get("name")
        if not title:
            h1_el = book_soup.find("h1") if book_soup else None
            title = h1_el.text.strip() if h1_el else "Без назви"

        cover_path = data.get("image", "")
        cover_url = cover_path if cover_path.startswith("http") else (base_url + cover_path if cover_path else "")

        spec_div = book_soup.select_one("div[class*='full-specifications']")
        spec_container = spec_div if spec_div is not None else book_soup

        author_el = book_soup.select_one("div[class*='MuiStack-root'] a[href*='/authors/']")
        if author_el:
            author = str(author_el.get("aria-label") or author_el.text.strip())
        else:
            author = cls.find_value_by_label(spec_container, "автор") or "Невідомий автор"

        publisher = data.get("brand", {}).get("name", "КСД")

        pages_txt = cls.find_value_by_label(spec_container, "сторінок")
        year_txt = cls.find_value_by_label(spec_container, "рік видання")

        desc_el = book_soup.select_one("[class*='description-block'] [class*='wysiwyg']")
        description = desc_el.text.strip() if desc_el else cls.find_value_by_label(book_soup, "опис")


        author_box = book_soup.select_one("[class*='author'] [class*='wysiwyg']")
        author_info = author_box.text.strip() if author_box else cls.find_value_by_label(book_soup, "про автора")

        genre_els = book_soup.select(".swiper-slide a[href*='/books/']")
        if genre_els:
            raw_genres = [str(el.get("aria-label") or el.text).strip() for el in genre_els]
            genres = ", ".join(dict.fromkeys(g for g in raw_genres if g))
        else:
            genres = cls.find_value_by_label(spec_container, "розділ")

        return {
            "title": title,
            "author": author,
            "page_count": int(pages_txt) if pages_txt.isdigit() else 0,
            "published_year": year_txt[:4] if year_txt else "",
            "isbn": str(data.get("isbn") or cls.find_value_by_label(spec_container, "isbn")),
            "google_id": str(data.get("sku", "")),
            "language": "uk" if "укр" in cls.find_value_by_label(spec_container, "мова").lower() else "en",
            "cover_url": cover_url,
            "description": description or "Опис відсутній.",
            "series": cls.find_value_by_label(spec_container, "серія"),
            "genres": genres,
            "publisher": publisher,
            "author_info": author_info,
            "translators": cls.find_value_by_label(spec_container, "перекладачі"),
        }


class KsdBooksService(BaseBookService):
    def __init__(self):
        self.base_url = "https://ksd.ua"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36..."
        }

    def _get_soup(self, url: str) -> BeautifulSoup | None:
        try:
            response = requests.get(url, headers=self.headers, timeout=5)
            response.raise_for_status()
            return BeautifulSoup(response.text, 'html.parser')
        except requests.RequestException as e:
            logger.error(f"Помилка мережі для {url}: {e}")
            return None

    def search_book(self, query: str, max_results: int = 5) -> list[Book]:
        search_url = f"{self.base_url}/search/text={query}"
        soup = self._get_soup(search_url)
        if not soup: return []

        cards = soup.select("a[href*='/product/']")[:max_results]
        links = []
        for card in cards:
            href = str(card.get("href", ""))
            if href:
                links.append(self.base_url + href)

        books = []

        with ThreadPoolExecutor(max_workers=max_results) as executor:
            soups = executor.map(self._get_soup, links)

            for link, book_soup in zip(links, soups):
                if not book_soup:
                    continue
                try:
                    details = KsdPageParser.extract_book_details(book_soup, self.base_url)

                    books.append(Book(
                        title=details["title"],
                        authors=details["author"],
                        page_count=details["page_count"],
                        description=details["description"],
                        publisher=details["publisher"],
                        isbn=details["isbn"],
                        published_year=details["published_year"],
                        genres=details["genres"],
                        cover_url=details["cover_url"],
                        google_id=details["google_id"],
                        language=details["language"],
                        info_link=link,
                        series=details["series"],
                        translators=details["translators"],
                        author_info=details["author_info"]

                    ))
                except Exception as e:
                    logger.error(f"Помилка обробки книги: {e}", exc_info=True)

        return books