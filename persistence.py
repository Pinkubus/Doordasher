"""
Persistence layer using SQLite for the DoorDash Restaurant Picker app.
Handles all data storage including addresses, preferences, geocode cache, and context decisions.
"""
import sqlite3
import json
import os
import time
from typing import List, Optional, Set, Tuple
from contextlib import contextmanager

from models import GeocodedAddress, DatasetSettings


class PersistenceManager:
    """Manages all persistent data storage using SQLite."""
    
    def __init__(self, db_path: str = "doordasher.db"):
        self.db_path = db_path
        self._init_database()
    
    @contextmanager
    def _get_connection(self):
        """Context manager for database connections."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
    
    def _init_database(self):
        """Initialize database schema."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Addresses table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS addresses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    address TEXT UNIQUE NOT NULL,
                    created_at REAL DEFAULT (strftime('%s', 'now'))
                )
            ''')
            
            # Settings table (key-value store)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
            ''')
            
            # Geocode cache table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS geocode_cache (
                    address TEXT PRIMARY KEY,
                    latitude REAL NOT NULL,
                    longitude REAL NOT NULL,
                    timestamp REAL NOT NULL
                )
            ''')
            
            # Context decisions (yes/no lists per address+radius context)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS context_decisions (
                    context_hash TEXT NOT NULL,
                    restaurant_id TEXT NOT NULL,
                    decision TEXT NOT NULL,
                    created_at REAL DEFAULT (strftime('%s', 'now')),
                    PRIMARY KEY (context_hash, restaurant_id)
                )
            ''')
            
            # Dataset settings table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS dataset_settings (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    provider_type TEXT DEFAULT 'local',
                    local_file_path TEXT DEFAULT 'sample_data/restaurants.sample.json',
                    remote_url TEXT DEFAULT '',
                    last_fetch_timestamp REAL,
                    refresh_interval_hours INTEGER DEFAULT 24
                )
            ''')
            
            # Insert default dataset settings if not exists
            cursor.execute('''
                INSERT OR IGNORE INTO dataset_settings (id) VALUES (1)
            ''')
    
    # ==================== ADDRESS MANAGEMENT ====================
    
    def get_addresses(self) -> List[str]:
        """Get all saved addresses."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT address FROM addresses ORDER BY created_at DESC')
            return [row['address'] for row in cursor.fetchall()]
    
    def add_address(self, address: str) -> bool:
        """Add a new address. Returns True if added, False if already exists."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute('INSERT INTO addresses (address) VALUES (?)', (address,))
                return True
            except sqlite3.IntegrityError:
                return False
    
    def remove_address(self, address: str) -> bool:
        """Remove an address."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM addresses WHERE address = ?', (address,))
            return cursor.rowcount > 0
    
    # ==================== SETTINGS MANAGEMENT ====================
    
    def get_setting(self, key: str, default: str = "") -> str:
        """Get a setting value."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT value FROM settings WHERE key = ?', (key,))
            row = cursor.fetchone()
            return row['value'] if row else default
    
    def set_setting(self, key: str, value: str):
        """Set a setting value."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)
            ''', (key, value))
    
    def get_last_selected_address(self) -> Optional[str]:
        """Get the last selected address."""
        return self.get_setting('last_selected_address') or None
    
    def set_last_selected_address(self, address: str):
        """Set the last selected address."""
        self.set_setting('last_selected_address', address)
    
    def get_radius_miles(self) -> float:
        """Get the saved radius in miles."""
        value = self.get_setting('radius_miles', '5.0')
        try:
            return float(value)
        except ValueError:
            return 5.0
    
    def set_radius_miles(self, radius: float):
        """Set the radius in miles."""
        self.set_setting('radius_miles', str(radius))
    
    # ==================== GEOCODE CACHE ====================
    
    def get_geocode(self, address: str) -> Optional[GeocodedAddress]:
        """Get cached geocode for an address."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT address, latitude, longitude, timestamp 
                FROM geocode_cache WHERE address = ?
            ''', (address,))
            row = cursor.fetchone()
            if row:
                return GeocodedAddress(
                    address=row['address'],
                    latitude=row['latitude'],
                    longitude=row['longitude'],
                    timestamp=row['timestamp']
                )
            return None
    
    def set_geocode(self, geocoded: GeocodedAddress):
        """Cache a geocoded address."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO geocode_cache 
                (address, latitude, longitude, timestamp) VALUES (?, ?, ?, ?)
            ''', (geocoded.address, geocoded.latitude, geocoded.longitude, geocoded.timestamp))
    
    # ==================== CONTEXT DECISIONS ====================
    
    def get_yes_list(self, context_hash: str) -> Set[str]:
        """Get all restaurant IDs marked 'yes' for a context."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT restaurant_id FROM context_decisions 
                WHERE context_hash = ? AND decision = 'yes'
            ''', (context_hash,))
            return {row['restaurant_id'] for row in cursor.fetchall()}
    
    def get_no_list(self, context_hash: str) -> Set[str]:
        """Get all restaurant IDs marked 'no' (blacklisted) for a context."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT restaurant_id FROM context_decisions 
                WHERE context_hash = ? AND decision = 'no'
            ''', (context_hash,))
            return {row['restaurant_id'] for row in cursor.fetchall()}
    
    def add_yes(self, context_hash: str, restaurant_id: str):
        """Mark a restaurant as 'yes' for a context."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO context_decisions 
                (context_hash, restaurant_id, decision) VALUES (?, ?, 'yes')
            ''', (context_hash, restaurant_id))
    
    def add_no(self, context_hash: str, restaurant_id: str):
        """Mark a restaurant as 'no' (blacklist) for a context."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO context_decisions 
                (context_hash, restaurant_id, decision) VALUES (?, ?, 'no')
            ''', (context_hash, restaurant_id))
    
    def clear_yes_list(self, context_hash: str):
        """Clear all 'yes' decisions for a context."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                DELETE FROM context_decisions 
                WHERE context_hash = ? AND decision = 'yes'
            ''', (context_hash,))
    
    def clear_no_list(self, context_hash: str):
        """Clear all 'no' decisions (blacklist) for a context."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                DELETE FROM context_decisions 
                WHERE context_hash = ? AND decision = 'no'
            ''', (context_hash,))
    
    # ==================== DATASET SETTINGS ====================
    
    def get_dataset_settings(self) -> DatasetSettings:
        """Get dataset provider settings."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM dataset_settings WHERE id = 1')
            row = cursor.fetchone()
            if row:
                return DatasetSettings(
                    provider_type=row['provider_type'],
                    local_file_path=row['local_file_path'],
                    remote_url=row['remote_url'] or '',
                    last_fetch_timestamp=row['last_fetch_timestamp'],
                    refresh_interval_hours=row['refresh_interval_hours']
                )
            return DatasetSettings()
    
    def set_dataset_settings(self, settings: DatasetSettings):
        """Save dataset provider settings."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE dataset_settings SET
                    provider_type = ?,
                    local_file_path = ?,
                    remote_url = ?,
                    last_fetch_timestamp = ?,
                    refresh_interval_hours = ?
                WHERE id = 1
            ''', (
                settings.provider_type,
                settings.local_file_path,
                settings.remote_url,
                settings.last_fetch_timestamp,
                settings.refresh_interval_hours
            ))
    
    def update_last_fetch_timestamp(self):
        """Update the last fetch timestamp to now."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE dataset_settings SET last_fetch_timestamp = ? WHERE id = 1
            ''', (time.time(),))
