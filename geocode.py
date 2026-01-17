"""
Geocoding module using Nominatim (OpenStreetMap) with caching.
Respects usage policies and caches results to avoid repeated calls.
"""
import time
from typing import Optional, Tuple
from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut, GeocoderServiceError

from models import GeocodedAddress
from persistence import PersistenceManager


class Geocoder:
    """
    Geocoder using Nominatim (OpenStreetMap) with local caching.
    Caches results in SQLite to avoid repeated API calls.
    """
    
    # Cache validity period (30 days in seconds)
    CACHE_TTL = 30 * 24 * 60 * 60
    
    def __init__(self, persistence: PersistenceManager):
        self.persistence = persistence
        self.geolocator = Nominatim(
            user_agent="doordasher_restaurant_picker/1.0",
            timeout=10
        )
        self._last_request_time = 0
        # Nominatim requires max 1 request per second
        self._min_request_interval = 1.1
    
    def _rate_limit(self):
        """Ensure we respect Nominatim's rate limit (1 req/sec)."""
        elapsed = time.time() - self._last_request_time
        if elapsed < self._min_request_interval:
            time.sleep(self._min_request_interval - elapsed)
        self._last_request_time = time.time()
    
    def geocode(self, address: str) -> Optional[Tuple[float, float]]:
        """
        Geocode an address to (latitude, longitude).
        Uses cache if available and not expired.
        
        Args:
            address: The address string to geocode
            
        Returns:
            Tuple of (latitude, longitude) or None if geocoding fails
        """
        # Check cache first
        cached = self.persistence.get_geocode(address)
        if cached:
            # Check if cache is still valid
            age = time.time() - cached.timestamp
            if age < self.CACHE_TTL:
                return (cached.latitude, cached.longitude)
        
        # Not in cache or expired, fetch from API
        try:
            self._rate_limit()
            location = self.geolocator.geocode(address)
            
            if location:
                # Cache the result
                geocoded = GeocodedAddress(
                    address=address,
                    latitude=location.latitude,
                    longitude=location.longitude,
                    timestamp=time.time()
                )
                self.persistence.set_geocode(geocoded)
                return (location.latitude, location.longitude)
            
            return None
            
        except GeocoderTimedOut:
            print(f"Geocoding timed out for address: {address}")
            # Try to return stale cache if available
            if cached:
                return (cached.latitude, cached.longitude)
            return None
            
        except GeocoderServiceError as e:
            print(f"Geocoding service error: {e}")
            if cached:
                return (cached.latitude, cached.longitude)
            return None
            
        except Exception as e:
            print(f"Unexpected geocoding error: {e}")
            if cached:
                return (cached.latitude, cached.longitude)
            return None
    
    def geocode_async(self, address: str, callback):
        """
        Geocode an address asynchronously.
        Calls callback(lat, lng) on success, callback(None, None) on failure.
        
        Note: This is a simple implementation. For true async, 
        consider using threading or asyncio.
        """
        import threading
        
        def _do_geocode():
            result = self.geocode(address)
            if result:
                callback(result[0], result[1])
            else:
                callback(None, None)
        
        thread = threading.Thread(target=_do_geocode, daemon=True)
        thread.start()
        return thread
