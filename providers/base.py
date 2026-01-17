"""
Base interface for restaurant data providers.
"""
from abc import ABC, abstractmethod
from typing import List

from models import Restaurant


class RestaurantDataProvider(ABC):
    """
    Abstract base class for restaurant data providers.
    
    Implementations can fetch restaurant data from various sources:
    - Local JSON/CSV files
    - Remote URLs (Google Sheets CSV, hosted JSON, etc.)
    - Official APIs (DoorDash Partner API when/if available)
    """
    
    @abstractmethod
    def get_restaurants(self) -> List[Restaurant]:
        """
        Fetch and return all restaurants from the data source.
        
        Returns:
            List of Restaurant objects
        """
        pass
    
    @abstractmethod
    def needs_refresh(self) -> bool:
        """
        Check if the data needs to be refreshed.
        
        Returns:
            True if data should be refreshed, False otherwise
        """
        pass
    
    @abstractmethod
    def refresh(self) -> bool:
        """
        Refresh the data from the source.
        
        Returns:
            True if refresh was successful, False otherwise
        """
        pass
    
    def get_doordash_restaurants(self) -> List[Restaurant]:
        """
        Get only restaurants that are tagged for DoorDash.
        
        Returns:
            List of Restaurant objects with 'doordash' in platform_tags
        """
        return [r for r in self.get_restaurants() if r.is_doordash()]
