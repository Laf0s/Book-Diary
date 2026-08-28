import requests
from typing import Optional, List, Dict, Any

class ApiClient:
    BASE_URL = "http://localhost:8000"

    @classmethod
    def _get_headers(cls, user_id: str) -> Dict[str, str]:
        return {"User-Id": user_id, "Content-Type": "application/json"}

    @classmethod
    def login(cls, username: str, password_hash: str) -> Optional[Dict[str, Any]]:
        try:
            res = requests.post(f"{cls.BASE_URL}/auth/login", json={"username": username, "password": password_hash})
            if res.status_code == 200:
                return res.json()
        except requests.RequestException:
            pass
        return None

    @classmethod
    def register(cls, username: str, password_hash: str) -> Optional[Dict[str, Any]]:
        try:
            res = requests.post(f"{cls.BASE_URL}/auth/register", json={"username": username, "password": password_hash})
            if res.status_code == 201:
                return res.json()
        except requests.RequestException:
            pass
        return None

    @classmethod
    def get_all_books(cls, user_id: str) -> List[Dict[str, Any]]:
        try:
            res = requests.get(f"{cls.BASE_URL}/books/", headers=cls._get_headers(user_id))
            return res.json() if res.status_code == 200 else []
        except requests.RequestException:
            return []

    @classmethod
    def add_book(cls, user_id: str, book_data: dict) -> Optional[Dict[str, Any]]:
        try:
            res = requests.post(f"{cls.BASE_URL}/books/", json=book_data, headers=cls._get_headers(user_id))
            return res.json() if res.status_code == 201 else None
        except requests.RequestException:
            return None

    @classmethod
    def update_book(cls, user_id: str, book_id: str, update_data: dict) -> bool:
        try:
            res = requests.patch(f"{cls.BASE_URL}/books/{book_id}", json=update_data, headers=cls._get_headers(user_id))
            return res.status_code == 200
        except requests.RequestException:
            return False

    @classmethod
    def update_position(cls, user_id: str, book_id: str, pos_data: dict) -> bool:
        try:
            res = requests.put(f"{cls.BASE_URL}/books/{book_id}/position", json=pos_data, headers=cls._get_headers(user_id))
            return res.status_code == 200
        except requests.RequestException:
            return False

    @classmethod
    def delete_book(cls, user_id: str, book_id: str) -> bool:
        try:
            res = requests.delete(f"{cls.BASE_URL}/books/{book_id}", headers=cls._get_headers(user_id))
            return res.status_code == 204
        except requests.RequestException:
            return False

    @classmethod
    def get_all_shelves(cls, user_id: str) -> List[Dict[str, Any]]:
        try:
            res = requests.get(f"{cls.BASE_URL}/shelves/", headers=cls._get_headers(user_id))
            return res.json() if res.status_code == 200 else []
        except requests.RequestException:
            return []

    @classmethod
    def create_shelf(cls, user_id: str, shelf_data: dict) -> Optional[Dict[str, Any]]:
        try:
            res = requests.post(f"{cls.BASE_URL}/shelves/", json=shelf_data, headers=cls._get_headers(user_id))
            return res.json() if res.status_code == 201 else None
        except requests.RequestException:
            return None

    @classmethod
    def delete_shelf(cls, user_id: str, shelf_id: str) -> bool:
        try:
            res = requests.delete(f"{cls.BASE_URL}/shelves/{shelf_id}", headers=cls._get_headers(user_id))
            return res.status_code == 204
        except requests.RequestException:
            return False

    @classmethod
    def get_book_notes(cls, user_id: str, book_id: str) -> List[Dict[str, Any]]:
        try:
            res = requests.get(f"{cls.BASE_URL}/progress/book/{book_id}", headers=cls._get_headers(user_id))
            return res.json() if res.status_code == 200 else []
        except requests.RequestException:
            return []

    @classmethod
    def add_progress(cls, user_id: str, progress_data: dict) -> bool:
        try:
            res = requests.post(f"{cls.BASE_URL}/progress/", json=progress_data, headers=cls._get_headers(user_id))
            return res.status_code == 201
        except requests.RequestException:
            return False

    @classmethod
    def search_global(cls, query: str, force_external: bool = False) -> List[Dict[str, Any]]:
        try:
            params = {"query": query, "force_external": str(force_external).lower()}
            res = requests.get(f"{cls.BASE_URL}/search/", params=params)
            if res.status_code == 200:
                return res.json()
            return []
        except requests.RequestException as e:
            print(f"API Search Error: {e}")
            return []