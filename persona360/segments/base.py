"""Abstract base class for all Persona360 segments."""

import os
import time
from abc import ABC, abstractmethod

import pandas as pd

from config import CACHE_DIR


class BaseSegment(ABC):
    number: int = 0
    name: str = ""
    slug: str = ""
    description: str = ""
    chart_type: str = "bar"
    cache_ttl: int = 86400

    @abstractmethod
    def get_data(self) -> pd.DataFrame:
        """Return a DataFrame from SQLite demo data."""

    @abstractmethod
    def classify(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add a 'segment_label' column to the DataFrame."""

    @property
    @abstractmethod
    def documentation(self) -> dict:
        """Return segment documentation as dict with keys: title, description, methodology, labels."""

    @property
    def scatter_axes(self) -> dict:
        """Return dict with x, y, color keys for scatter plots. Override in subclasses."""
        return {}

    def get_options(self) -> list:
        """Return configurable options for this segment. Override in subclasses."""
        return []

    def set_options(self, options: dict):
        """Apply options. Override in subclasses."""
        pass

    def _cache_path(self) -> str:
        return os.path.join(CACHE_DIR, f"{self.slug}.parquet")

    def _cache_valid(self) -> bool:
        path = self._cache_path()
        if not os.path.exists(path):
            return False
        age = time.time() - os.path.getmtime(path)
        return age < self.cache_ttl

    def run(self, force_refresh: bool = False) -> pd.DataFrame:
        """Execute segment: load data, classify, cache result."""
        cache = self._cache_path()

        if not force_refresh and self._cache_valid():
            try:
                return pd.read_parquet(cache)
            except Exception:
                pass

        df = self.get_data()
        df = self.classify(df)

        try:
            os.makedirs(CACHE_DIR, exist_ok=True)
            df.to_parquet(cache, index=False)
        except Exception:
            pass

        return df
