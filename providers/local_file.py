"""
Local file data provider for restaurant data.
Supports JSON and CSV formats.
"""
import json
import csv
import os
from typing import List

from models import Restaurant
from providers.base import RestaurantDataProvider


class LocalFileProvider(RestaurantDataProvider):
    """
    Restaurant data provider that reads from a local JSON or CSV file.
    """
    
    def __init__(self, file_path: str):
        """
        Initialize the local file provider.
        
        Args:
            file_path: Path to the JSON or CSV file containing restaurant data
        """
        self.file_path = file_path
        self._restaurants: List[Restaurant] = []
        self._loaded = False
    
    def _load_json(self) -> List[Restaurant]:
        """Load restaurants from a JSON file."""
        with open(self.file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Handle both array format and object with 'restaurants' key
        if isinstance(data, list):
            restaurants_data = data
        elif isinstance(data, dict) and 'restaurants' in data:
            restaurants_data = data['restaurants']
        else:
            raise ValueError("Invalid JSON format. Expected array or object with 'restaurants' key.")
        
        return [Restaurant.from_dict(r) for r in restaurants_data]
    
    def _load_csv(self) -> List[Restaurant]:
        """Load restaurants from a CSV file."""
        restaurants = []
        
        with open(self.file_path, 'r', encoding='utf-8', newline='') as f:
            reader = csv.DictReader(f)
            
            for row in reader:
                # Parse platform_tags from comma-separated string or JSON array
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
    
    def get_restaurants(self) -> List[Restaurant]:
        """
        Get all restaurants from the local file.
        Caches the result after first load.
        """
        if not self._loaded:
            self.refresh()
        return self._restaurants
    
    def needs_refresh(self) -> bool:
        """
        Local files don't need automatic refresh.
        Returns True only if not yet loaded.
        """
        return not self._loaded
    
    def refresh(self) -> bool:
        """
        Reload the data from the file.
        """
        if not os.path.exists(self.file_path):
            print(f"File not found: {self.file_path}")
            self._restaurants = []
            self._loaded = True
            return False
        
        try:
            ext = os.path.splitext(self.file_path)[1].lower()
            
            if ext == '.json':
                self._restaurants = self._load_json()
            elif ext == '.csv':
                self._restaurants = self._load_csv()
            else:
                print(f"Unsupported file format: {ext}")
                self._restaurants = []
                self._loaded = True
                return False
            
            self._loaded = True
            return True
            
        except Exception as e:
            print(f"Error loading restaurant data: {e}")
            self._restaurants = []
            self._loaded = True
            return False
