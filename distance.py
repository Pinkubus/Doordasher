"""
Distance calculation module using Haversine formula.
"""
import math
from typing import Tuple

# Earth's radius in miles
EARTH_RADIUS_MILES = 3958.8


def haversine_distance(
    point1: Tuple[float, float], 
    point2: Tuple[float, float]
) -> float:
    """
    Calculate the great-circle distance between two points on Earth
    using the Haversine formula.
    
    Args:
        point1: Tuple of (latitude, longitude) in degrees
        point2: Tuple of (latitude, longitude) in degrees
        
    Returns:
        Distance in miles
    """
    lat1, lon1 = point1
    lat2, lon2 = point2
    
    # Convert to radians
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)
    
    # Haversine formula
    a = (math.sin(delta_lat / 2) ** 2 + 
         math.cos(lat1_rad) * math.cos(lat2_rad) * 
         math.sin(delta_lon / 2) ** 2)
    
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    
    distance = EARTH_RADIUS_MILES * c
    
    return distance


def filter_by_radius(
    center: Tuple[float, float],
    restaurants: list,
    radius_miles: float
) -> list:
    """
    Filter restaurants within a given radius from the center point.
    
    Args:
        center: Tuple of (latitude, longitude) for the center point
        restaurants: List of Restaurant objects
        radius_miles: Maximum distance in miles
        
    Returns:
        List of tuples: (restaurant, distance_miles)
    """
    results = []
    
    for restaurant in restaurants:
        restaurant_point = (restaurant.latitude, restaurant.longitude)
        distance = haversine_distance(center, restaurant_point)
        
        if distance <= radius_miles:
            results.append((restaurant, round(distance, 2)))
    
    # Sort by distance
    results.sort(key=lambda x: x[1])
    
    return results
