# DoorDash Restaurant Picker 🍔

A desktop GUI application that helps you randomly pick DoorDash-affiliated restaurants near an address, with persistent preferences between sessions.

## Features

- **Address Management**: Save and manage multiple delivery addresses with geocoding
- **Radius-Based Search**: Find restaurants within a configurable radius (0.5 - 25 miles)
- **Random Picker**: Swipe-style interface to randomly discover restaurants
- **Persistent Preferences**: Yes/No lists persist between sessions per address+radius context
- **Multiple Data Sources**: Support for local JSON/CSV files or remote URLs (e.g., Google Sheets)
- **Keyboard Shortcuts**: Quick navigation with arrow keys

## Installation

### Prerequisites

- Python 3.11 or higher
- pip (Python package manager)

### Install Dependencies

```bash
cd Doordasher
pip install -r requirements.txt
```

Or install manually:

```bash
pip install customtkinter geopy
```

### Run the Application

```bash
python app.py
```

## Usage

### 1. Add Your Address

1. Enter your delivery address in the text box
2. Click "Save Address"
3. The app will geocode the address and save it

### 2. Set Search Radius

Use the slider to set how far you're willing to travel (0.5 - 25 miles).

### 3. Configure Data Source

**Local File (Default):**
- The app comes with sample data in `sample_data/restaurants.sample.json`
- You can create your own JSON or CSV file with restaurant data
- Click "Browse" to select your file

**Remote URL:**
- Switch to "Remote URL" mode
- Enter a URL to a JSON or CSV file
- Works great with Google Sheets (File → Share → Publish to web → CSV)
- Data is cached locally and refreshes daily

### 4. Start Picking!

1. Click "🎲 Start Picking!"
2. Use the picker window to browse restaurants:
   - **Yes (→)**: Add to your favorites list
   - **No (←)**: Blacklist (won't show again for this context)
   - **Skip (Space)**: See another without deciding
   - **View Yes List**: See all your favorites

### Keyboard Shortcuts

| Key | Action |
|-----|--------|
| → (Right Arrow) | Yes - add to favorites |
| ← (Left Arrow) | No - blacklist |
| Space | Skip |
| Enter | Yes |
| Escape | Close picker |

## Data Format

### JSON Format

```json
{
  "restaurants": [
    {
      "id": "unique-restaurant-id",
      "name": "Restaurant Name",
      "address": "123 Main St, City, State 12345",
      "latitude": 37.7749,
      "longitude": -122.4194,
      "platform_tags": ["doordash", "ubereats"],
      "url": "https://www.doordash.com/store/restaurant-123"
    }
  ]
}
```

### CSV Format

```csv
id,name,address,latitude,longitude,platform_tags,url
restaurant-1,Restaurant Name,123 Main St,37.7749,-122.4194,"doordash,ubereats",https://example.com
```

### Required Fields

| Field | Type | Description |
|-------|------|-------------|
| id | string | Unique identifier |
| name | string | Restaurant name |
| address | string | Full street address |
| latitude | float | Latitude coordinate |
| longitude | float | Longitude coordinate |
| platform_tags | array/string | Must include "doordash" to appear in results |
| url | string (optional) | Link to order page |

## Using Google Sheets as Data Source

1. Create a Google Sheet with columns: `id`, `name`, `address`, `latitude`, `longitude`, `platform_tags`, `url`
2. Go to **File → Share → Publish to web**
3. Select your sheet and choose **CSV** format
4. Copy the published URL
5. In the app, select "Remote URL" and paste the URL
6. Click "Save Data Settings"

The app will fetch and cache the data, refreshing automatically every 24 hours.

## Project Structure

```
Doordasher/
├── app.py                 # Main entry point
├── ui_main.py            # Main window UI
├── ui_picker.py          # Picker window UI
├── persistence.py        # SQLite database layer
├── geocode.py            # Geocoding with Nominatim
├── distance.py           # Haversine distance calculation
├── models.py             # Data models
├── providers/
│   ├── __init__.py
│   ├── base.py           # Provider interface
│   ├── local_file.py     # Local file provider
│   └── remote_url.py     # Remote URL provider
├── sample_data/
│   └── restaurants.sample.json
├── requirements.txt
└── README.md
```

## Adding an Official DoorDash API Provider

The application is designed with a provider abstraction that makes it easy to add new data sources. To integrate with an official DoorDash Partner API (when/if you have access):

1. Create a new file `providers/doordash_api.py`
2. Implement the `RestaurantDataProvider` interface:

```python
from providers.base import RestaurantDataProvider
from models import Restaurant

class DoorDashApiProvider(RestaurantDataProvider):
    def __init__(self, api_key: str, merchant_id: str):
        self.api_key = api_key
        self.merchant_id = merchant_id
        # Initialize API client
    
    def get_restaurants(self) -> List[Restaurant]:
        # Call DoorDash Marketplace API
        # Transform response to Restaurant objects
        pass
    
    def needs_refresh(self) -> bool:
        # Check if cache is stale
        pass
    
    def refresh(self) -> bool:
        # Fetch fresh data from API
        pass
```

3. Add UI controls for API credentials in `ui_main.py`
4. Update `_init_provider()` to handle the new provider type

**Note**: DoorDash Marketplace APIs are currently limited access and not generally available. Do not scrape or crawl DoorDash websites - this violates their terms of service.

## Data Compliance Notice

This application is designed to work with:
- ✅ User-provided data files (JSON/CSV)
- ✅ User-controlled remote URLs (Google Sheets, etc.)
- ✅ Official DoorDash Partner APIs (with proper authorization)

This application does **NOT**:
- ❌ Scrape DoorDash websites
- ❌ Crawl DoorDash consumer endpoints
- ❌ Reverse-engineer DoorDash APIs

Please ensure you have the right to use any restaurant data you load into this application.

## License

MIT License - See LICENSE file for details.

## Troubleshooting

### "Could not geocode this address"
- Ensure the address is complete and valid
- Check your internet connection
- Nominatim has rate limits - wait a moment and try again

### "No restaurants found in the data source"
- Verify your data file path is correct
- Ensure restaurants have `"doordash"` in their `platform_tags`
- Check the JSON/CSV format matches the expected schema

### "No DoorDash restaurants found within X miles"
- Try increasing the search radius
- Verify the addresses in your data have correct coordinates
- Ensure your delivery address is geocoded correctly
