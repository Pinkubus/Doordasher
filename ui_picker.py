"""
Picker UI window for the DoorDash Restaurant Picker app.
Shows one restaurant at a time with Yes/No/Skip/List buttons.
"""
import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk
import webbrowser
import random
import csv
import io
from typing import List, Tuple, Optional

from models import Restaurant
from persistence import PersistenceManager


class PickerWindow(ctk.CTkToplevel):
    """Window for picking restaurants one at a time."""
    
    def __init__(
        self,
        parent,
        restaurants: List[Tuple[Restaurant, float]],
        context_hash: str,
        persistence: PersistenceManager
    ):
        super().__init__(parent)
        
        self.parent = parent
        self.persistence = persistence
        self.context_hash = context_hash
        
        # Restaurant pool (copy to avoid modifying original)
        self.restaurant_pool = list(restaurants)
        self.current_restaurant: Optional[Tuple[Restaurant, float]] = None
        
        # Build a map of restaurant ID -> Restaurant for the yes list modal
        self.restaurant_map = {r.id: r for r, _ in restaurants}
        
        # Window setup
        self.title("🎲 Restaurant Picker")
        self.geometry("500x450")
        self.minsize(450, 400)
        
        # Make window modal
        self.transient(parent)
        self.grab_set()
        
        # Build UI
        self._create_widgets()
        
        # Bind keyboard shortcuts
        self._bind_shortcuts()
        
        # Show first restaurant
        self._pick_next()
        
        # Focus window for keyboard shortcuts
        self.focus_force()
    
    def _create_widgets(self):
        """Create all UI widgets."""
        # Main container
        main_frame = ctk.CTkFrame(self)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Header with remaining count
        header_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        header_frame.pack(fill="x", pady=(0, 15))
        
        self.remaining_label = ctk.CTkLabel(
            header_frame,
            text="Remaining: 0",
            font=ctk.CTkFont(size=14)
        )
        self.remaining_label.pack(side="left")
        
        self.yes_count_label = ctk.CTkLabel(
            header_frame,
            text="✓ Yes: 0",
            font=ctk.CTkFont(size=14),
            text_color="green"
        )
        self.yes_count_label.pack(side="right")
        
        # Restaurant card
        self.card_frame = ctk.CTkFrame(main_frame)
        self.card_frame.pack(fill="both", expand=True, pady=(0, 15))
        
        # Restaurant name
        self.name_label = ctk.CTkLabel(
            self.card_frame,
            text="Restaurant Name",
            font=ctk.CTkFont(size=22, weight="bold"),
            wraplength=400
        )
        self.name_label.pack(pady=(20, 10))
        
        # Distance
        self.distance_label = ctk.CTkLabel(
            self.card_frame,
            text="📍 0.0 miles away",
            font=ctk.CTkFont(size=16),
            text_color="lightblue"
        )
        self.distance_label.pack(pady=(0, 10))
        
        # Address
        self.address_label = ctk.CTkLabel(
            self.card_frame,
            text="123 Main St, City, State",
            font=ctk.CTkFont(size=14),
            text_color="gray",
            wraplength=400
        )
        self.address_label.pack(pady=(0, 15))
        
        # Open link button
        self.link_btn = ctk.CTkButton(
            self.card_frame,
            text="🔗 Open Link",
            command=self._open_link,
            width=150,
            fg_color="gray",
            hover_color="darkgray"
        )
        self.link_btn.pack(pady=(0, 20))
        
        # Button frame
        button_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        button_frame.pack(fill="x")
        
        # Main action buttons (Yes, No, Skip)
        action_frame = ctk.CTkFrame(button_frame, fg_color="transparent")
        action_frame.pack(fill="x", pady=(0, 10))
        
        self.no_btn = ctk.CTkButton(
            action_frame,
            text="← No",
            command=self._on_no,
            width=120,
            height=50,
            font=ctk.CTkFont(size=16, weight="bold"),
            fg_color="darkred",
            hover_color="red"
        )
        self.no_btn.pack(side="left", padx=(0, 10))
        
        self.skip_btn = ctk.CTkButton(
            action_frame,
            text="Skip",
            command=self._on_skip,
            width=100,
            height=50,
            font=ctk.CTkFont(size=16),
            fg_color="gray",
            hover_color="darkgray"
        )
        self.skip_btn.pack(side="left", padx=(0, 10))
        
        self.yes_btn = ctk.CTkButton(
            action_frame,
            text="Yes →",
            command=self._on_yes,
            width=120,
            height=50,
            font=ctk.CTkFont(size=16, weight="bold"),
            fg_color="green",
            hover_color="darkgreen"
        )
        self.yes_btn.pack(side="left")
        
        # List button
        self.list_btn = ctk.CTkButton(
            button_frame,
            text="📋 View Yes List",
            command=self._show_yes_list,
            width=200,
            height=40
        )
        self.list_btn.pack()
        
        # Keyboard hint
        hint_label = ctk.CTkLabel(
            main_frame,
            text="Keyboard: ← No  |  → Yes  |  Space Skip  |  Esc Close",
            font=ctk.CTkFont(size=11),
            text_color="gray"
        )
        hint_label.pack(pady=(15, 0))
    
    def _bind_shortcuts(self):
        """Bind keyboard shortcuts."""
        self.bind("<Left>", lambda e: self._on_no())
        self.bind("<Right>", lambda e: self._on_yes())
        self.bind("<Return>", lambda e: self._on_yes())
        self.bind("<space>", lambda e: self._on_skip())
        self.bind("<Escape>", lambda e: self._close())
    
    def _update_display(self):
        """Update the display with current restaurant."""
        # Update counts
        remaining = len(self.restaurant_pool)
        yes_list = self.persistence.get_yes_list(self.context_hash)
        
        self.remaining_label.configure(text=f"Remaining: {remaining}")
        self.yes_count_label.configure(text=f"✓ Yes: {len(yes_list)}")
        
        if self.current_restaurant:
            restaurant, distance = self.current_restaurant
            
            self.name_label.configure(text=restaurant.name)
            self.distance_label.configure(text=f"📍 {distance:.2f} miles away")
            self.address_label.configure(text=restaurant.address)
            
            # Show/hide link button based on URL availability
            if restaurant.url:
                self.link_btn.pack(pady=(0, 20))
            else:
                self.link_btn.pack_forget()
    
    def _pick_next(self):
        """Pick the next random restaurant."""
        if not self.restaurant_pool:
            self._no_more_restaurants()
            return
        
        # Pick random restaurant
        self.current_restaurant = random.choice(self.restaurant_pool)
        self._update_display()
    
    def _no_more_restaurants(self):
        """Handle when no more restaurants are available."""
        self.current_restaurant = None
        
        self.name_label.configure(text="🎉 All Done!")
        self.distance_label.configure(text="No more restaurants to show")
        self.address_label.configure(text="Check your Yes list or reset the No list")
        self.link_btn.pack_forget()
        
        # Disable action buttons
        self.yes_btn.configure(state="disabled")
        self.no_btn.configure(state="disabled")
        self.skip_btn.configure(state="disabled")
        
        self._update_display()
    
    def _on_yes(self):
        """Handle Yes button click."""
        if not self.current_restaurant:
            return
        
        restaurant, _ = self.current_restaurant
        
        # Add to yes list
        self.persistence.add_yes(self.context_hash, restaurant.id)
        
        # Remove from pool
        self.restaurant_pool.remove(self.current_restaurant)
        
        # Pick next
        self._pick_next()
    
    def _on_no(self):
        """Handle No button click."""
        if not self.current_restaurant:
            return
        
        restaurant, _ = self.current_restaurant
        
        # Add to no list (blacklist)
        self.persistence.add_no(self.context_hash, restaurant.id)
        
        # Remove from pool
        self.restaurant_pool.remove(self.current_restaurant)
        
        # Pick next
        self._pick_next()
    
    def _on_skip(self):
        """Handle Skip button click (doesn't mark yes or no)."""
        if not self.current_restaurant:
            return
        
        # Just pick another random one without removing current from pool
        if len(self.restaurant_pool) > 1:
            # Temporarily remove current to ensure we get a different one
            current = self.current_restaurant
            self.restaurant_pool.remove(current)
            self.current_restaurant = random.choice(self.restaurant_pool)
            self.restaurant_pool.append(current)  # Put it back
            self._update_display()
        # If only one restaurant, just stay on it
    
    def _open_link(self):
        """Open the restaurant URL in the default browser."""
        if self.current_restaurant and self.current_restaurant[0].url:
            webbrowser.open(self.current_restaurant[0].url)
    
    def _show_yes_list(self):
        """Show the yes list modal."""
        YesListModal(self, self.context_hash, self.persistence, self.restaurant_map)
    
    def _close(self):
        """Close the picker window."""
        self.destroy()


