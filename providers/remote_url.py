"""
Remote URL data provider for restaurant data.
Fetches data from a URL (e.g., Google Sheets CSV, hosted JSON) with caching and scheduled refresh.
"""
import json
import csv
import os
import time
import io
import threading
from typing import List, Optional, Callable
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError

from models import Restaurant, DatasetSettings
from providers.base import RestaurantDataProvider
from persistence import PersistenceManager


class RemoteUrlProvider(RestaurantDataProvider):
    """
    Restaurant data provider that fetches from a remote URL.
    Supports JSON and CSV formats.
    Caches data locally and refreshes on a configurable schedule.
    """
    
    CACHE_FILE = "cached_restaurants.json"
    
    def __init__(self, persistence: PersistenceManager, cache_dir: str = "."):
        """
        Initialize the remote URL provider.
        
        Args:
            persistence: PersistenceManager for accessing settings
            cache_dir: Directory to store cached data
        """
        self.persistence = persistence
        self.cache_dir = cache_dir
        self.cache_path = os.path.join(cache_dir, self.CACHE_FILE)
        self._restaurants: List[Restaurant] = []
        self._loaded = False
        self._refresh_lock = threading.Lock()
    
    def _get_settings(self) -> DatasetSettings:
        """Get current dataset settings."""
        return self.persistence.get_dataset_settings()
    
    def _fetch_from_url(self, url: str) -> Optional[str]:
        """
        Fetch data from URL.
        
        Args:
            url: URL to fetch data from
            
        Returns:
            Response content as string, or None on error
        """
        try:
            req = Request(url, headers={
                'User-Agent': 'DoorDasher Restaurant Picker/1.0'
            })
            with urlopen(req, timeout=30) as response:
                return response.read().decode('utf-8')
        except HTTPError as e:
            print(f"HTTP error fetching URL: {e.code} {e.reason}")
            return None
        except URLError as e:
            print(f"URL error fetching URL: {e.reason}")
            return None
        except Exception as e:
            print(f"Error fetching URL: {e}")
            return None
    
    def _parse_json(self, content: str) -> List[Restaurant]:
        """Parse JSON content into Restaurant objects."""
        data = json.loads(content)
        
        if isinstance(data, list):
            restaurants_data = data
        elif isinstance(data, dict) and 'restaurants' in data:
            restaurants_data = data['restaurants']
        else:
            raise ValueError("Invalid JSON format")
        
        return [Restaurant.from_dict(r) for r in restaurants_data]
    
    def _parse_csv(self, content: str) -> List[Restaurant]:
        """Parse CSV content into Restaurant objects."""
        restaurants = []
        reader = csv.DictReader(io.StringIO(content))
        
        for row in reader:
            tags_str = row.get('platform_tags', '')
            if tags_str.startswith('['):
                try:
                    platform_tags = json.loads(tags_str)
                except json.JSONDecodeError:
                    platform_tags = [t.strip() for t in tags_str.split(',')]
            else:
                platform_tags = [t.strip() for t in tags_str.split(',') if t.strip()]
            
            restaurant = Restaurant(
                id=row.get('id', ''),
                name=row.get('name', ''),
                address=row.get('address', ''),
                latitude=float(row.get('latitude', 0)),
                longitude=float(row.get('longitude', 0)),
                platform_tags=platform_tags,
                url=row.get('url') or None
            )
            restaurants.append(restaurant)
        
        return restaurants
    
    def _save_cache(self, restaurants: List[Restaurant]):
        """Save restaurants to local cache file."""
        data = [r.to_dict() for r in restaurants]
        with open(self.cache_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
    
    def _load_cache(self) -> Optional[List[Restaurant]]:
        """Load restaurants from local cache file."""
        if not os.path.exists(self.cache_path):
            return None
        
        try:
            with open(self.cache_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return [Restaurant.from_dict(r) for r in data]
        except Exception as e:
            print(f"Error loading cache: {e}")
            return None
    
    def get_restaurants(self) -> List[Restaurant]:
        """
        Get all restaurants, using cache if available.
        Triggers background refresh if needed.
        """
        if not self._loaded:
            # Try to load from cache first
            cached = self._load_cache()
            if cached:
                self._restaurants = cached
                self._loaded = True
            else:
                # No cache, must fetch
                self.refresh()
        
        # Check if we need a background refresh
        if self.needs_refresh():
            self.refresh_async()
        
        return self._restaurants
    
    def needs_refresh(self) -> bool:
        """
        Check if data needs to be refreshed based on the refresh interval.
        """
        settings = self._get_settings()
        
        if not settings.remote_url:
            return False
        
        if settings.last_fetch_timestamp is None:
            return True
        
        age_hours = (time.time() - settings.last_fetch_timestamp) / 3600
        return age_hours >= settings.refresh_interval_hours
    
    def refresh(self) -> bool:
        """
        Refresh data from the remote URL.
        Blocks until complete.
        """
        with self._refresh_lock:
            settings = self._get_settings()
            
            if not settings.remote_url:
                print("No remote URL configured")
                # Fall back to cache
                cached = self._load_cache()
                if cached:
                    self._restaurants = cached
                    self._loaded = True
                return False
            
            content = self._fetch_from_url(settings.remote_url)
            
            if content is None:
                # Fetch failed, try cache
                cached = self._load_cache()
                if cached:
                    self._restaurants = cached
                    self._loaded = True
                    print("Using cached data due to fetch failure")
                return False
            
            try:
                # Determine format from URL or content
                url_lower = settings.remote_url.lower()
                
                if url_lower.endswith('.csv') or 'format=csv' in url_lower or '/pub?' in url_lower:
                    restaurants = self._parse_csv(content)
                elif url_lower.endswith('.json'):
                    restaurants = self._parse_json(content)
                else:
                    # Try JSON first, then CSV
                    try:
                        restaurants = self._parse_json(content)
                    except (json.JSONDecodeError, ValueError):
                        restaurants = self._parse_csv(content)
                
                self._restaurants = restaurants
                self._loaded = True
                
                # Save to cache and update timestamp
                self._save_cache(restaurants)
                self.persistence.update_last_fetch_timestamp()
                
                print(f"Loaded {len(restaurants)} restaurants from remote URL")
                return True
                
            except Exception as e:
                print(f"Error parsing remote data: {e}")
                # Fall back to cache
                cached = self._load_cache()
                if cached:
                    self._restaurants = cached
                    self._loaded = True
                return False
    
    def refresh_async(self, callback: Optional[Callable[[bool], None]] = None):
        """
        Refresh data in the background without blocking.
        
        Args:
            callback: Optional callback function called with refresh success status
        """
        def _do_refresh():
            success = self.refresh()
            if callback:
                callback(success)
        
        thread = threading.Thread(target=_do_refresh, daemon=True)
        thread.start()
