from abc import ABC, abstractmethod

class BaseBookService(ABC):
    @abstractmethod
    def search_book(self, query: str, max_results: int = 3) -> list:

        pass