class YesListModal(ctk.CTkToplevel):
    """Modal window showing the yes list."""
    
    def __init__(
        self,
        parent,
        context_hash: str,
        persistence: PersistenceManager,
        restaurant_map: dict = None
    ):
        super().__init__(parent)
        
        self.persistence = persistence
        self.context_hash = context_hash
        self.restaurant_map = restaurant_map or {}  # id -> Restaurant
        
        # Window setup
        self.title("✓ Your Yes List")
        self.geometry("500x400")
        self.minsize(400, 300)
        
        # Make modal
        self.transient(parent)
        self.grab_set()
        
        # Build UI
        self._create_widgets()
        
        # Load data
        self._load_yes_list()
        
        self.focus_force()
    
    def _create_widgets(self):
        """Create widgets."""
        main_frame = ctk.CTkFrame(self)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Title
        title_label = ctk.CTkLabel(
            main_frame,
            text="✓ Your Yes List",
            font=ctk.CTkFont(size=20, weight="bold")
        )
        title_label.pack(pady=(0, 15))
        
        # List area (using textbox for scrolling)
        self.list_text = ctk.CTkTextbox(
            main_frame,
            font=ctk.CTkFont(size=14),
            state="disabled"
        )
        self.list_text.pack(fill="both", expand=True, pady=(0, 15))
        
        # Buttons
        btn_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        btn_frame.pack(fill="x")
        
        self.copy_btn = ctk.CTkButton(
            btn_frame,
            text="📋 Copy to Clipboard",
            command=self._copy_to_clipboard,
            width=150
        )
        self.copy_btn.pack(side="left", padx=(0, 10))
        
        self.export_btn = ctk.CTkButton(
            btn_frame,
            text="💾 Export to CSV",
            command=self._export_csv,
            width=150
        )
        self.export_btn.pack(side="left", padx=(0, 10))
        
        self.close_btn = ctk.CTkButton(
            btn_frame,
            text="Close",
            command=self.destroy,
            width=100,
            fg_color="gray",
            hover_color="darkgray"
        )
        self.close_btn.pack(side="right")
    
    def _load_yes_list(self):
        """Load and display the yes list."""
        yes_ids = self.persistence.get_yes_list(self.context_hash)
        
        self.list_text.configure(state="normal")
        self.list_text.delete("1.0", "end")
        
        if not yes_ids:
            self.list_text.insert("1.0", "No restaurants in your Yes list yet.\n\nStart picking to add some!")
            self._yes_list = []
            self._yes_data = []
        else:
            self._yes_data = []
            for i, restaurant_id in enumerate(sorted(yes_ids), 1):
                # Try to get restaurant name from map
                if restaurant_id in self.restaurant_map:
                    restaurant = self.restaurant_map[restaurant_id]
                    display_text = f"{i}. {restaurant.name}\n   📍 {restaurant.address}\n\n"
                    self._yes_data.append({
                        'id': restaurant_id,
                        'name': restaurant.name,
                        'address': restaurant.address
                    })
                else:
                    display_text = f"{i}. {restaurant_id}\n\n"
                    self._yes_data.append({
                        'id': restaurant_id,
                        'name': restaurant_id,
                        'address': ''
                    })
                self.list_text.insert("end", display_text)
            self._yes_list = list(yes_ids)
        
        self.list_text.configure(state="disabled")
    
    def _copy_to_clipboard(self):
        """Copy the yes list to clipboard."""
        if not hasattr(self, '_yes_data') or not self._yes_data:
            messagebox.showinfo("Info", "Nothing to copy.")
            return
        
        lines = []
        for item in self._yes_data:
            if item['address']:
                lines.append(f"{item['name']} - {item['address']}")
            else:
                lines.append(item['name'])
        
        text = "\n".join(lines)
        self.clipboard_clear()
        self.clipboard_append(text)
        messagebox.showinfo("Copied", "Yes list copied to clipboard!")
    
    def _export_csv(self):
        """Export the yes list to a CSV file."""
        if not hasattr(self, '_yes_data') or not self._yes_data:
            messagebox.showinfo("Info", "Nothing to export.")
            return
        
        from tkinter import filedialog
        
        filepath = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            title="Export Yes List"
        )
        
        if filepath:
            try:
                with open(filepath, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    writer.writerow(["Name", "Address", "ID"])
                    for item in self._yes_data:
                        writer.writerow([item['name'], item['address'], item['id']])
                
                messagebox.showinfo("Exported", f"Yes list exported to:\n{filepath}")
            except Exception as e:
                messagebox.showerror("Error", f"Could not export:\n{e}")
