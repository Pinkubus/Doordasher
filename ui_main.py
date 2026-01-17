"""
Main UI window for the DoorDash Restaurant Picker app.
Handles address input, radius selection, and data source settings.
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import customtkinter as ctk
from typing import Optional, Callable, List, Tuple

from models import Restaurant, ContextKey, DatasetSettings
from persistence import PersistenceManager
from geocode import Geocoder
from distance import filter_by_radius
from providers import LocalFileProvider, RemoteUrlProvider


class MainWindow(ctk.CTk):
    """Main application window."""
    
    def __init__(self, persistence: PersistenceManager):
        super().__init__()
        
        self.persistence = persistence
        self.geocoder = Geocoder(persistence)
        self.provider = None
        self._picker_window = None
        
        # Window setup
        self.title("🍔 DoorDash Restaurant Picker")
        self.geometry("600x550")
        self.minsize(500, 450)
        
        # Set appearance
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        # Initialize data provider
        self._init_provider()
        
        # Build UI
        self._create_widgets()
        
        # Load saved values
        self._load_saved_state()
        
        # Bind close event
        self.protocol("WM_DELETE_WINDOW", self._on_close)
    
    def _init_provider(self):
        """Initialize the appropriate data provider based on settings."""
        settings = self.persistence.get_dataset_settings()
        
        if settings.provider_type == "remote" and settings.remote_url:
            self.provider = RemoteUrlProvider(self.persistence)
        else:
            self.provider = LocalFileProvider(settings.local_file_path)
    
    def _create_widgets(self):
        """Create all UI widgets."""
        # Main container with padding
        main_frame = ctk.CTkFrame(self)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Title
        title_label = ctk.CTkLabel(
            main_frame, 
            text="🍔 DoorDash Restaurant Picker",
            font=ctk.CTkFont(size=24, weight="bold")
        )
        title_label.pack(pady=(0, 20))
        
        # === Address Section ===
        address_frame = ctk.CTkFrame(main_frame)
        address_frame.pack(fill="x", pady=(0, 15))
        
        address_label = ctk.CTkLabel(
            address_frame,
            text="📍 Delivery Address",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        address_label.pack(anchor="w", padx=10, pady=(10, 5))
        
        # Address dropdown
        self.address_var = ctk.StringVar()
        self.address_dropdown = ctk.CTkComboBox(
            address_frame,
            variable=self.address_var,
            values=[],
            width=400,
            font=ctk.CTkFont(size=14),
            state="readonly"
        )
        self.address_dropdown.pack(padx=10, pady=5, fill="x")
        
        # New address entry
        new_addr_frame = ctk.CTkFrame(address_frame, fg_color="transparent")
        new_addr_frame.pack(fill="x", padx=10, pady=5)
        
        self.new_address_entry = ctk.CTkEntry(
            new_addr_frame,
            placeholder_text="Enter new address...",
            font=ctk.CTkFont(size=14),
            width=300
        )
        self.new_address_entry.pack(side="left", expand=True, fill="x", padx=(0, 10))
        
        self.save_address_btn = ctk.CTkButton(
            new_addr_frame,
            text="Save Address",
            command=self._save_address,
            width=120
        )
        self.save_address_btn.pack(side="right")
        
        # Delete address button
        self.delete_address_btn = ctk.CTkButton(
            address_frame,
            text="🗑️ Delete Selected Address",
            command=self._delete_address,
            width=200,
            fg_color="darkred",
            hover_color="red"
        )
        self.delete_address_btn.pack(pady=(5, 10))
        
        # === Radius Section ===
        radius_frame = ctk.CTkFrame(main_frame)
        radius_frame.pack(fill="x", pady=(0, 15))
        
        radius_label = ctk.CTkLabel(
            radius_frame,
            text="📏 Search Radius (miles)",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        radius_label.pack(anchor="w", padx=10, pady=(10, 5))
        
        radius_input_frame = ctk.CTkFrame(radius_frame, fg_color="transparent")
        radius_input_frame.pack(fill="x", padx=10, pady=(0, 10))
        
        self.radius_var = ctk.DoubleVar(value=5.0)
        self.radius_slider = ctk.CTkSlider(
            radius_input_frame,
            from_=0.5,
            to=25,
            number_of_steps=49,
            variable=self.radius_var,
            command=self._on_radius_change,
            width=300
        )
        self.radius_slider.pack(side="left", padx=(0, 15))
        
        self.radius_display = ctk.CTkLabel(
            radius_input_frame,
            text="5.0 mi",
            font=ctk.CTkFont(size=16, weight="bold"),
            width=80
        )
        self.radius_display.pack(side="left")
        
        # === Data Source Section ===
        data_frame = ctk.CTkFrame(main_frame)
        data_frame.pack(fill="x", pady=(0, 15))
        
        data_label = ctk.CTkLabel(
            data_frame,
            text="📂 Data Source",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        data_label.pack(anchor="w", padx=10, pady=(10, 5))
        
        # Provider type selection
        provider_frame = ctk.CTkFrame(data_frame, fg_color="transparent")
        provider_frame.pack(fill="x", padx=10, pady=5)
        
        self.provider_var = ctk.StringVar(value="local")
        
        self.local_radio = ctk.CTkRadioButton(
            provider_frame,
            text="Local File",
            variable=self.provider_var,
            value="local",
            command=self._on_provider_change
        )
        self.local_radio.pack(side="left", padx=(0, 20))
        
        self.remote_radio = ctk.CTkRadioButton(
            provider_frame,
            text="Remote URL",
            variable=self.provider_var,
            value="remote",
            command=self._on_provider_change
        )
        self.remote_radio.pack(side="left")
        
        # Local file path
        self.local_frame = ctk.CTkFrame(data_frame, fg_color="transparent")
        self.local_frame.pack(fill="x", padx=10, pady=5)
        
        self.local_path_entry = ctk.CTkEntry(
            self.local_frame,
            placeholder_text="Path to restaurants.json or .csv",
            font=ctk.CTkFont(size=12),
            width=350
        )
        self.local_path_entry.pack(side="left", expand=True, fill="x", padx=(0, 10))
        
        self.browse_btn = ctk.CTkButton(
            self.local_frame,
            text="Browse",
            command=self._browse_file,
            width=80
        )
        self.browse_btn.pack(side="right")
        
        # Remote URL input
        self.remote_frame = ctk.CTkFrame(data_frame, fg_color="transparent")
        self.remote_frame.pack(fill="x", padx=10, pady=5)
        
        self.remote_url_entry = ctk.CTkEntry(
            self.remote_frame,
            placeholder_text="https://example.com/restaurants.json or Google Sheets CSV URL",
            font=ctk.CTkFont(size=12)
        )
        self.remote_url_entry.pack(fill="x")
        
        # Save data settings button
        self.save_data_btn = ctk.CTkButton(
            data_frame,
            text="💾 Save Data Settings",
            command=self._save_data_settings,
            width=180
        )
        self.save_data_btn.pack(pady=(5, 10))
        
        # === Action Buttons ===
        action_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        action_frame.pack(fill="x", pady=(10, 0))
        
        self.start_btn = ctk.CTkButton(
            action_frame,
            text="🎲 Start Picking!",
            command=self._start_picking,
            font=ctk.CTkFont(size=18, weight="bold"),
            height=50,
            fg_color="green",
            hover_color="darkgreen"
        )
        self.start_btn.pack(fill="x", pady=(0, 10))
        
        # Reset buttons frame
        reset_frame = ctk.CTkFrame(action_frame, fg_color="transparent")
        reset_frame.pack(fill="x")
        
        self.reset_no_btn = ctk.CTkButton(
            reset_frame,
            text="🔄 Reset No List",
            command=self._reset_no_list,
            width=150,
            fg_color="orange",
            hover_color="darkorange"
        )
        self.reset_no_btn.pack(side="left", padx=(0, 10))
        
        self.clear_yes_btn = ctk.CTkButton(
            reset_frame,
            text="🗑️ Clear Yes List",
            command=self._clear_yes_list,
            width=150,
            fg_color="gray",
            hover_color="darkgray"
        )
        self.clear_yes_btn.pack(side="left")
        
        # Status bar
        self.status_label = ctk.CTkLabel(
            main_frame,
            text="Ready",
            font=ctk.CTkFont(size=12),
            text_color="gray"
        )
        self.status_label.pack(pady=(15, 0))
    
    def _load_saved_state(self):
        """Load saved addresses, radius, and settings."""
        # Load addresses
        addresses = self.persistence.get_addresses()
        self.address_dropdown.configure(values=addresses)
        
        # Load last selected address
        last_address = self.persistence.get_last_selected_address()
        if last_address and last_address in addresses:
            self.address_var.set(last_address)
        elif addresses:
            self.address_var.set(addresses[0])
        
        # Load radius
        radius = self.persistence.get_radius_miles()
        self.radius_var.set(radius)
        self._update_radius_display(radius)
        
        # Load data settings
        settings = self.persistence.get_dataset_settings()
        self.provider_var.set(settings.provider_type)
        self.local_path_entry.delete(0, tk.END)
        self.local_path_entry.insert(0, settings.local_file_path)
        self.remote_url_entry.delete(0, tk.END)
        self.remote_url_entry.insert(0, settings.remote_url)
        
        self._on_provider_change()
    
    def _on_radius_change(self, value):
        """Handle radius slider change."""
        self._update_radius_display(value)
        self.persistence.set_radius_miles(value)
    
    def _update_radius_display(self, value):
        """Update the radius display label."""
        self.radius_display.configure(text=f"{value:.1f} mi")
    
    def _on_provider_change(self):
        """Handle provider type change."""
        if self.provider_var.get() == "local":
            self.local_frame.pack(fill="x", padx=10, pady=5)
            self.remote_frame.pack_forget()
        else:
            self.local_frame.pack_forget()
            self.remote_frame.pack(fill="x", padx=10, pady=5)
    
    def _browse_file(self):
        """Open file browser for local data file."""
        filepath = filedialog.askopenfilename(
            title="Select Restaurant Data File",
            filetypes=[
                ("JSON files", "*.json"),
                ("CSV files", "*.csv"),
                ("All files", "*.*")
            ]
        )
        if filepath:
            self.local_path_entry.delete(0, tk.END)
            self.local_path_entry.insert(0, filepath)
    
    def _save_address(self):
        """Save a new address."""
        address = self.new_address_entry.get().strip()
        if not address:
            messagebox.showwarning("Warning", "Please enter an address.")
            return
        
        # Test geocoding
        self.status_label.configure(text="Geocoding address...")
        self.update()
        
        coords = self.geocoder.geocode(address)
        if not coords:
            messagebox.showerror("Error", "Could not geocode this address. Please check and try again.")
            self.status_label.configure(text="Geocoding failed")
            return
        
        # Save address
        if self.persistence.add_address(address):
            addresses = self.persistence.get_addresses()
            self.address_dropdown.configure(values=addresses)
            self.address_var.set(address)
            self.new_address_entry.delete(0, tk.END)
            self.persistence.set_last_selected_address(address)
            self.status_label.configure(text=f"Address saved: {coords[0]:.4f}, {coords[1]:.4f}")
        else:
            messagebox.showinfo("Info", "This address is already saved.")
            self.address_var.set(address)
            self.status_label.configure(text="Ready")
    
    def _delete_address(self):
        """Delete the selected address."""
        address = self.address_var.get()
        if not address:
            messagebox.showwarning("Warning", "No address selected.")
            return
        
        if messagebox.askyesno("Confirm", f"Delete this address?\n{address}"):
            self.persistence.remove_address(address)
            addresses = self.persistence.get_addresses()
            self.address_dropdown.configure(values=addresses)
            
            if addresses:
                self.address_var.set(addresses[0])
                self.persistence.set_last_selected_address(addresses[0])
            else:
                self.address_var.set("")
            
            self.status_label.configure(text="Address deleted")
    
    def _save_data_settings(self):
        """Save data source settings."""
        settings = DatasetSettings(
            provider_type=self.provider_var.get(),
            local_file_path=self.local_path_entry.get().strip(),
            remote_url=self.remote_url_entry.get().strip(),
            last_fetch_timestamp=self.persistence.get_dataset_settings().last_fetch_timestamp,
            refresh_interval_hours=24
        )
        
        self.persistence.set_dataset_settings(settings)
        self._init_provider()
        self.status_label.configure(text="Data settings saved")
        messagebox.showinfo("Success", "Data settings saved successfully!")
    
    def _get_context_key(self) -> Optional[ContextKey]:
        """Get the current context key from selected address and radius."""
        address = self.address_var.get()
        if not address:
            return None
        
        return ContextKey(
            address=address,
            radius_miles=self.radius_var.get()
        )
    
    def _reset_no_list(self):
        """Reset the no list for current context."""
        context = self._get_context_key()
        if not context:
            messagebox.showwarning("Warning", "Please select an address first.")
            return
        
        if messagebox.askyesno("Confirm", "Reset the 'No' list for this address/radius?\nAll blacklisted restaurants will appear again."):
            self.persistence.clear_no_list(context.to_hash())
            self.status_label.configure(text="No list cleared")
    
    def _clear_yes_list(self):
        """Clear the yes list for current context."""
        context = self._get_context_key()
        if not context:
            messagebox.showwarning("Warning", "Please select an address first.")
            return
        
        if messagebox.askyesno("Confirm", "Clear your 'Yes' list for this address/radius?"):
            self.persistence.clear_yes_list(context.to_hash())
            self.status_label.configure(text="Yes list cleared")
    
    def _start_picking(self):
        """Start the restaurant picking process."""
        # Validate address
        address = self.address_var.get()
        if not address:
            messagebox.showwarning("Warning", "Please select or add an address first.")
            return
        
        # Save last selected address
        self.persistence.set_last_selected_address(address)
        
        # Geocode address
        self.status_label.configure(text="Geocoding address...")
        self.update()
        
        coords = self.geocoder.geocode(address)
        if not coords:
            messagebox.showerror("Error", "Could not geocode the selected address.")
            self.status_label.configure(text="Geocoding failed")
            return
        
        # Load restaurants
        self.status_label.configure(text="Loading restaurants...")
        self.update()
        
        try:
            restaurants = self.provider.get_doordash_restaurants()
        except Exception as e:
            messagebox.showerror("Error", f"Could not load restaurant data:\n{e}")
            self.status_label.configure(text="Data load failed")
            return
        
        if not restaurants:
            messagebox.showwarning("Warning", "No restaurants found in the data source.\nPlease check your data settings.")
            self.status_label.configure(text="No restaurants in data source")
            return
        
        # Filter by radius
        radius = self.radius_var.get()
        filtered = filter_by_radius(coords, restaurants, radius)
        
        if not filtered:
            messagebox.showinfo(
                "No Results",
                f"No DoorDash restaurants found within {radius} miles of:\n{address}\n\nTry increasing the radius or adding more restaurants to your data source."
            )
            self.status_label.configure(text="No restaurants in range")
            return
        
        # Get context and filter out blacklisted
        context = self._get_context_key()
        context_hash = context.to_hash()
        no_list = self.persistence.get_no_list(context_hash)
        
        available = [(r, d) for r, d in filtered if r.id not in no_list]
        
        if not available:
            messagebox.showinfo(
                "All Filtered",
                f"You've said 'No' to all {len(filtered)} restaurants in range.\nClick 'Reset No List' to start fresh."
            )
            self.status_label.configure(text="All restaurants filtered out")
            return
        
        self.status_label.configure(text=f"Found {len(available)} restaurants")
        
        # Open picker window
        self._open_picker(available, context_hash)
    
    def _open_picker(self, restaurants: List[Tuple[Restaurant, float]], context_hash: str):
        """Open the picker window."""
        # Close existing picker if any
        if self._picker_window is not None:
            try:
                self._picker_window.destroy()
            except:
                pass
        
        # Import here to avoid circular import
        from ui_picker import PickerWindow
        
        self._picker_window = PickerWindow(
            self,
            restaurants,
            context_hash,
            self.persistence
        )
    
    def _on_close(self):
        """Handle window close."""
        # Save current state
        if self.address_var.get():
            self.persistence.set_last_selected_address(self.address_var.get())
        self.persistence.set_radius_miles(self.radius_var.get())
        
        self.destroy()
