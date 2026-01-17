"""
Restaurant data providers package.
"""
from providers.base import RestaurantDataProvider
from providers.local_file import LocalFileProvider
from providers.remote_url import RemoteUrlProvider

__all__ = ['RestaurantDataProvider', 'LocalFileProvider', 'RemoteUrlProvider']
