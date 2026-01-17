"""
Data models for the DoorDash Restaurant Picker app.
"""
from dataclasses import dataclass, field
from typing import Optional, List


@dataclass
class Restaurant:
    """Represents a restaurant in the dataset."""
    id: str
    name: str
    address: str
    latitude: float
    longitude: float
    platform_tags: List[str] = field(default_factory=list)
    url: Optional[str] = None
    
    def is_doordash(self) -> bool:
        """Check if restaurant is available on DoorDash."""
        return "doordash" in [tag.lower() for tag in self.platform_tags]
    
    @classmethod
    def from_dict(cls, data: dict) -> 'Restaurant':
        """Create a Restaurant from a dictionary."""
        return cls(
            id=str(data.get('id', '')),
            name=data.get('name', ''),
            address=data.get('address', ''),
            latitude=float(data.get('latitude', 0)),
            longitude=float(data.get('longitude', 0)),
            platform_tags=data.get('platform_tags', []),
            url=data.get('url')
        )
    
    def to_dict(self) -> dict:
        """Convert Restaurant to a dictionary."""
        return {
            'id': self.id,
            'name': self.name,
            'address': self.address,
            'latitude': self.latitude,
            'longitude': self.longitude,
            'platform_tags': self.platform_tags,
            'url': self.url
        }


@dataclass
class GeocodedAddress:
    """Represents a geocoded address with coordinates."""
    address: str
    latitude: float
    longitude: float
    timestamp: float  # Unix timestamp when geocoded


@dataclass
class ContextKey:
    """Represents a unique context for address + radius combination."""
    address: str
    radius_miles: float
    
    def to_hash(self) -> str:
        """Generate a unique hash key for this context."""
        import hashlib
        content = f"{self.address.lower().strip()}|{self.radius_miles}"
        return hashlib.sha256(content.encode()).hexdigest()[:16]


@dataclass
class DatasetSettings:
    """Settings for the restaurant data provider."""
    provider_type: str = "local"  # "local" or "remote"
    local_file_path: str = "sample_data/restaurants.sample.json"
    remote_url: str = ""
    last_fetch_timestamp: Optional[float] = None
    refresh_interval_hours: int = 24
