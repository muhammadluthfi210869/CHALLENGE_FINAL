from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                          QPushButton, QFrame, QScrollArea, QLineEdit,
                          QComboBox, QStackedWidget, QSizePolicy, QGraphicsDropShadowEffect, QMessageBox)
from PyQt5.QtGui import QFont, QIcon, QColor, QPainter, QPixmap, QBrush, QPen
from PyQt5.QtCore import Qt, pyqtSignal, QSize, QDateTime, QByteArray, QBuffer, QIODevice
import json
import os
from datetime import datetime
import uuid
import re
from PIL import Image, ImageDraw, ImageFont

class TransactionCard(QFrame):
    """Widget untuk menampilkan item riwayat"""
    ticket_cancelled = pyqtSignal(dict)
    
    def __init__(self, transaction_data):
        super().__init__()
        self.transaction_data = transaction_data
        self.init_ui()
        
    def create_stacked_food_icons(self, items, container_size=60):
        """Membuat tampilan bertumpuk untuk item makanan"""
        if not items:
            return None
            
        # Container untuk icon makanan
        container = QFrame()
        container.setFixedSize(container_size, container_size)
        container.setStyleSheet("""
            background: transparent;
        """)
        
        # Maksimal 3 item yang ditampilkan
        max_items = min(len(items), 3)
        item_size = 40  # Ukuran setiap icon
        offset = 10     # Jarak antar icon
        
        # Layout absolute untuk penempatan icon
        container.setLayout(QVBoxLayout())
        container.layout().setContentsMargins(0, 0, 0, 0)
        
        for i in range(max_items):
            item = items[i]
            item_name = ""
            if isinstance(item, dict):
                if "name" in item and isinstance(item["name"], dict):
                    item_name = item["name"].get("name", "").lower()
                else:
                    item_name = item.get("name", "").lower()
            
            # Frame untuk setiap icon
            icon_frame = QLabel(container)
            icon_frame.setFixedSize(item_size, item_size)
            icon_frame.setStyleSheet("""
                background-color: #252525;
                border-radius: 20px;
                padding: 5px;
            """)
            
            # Cari icon yang sesuai
            icon_path = self.find_food_icon(item_name)
            if icon_path and os.path.exists(icon_path):
                pixmap = QPixmap(icon_path)
                icon_frame.setPixmap(pixmap.scaled(item_size-10, item_size-10, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            
            # Posisikan icon dengan offset
            icon_frame.move(i * offset, i * offset)
            icon_frame.raise_()
            
        return container
        
    def find_food_icon(self, food_name):
        """Mencari icon makanan berdasarkan nama"""
        if not food_name:
            return os.path.join('assets', 'icons', 'food', 'food_default.png')
            
        food_name = food_name.lower()
        print(f"Looking for icon for food: '{food_name}'")
        
        icons_folder = os.path.join('assets', 'icons', 'food')
        if not os.path.exists(icons_folder):
            os.makedirs(icons_folder, exist_ok=True)
            
        # Mapping nama makanan ke icon
        food_icons = {
            'popcorn': 'popcorn.png',
            'cheese': 'popcorn.png',  # Popcorn with cheese is still popcorn
            'caramel': 'popcorn.png', # Popcorn with caramel is still popcorn
            's': 'popcorn.png',       # Popcorn (S) small
            'm': 'popcorn.png',       # Popcorn (M) medium
            'l': 'popcorn.png',       # Popcorn (L) large
            'soda': 'soda.png',
            'cola': 'soda.png',
            'air': 'water.png',
            'mineral': 'water.png',
            'nachos': 'nachos.png',
            'hotdog': 'hotdog.png',
            'burger': 'burger.png',
            'french': 'fries.png',
            'fries': 'fries.png',
            'kentang': 'fries.png',
            'ice cream': 'ice_cream.png',
            'es krim': 'ice_cream.png'
        }
        
        # First check for direct matches
        for key, icon_name in food_icons.items():
            if key == food_name:
                icon_path = os.path.join(icons_folder, icon_name)
                print(f"Found exact match: {icon_path}")
                return icon_path
        
        # Then check for partial matches within the food name
        for key, icon_name in food_icons.items():
            if key in food_name:
                icon_path = os.path.join(icons_folder, icon_name)
                print(f"Found partial match ({key}): {icon_path}")
                return icon_path
        
        # Default food icon if no match found
        default_path = os.path.join(icons_folder, 'food_default.png')
        print(f"No match found, using default: {default_path}")
        return default_path

    def init_ui(self):
        """Inisialisasi antarmuka kartu transaksi"""
        # Set style untuk card
        self.setObjectName("transaction_card")
        self.setStyleSheet("""
            #transaction_card {
                background-color: #1A1A1A;
                border-radius: 10px;
                border: 1px solid #2A2A2A;
            }
            #transaction_card:hover {
                border: 1px solid #FFD700;
            }
        """)
        
        # Layout utama
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)
        
        # Icon/Poster container (kiri)
        if self.transaction_data.get("type") == "Tiket":
            # Poster untuk tiket - larger rectangular container
            poster_container = QFrame()
            poster_container.setFixedSize(120, 180)  # Increased size (was 60x90)
            poster_container.setStyleSheet("""
                background-color: #252525;
                border-radius: 8px;
            """)
            
            poster_layout = QVBoxLayout(poster_container)
            poster_layout.setContentsMargins(0, 0, 0, 0)
            poster_layout.setSpacing(0)
            
            poster_label = QLabel()
            poster_label.setFixedSize(120, 180)  # Increased size (was 60x90)
            poster_label.setScaledContents(True)
            poster_label.setAlignment(Qt.AlignCenter)
            poster_label.setStyleSheet("""
                border-radius: 8px;
                background-color: #1E1E1E;
            """)
            
            movie_title = self.transaction_data.get("movie_title", "")
            if movie_title:
                # Try finding the poster using the helper function from imported module
                try:
                    from helper import find_poster_for_film
                    poster_path = find_poster_for_film(movie_title)
                except ImportError:
                    # Fallback to the internal function if helper module can't be imported
                    poster_path = self.find_poster_for_film(movie_title)
                
                print(f"Using poster path for '{movie_title}': {poster_path}")
                if poster_path and os.path.exists(poster_path):
                    pixmap = QPixmap(poster_path)
                    poster_label.setPixmap(pixmap)
                else:
                    # If poster not found, create a text-based placeholder
                    poster_label.setText(movie_title)
                    poster_label.setWordWrap(True)
                    poster_label.setStyleSheet("""
                        color: white;
                        background-color: #1E1E1E;
                        border-radius: 8px;
                        padding: 10px;
                        font-weight: bold;
                        qproperty-alignment: AlignCenter;
                    """)
            
            poster_layout.addWidget(poster_label)
            main_layout.addWidget(poster_container)
            
            # Content Container (tengah) - HIDE TEXT since we're showing the poster
            content_container = QWidget()
            content_layout = QVBoxLayout(content_container)
            content_layout.setContentsMargins(0, 0, 0, 0)
            content_layout.setSpacing(5)
            
            # Status Container (kanan)
            status_container = QWidget()
            status_layout = QVBoxLayout(status_container)
            status_layout.setContentsMargins(0, 0, 0, 0)
            status_layout.setSpacing(3)
            status_layout.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            
            # Total price (bold and colored according to transaction type)
            total_amount = self.transaction_data.get("total", 0)
            if isinstance(total_amount, str):
                try:
                    total_amount = int(total_amount.replace(".", "").replace(",", ""))
                except:
                    total_amount = 0
            
            total_str = f"Rp {abs(total_amount):,}".replace(",", ".")
            if total_amount > 0:
                total_str = f"+{total_str}"
                color = "#00C853"  # Green for positive/income
            else:
                total_str = f"-{total_str}"
                color = "#FFFFFF"  # White for negative/expense
            
            total_label = QLabel(total_str)
            total_label.setStyleSheet(f"""
                color: {color};
                font-weight: bold;
                font-size: 16px;
                font-family: 'Poppins';
            """)
            total_label.setAlignment(Qt.AlignRight)
            
            # Status label
            status_label = QLabel(self.transaction_data.get("status", ""))
            status_label.setStyleSheet("""
                color: #00C853;
                font-size: 12px;
                font-family: 'Poppins';
            """)
            status_label.setAlignment(Qt.AlignRight)
            
            # Date label
            timestamp = self.transaction_data.get("timestamp", "")
            date_label = QLabel(timestamp)
            date_label.setStyleSheet("""
                color: #888888;
                font-size: 12px;
                font-family: 'Poppins';
            """)
            date_label.setAlignment(Qt.AlignRight)
            
            status_layout.addWidget(total_label)
            status_layout.addWidget(status_label)
            status_layout.addWidget(date_label)
            
            # Add cancel button if the ticket is for a future date
            show_date = self.transaction_data.get('show_date', '')
            show_time = self.transaction_data.get('show_time', '')
            is_presale = self.transaction_data.get('is_presale', False)
            
            # Check if this is a future date/time that can be cancelled
            can_cancel = False
            
            if is_presale:
                # Presale tickets can always be cancelled
                can_cancel = True
            else:
                try:
                    # Parse the show date and time
                    date_format = "%d %B %Y"
                    parsed_date = datetime.strptime(show_date, date_format)
                    hour, minute = map(int, show_time.split(':'))
                    show_datetime = parsed_date.replace(hour=hour, minute=minute)
                    
                    # Can cancel if the show is in the future
                    current_datetime = datetime.now()
                    if show_datetime > current_datetime:
                        # Allow cancellation at least 2 hours before show time
                        time_diff = show_datetime - current_datetime
                        if time_diff.total_seconds() > 7200:  # 2 hours in seconds
                            can_cancel = True
                except Exception as e:
                    print(f"Error checking cancellation eligibility: {str(e)}")
            
            if can_cancel and 'booking_id' in self.transaction_data:
                # Add cancel button
                cancel_button = QPushButton("Batalkan")
                cancel_button.setCursor(Qt.PointingHandCursor)
                cancel_button.setStyleSheet("""
                    QPushButton {
                        background-color: #F44336;
                        color: white;
                        border: none;
                        border-radius: 5px;
                        padding: 5px 10px;
                        font-size: 12px;
                        font-family: 'Poppins';
                        max-width: 90px;
                    }
                    QPushButton:hover {
                        background-color: #D32F2F;
                    }
                """)
                cancel_button.clicked.connect(self.cancel_ticket)
                status_layout.addWidget(cancel_button)
            
            # Add containers to main layout (skip content_container to focus on poster)
            main_layout.addStretch()  # Add stretch between poster and status
            main_layout.addWidget(status_container)
        
        elif self.transaction_data.get("type") == "Makanan":
            # Improved circular food icon
            items = self.transaction_data.get("items", [])
            if items:
                # Get the first food item for the icon
                item = items[0]
                item_name = ""
                
                print(f"Food item: {item}")
                
                if isinstance(item, dict):
                    if "name" in item and isinstance(item["name"], dict):
                        item_name = item["name"].get("name", "")
                        print(f"Found complex item name: {item_name}")
                    else:
                        item_name = item.get("name", "")
                        print(f"Found simple item name: {item_name}")
                elif isinstance(item, str):
                    item_name = item
                    print(f"Found string item name: {item_name}")
                
                # Create circular food icon container
                food_container = QFrame()
                food_container.setFixedSize(60, 60)
                food_container.setStyleSheet("""
                    background-color: #252525;
                    border-radius: 30px;
                    border: 1px solid #333333;
                """)
                
                food_layout = QVBoxLayout(food_container)
                food_layout.setContentsMargins(10, 10, 10, 10)
                food_layout.setAlignment(Qt.AlignCenter)
                
                food_icon = QLabel()
                food_icon.setFixedSize(40, 40)
                food_icon.setAlignment(Qt.AlignCenter)
                food_icon.setStyleSheet("background: transparent; border: none;")
                
                # Find appropriate food icon
                icon_path = self.find_food_icon(item_name)
                print(f"Icon path for {item_name}: {icon_path}")
                
                if icon_path and os.path.exists(icon_path):
                    pixmap = QPixmap(icon_path)
                    food_icon.setPixmap(pixmap.scaled(40, 40, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                    print(f"Set pixmap from {icon_path}")
                else:
                    print(f"Icon path not found: {icon_path}")
                    # Create a text label as fallback
                    if item_name:
                        first_letter = item_name[0].upper() if item_name else "F"
                        food_icon.setText(first_letter)
                        food_icon.setStyleSheet("""
                            background-color: #FFD700;
                            color: #000000;
                            border-radius: 20px;
                            font-size: 20px;
                            font-weight: bold;
                            text-align: center;
                        """)
                
                food_layout.addWidget(food_icon)
                main_layout.addWidget(food_container)
            else:
                # Fallback if no items
                default_container = QFrame()
                default_container.setFixedSize(60, 60)
                default_container.setStyleSheet("""
                    background-color: #252525;
                    border-radius: 30px;
                """)
                main_layout.addWidget(default_container)
        
        else:  # Top Up - show specific bank icon
            # Get payment method from transaction data
            payment_method = self.transaction_data.get("payment_method", "").lower()
            
            # Create circular bank icon container
            icon_container = QFrame()
            icon_container.setFixedSize(60, 60)
            icon_container.setStyleSheet("""
                background-color: #252525;
                border-radius: 30px;
            """)
            
            icon_layout = QVBoxLayout(icon_container)
            icon_layout.setContentsMargins(10, 10, 10, 10)
            icon_layout.setAlignment(Qt.AlignCenter)
            
            icon_label = QLabel()
            icon_label.setFixedSize(40, 40)
            icon_label.setAlignment(Qt.AlignCenter)
            
            # Choose bank icon based on payment method
            bank_icon_path = None
            if "bca" in payment_method:
                bank_icon_path = os.path.join("assets", "icons", "banks", "bca.png")
            elif "bni" in payment_method:
                bank_icon_path = os.path.join("assets", "icons", "banks", "bni.png")
            elif "mandiri" in payment_method:
                bank_icon_path = os.path.join("assets", "icons", "banks", "mandiri.png")
            elif "bri" in payment_method:
                bank_icon_path = os.path.join("assets", "icons", "banks", "bri.png")
            
            # Fallback to generic bank icon if specific bank not found
            if not bank_icon_path or not os.path.exists(bank_icon_path):
                # First check if icons directory exists
                icons_dir = os.path.join("assets", "icons")
                if not os.path.exists(icons_dir):
                    os.makedirs(icons_dir, exist_ok=True)
                    
                # Try to use generic bank icon
                bank_icon_path = os.path.join("assets", "icons", "bank.png")
                
                # If generic bank icon doesn't exist either, create it
                if not os.path.exists(bank_icon_path):
                    # Create directory if needed
                    with open(bank_icon_path, 'wb') as f:
                        # Create a simple blue circle icon
                        pixmap = QPixmap(100, 100)
                        pixmap.fill(Qt.transparent)
                        
                        # Create painter
                        painter = QPainter(pixmap)
                        painter.setRenderHint(QPainter.Antialiasing)
                        
                        # Draw circular background
                        painter.setBrush(QBrush(QColor(0, 106, 206)))  # Blue
                        painter.setPen(Qt.NoPen)
                        painter.drawEllipse(0, 0, 100, 100)
                        
                        # Draw "B" for Bank
                        painter.setPen(QPen(QColor(255, 255, 255)))
                        font = QFont("Arial", 50, QFont.Bold)
                        painter.setFont(font)
                        painter.drawText(pixmap.rect(), Qt.AlignCenter, "B")
                        
                        painter.end()
                        
                        # Save the pixmap to a bytes object and write to file
                        byte_array = QByteArray()
                        buffer = QBuffer(byte_array)
                        buffer.open(QIODevice.WriteOnly)
                        pixmap.save(buffer, "PNG")
                        f.write(byte_array.data())
                        print(f"Created generic bank icon at: {bank_icon_path}")
            
            if os.path.exists(bank_icon_path):
                icon_pixmap = QPixmap(bank_icon_path)
                icon_label.setPixmap(icon_pixmap.scaled(40, 40, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            
            icon_layout.addWidget(icon_label)
            main_layout.addWidget(icon_container)
        
        # Content container (tengah)
        if self.transaction_data.get("type") != "Tiket":  # Skip for movie tickets since we already handled it
            content_container = QFrame()
            content_container.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
            
            content_layout = QVBoxLayout(content_container)
            content_layout.setContentsMargins(0, 0, 0, 0)
            content_layout.setSpacing(5)
            
            # Header dengan timestamp
            header_layout = QHBoxLayout()
            
            transaction_type_label = QLabel(self.transaction_data.get("type", ""))
            transaction_type_label.setStyleSheet("""
                color: #FFD700;
                font-weight: bold;
                font-size: 16px;
                font-family: 'Poppins';
            """)
            
            timestamp_label = QLabel(self.transaction_data.get("timestamp", ""))
            timestamp_label.setStyleSheet("""
                color: #808080;
                font-size: 12px;
                font-family: 'Poppins';
            """)
            
            header_layout.addWidget(transaction_type_label)
            header_layout.addStretch()
            header_layout.addWidget(timestamp_label)
            
            content_layout.addLayout(header_layout)
            
            # Process different transaction types
            if self.transaction_data.get("type") == "Tiket":
                # Movie title
                movie_title = QLabel(self.transaction_data.get("movie_title", ""))
                movie_title.setStyleSheet("color: #FFFFFF; font-weight: bold; font-size: 14px; font-family: 'Poppins';")
                content_layout.addWidget(movie_title)
                
                # Cinema and seats info
                cinema_info = QLabel(f"{self.transaction_data.get('cinema', '')} - {self.transaction_data.get('studio_type', '')}")
                cinema_info.setStyleSheet("color: #CCCCCC; font-size: 13px; font-family: 'Poppins';")
                content_layout.addWidget(cinema_info)
                
                seats_info = QLabel(f"Kursi: {', '.join(self.transaction_data.get('seats', []))}")
                seats_info.setStyleSheet("color: #CCCCCC; font-size: 13px; font-family: 'Poppins';")
                content_layout.addWidget(seats_info)
                
                # Show date and time
                datetime_info = QLabel(f"Jadwal: {self.transaction_data.get('show_date', '')} {self.transaction_data.get('show_time', '')}")
                datetime_info.setStyleSheet("color: #CCCCCC; font-size: 13px; font-family: 'Poppins';")
                content_layout.addWidget(datetime_info)
            
            elif self.transaction_data.get("type") == "Makanan":
                # Food items with detailed information
                items = self.transaction_data.get("items", [])
                total_price = 0
                
                for item in items:
                    item_name = ""
                    price = 0
                    quantity = 0
                    
                    if isinstance(item, dict):
                        if "name" in item and isinstance(item["name"], dict):
                            product = item["name"]
                            item_name = product.get("name", "Unknown")
                            price = product.get("price", 0)
                            quantity = item.get("quantity", 1)
                        else:
                            item_name = item.get("name", "Unknown")
                            quantity = item.get("quantity", 1)
                            price = item.get("price", 0)
                    
                    total_price += price * quantity
                    
                    # Create item info
                    item_info = QLabel(f"{item_name} x{quantity} - Rp {price * quantity:,}".replace(",", "."))
                    item_info.setStyleSheet("color: #CCCCCC; font-size: 13px; font-family: 'Poppins';")
                    content_layout.addWidget(item_info)
                
                # Update total in transaction data if not set
                if self.transaction_data.get("total", 0) == 0:
                    self.transaction_data["total"] = -total_price
            
            else:  # Top Up
                amount = self.transaction_data.get("total", 0)
                amount_text = f"Rp {abs(amount):,}".replace(',', '.')
                amount_label = QLabel(f"Nominal Top Up: {amount_text}")
                amount_label.setStyleSheet("color: #FFFFFF; font-size: 14px; font-family: 'Poppins';")
                content_layout.addWidget(amount_label)
        
        # Status container (kanan)
        status_container = QFrame()
        status_container.setFixedWidth(150)
        
        status_layout = QVBoxLayout(status_container)
        status_layout.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        
        # Total amount
        total = self.transaction_data.get("total", 0)
        if total == 0 and self.transaction_data.get("type") == "Tiket":
            # Jika total 0 untuk tiket, ambil harga dari ticket_price
            total = -self.transaction_data.get("ticket_price", 0)
            self.transaction_data["total"] = total
        
        total_text = f"Rp {abs(total):,}".replace(',', '.')
        if total > 0:
            total_text = f"+{total_text}"
            total_color = "#4CAF50"  # Hijau untuk nilai positif
        else:
            total_text = f"-{total_text}"
            total_color = "#F44336"  # Merah untuk nilai negatif
        
        total_label = QLabel(total_text)
        total_label.setStyleSheet(f"""
            color: {total_color};
            font-weight: bold;
            font-size: 16px;
            font-family: 'Poppins';
        """)
        total_label.setAlignment(Qt.AlignRight)
        
        # Status label
        status_label = QLabel(self.transaction_data.get("status", ""))
        status_label.setStyleSheet("""
            color: #00C853;
            font-size: 12px;
            font-family: 'Poppins';
        """)
        status_label.setAlignment(Qt.AlignRight)
        
        status_layout.addWidget(total_label)
        status_layout.addWidget(status_label)
        
        # Add containers to main layout
        main_layout.addWidget(content_container)
        main_layout.addWidget(status_container)
        
    def find_poster_for_film(self, film_title):
        """Mencari poster film berdasarkan judul film"""
        try:
            if film_title is None:
                return None
            
            # Ensure posters directory exists
            posters_dir = os.path.join("assets", "posters")
            if not os.path.exists(posters_dir):
                os.makedirs(posters_dir, exist_ok=True)
                print(f"Created posters directory at: {posters_dir}")
            
            # Normalize film title (lowercase without punctuation)
            normalized_title = film_title.lower()
            normalized_title = re.sub(r'[^\w\s]', '', normalized_title)
            
            # Check all files in the posters directory
            for file_name in os.listdir(posters_dir):
                file_path = os.path.join(posters_dir, file_name)
                if os.path.isfile(file_path):
                    # Check if filename matches exactly
                    base_name = os.path.splitext(file_name)[0].lower()
                    base_name = re.sub(r'[^\w\s]', '', base_name)
                    
                    # Exact match
                    if base_name == normalized_title:
                        return file_path
                    
                    # Partial match (if title contains file name or vice versa)
                    if base_name in normalized_title or normalized_title in base_name:
                        return file_path
            
            # If no poster found, create a generic one with the film title
            generic_poster_path = os.path.join(posters_dir, f"{normalized_title}.png")
            self.create_generic_film_poster(generic_poster_path, film_title)
            return generic_poster_path
            
        except Exception as e:
            print(f"Error finding poster for film: {e}")
            import traceback
            traceback.print_exc()
            return None

    def create_generic_film_poster(self, path, film_title):
        """Create a generic poster for a film when the actual poster is not found"""
        try:
            # Create a blank image with gradient background
            width, height = 300, 450
            image = Image.new('RGB', (width, height), (0, 0, 0))
            draw = ImageDraw.Draw(image)
            
            # Create gradient background (dark blue to black)
            for y in range(height):
                # Calculate the gradient color
                r = int(0 * (1 - y/height))
                g = int(30 * (1 - y/height))
                b = int(60 * (1 - y/height))
                
                # Draw a horizontal line with this color
                draw.line([(0, y), (width, y)], fill=(r, g, b))
            
            # Try to load a font, use default if not available
            try:
                font_large = ImageFont.truetype("arial.ttf", 36)
                font_small = ImageFont.truetype("arial.ttf", 24)
            except IOError:
                font_large = ImageFont.load_default()
                font_small = font_large
            
            # Wrap text if it's too long
            wrapped_title = self.wrap_text(film_title, font_large, width-40)
            
            # Draw film title in the center
            text_bbox = draw.multiline_textbbox((0, 0), wrapped_title, font=font_large)
            text_width, text_height = text_bbox[2] - text_bbox[0], text_bbox[3] - text_bbox[1]
            
            x = (width - text_width) // 2
            y = (height - text_height) // 2
            
            # Add subtle glow effect
            for offset in range(3, 0, -1):
                draw.multiline_text((x-offset, y-offset), wrapped_title, fill=(0, 50, 100), font=font_large, align="center")
            
            # Draw the main text
            draw.multiline_text((x, y), wrapped_title, fill=(255, 255, 255), font=font_large, align="center")
            
            # Add "No Poster Available" text at the bottom
            no_poster_text = "No Poster Available"
            text_bbox = draw.textbbox((0, 0), no_poster_text, font=font_small)
            text_width = text_bbox[2] - text_bbox[0]
            
            x = (width - text_width) // 2
            y = height - 50
            
            draw.text((x, y), no_poster_text, fill=(200, 200, 200), font=font_small)
            
            # Save the image
            image.save(path)
            print(f"Created generic film poster at: {path}")
            
        except Exception as e:
            print(f"Error creating generic film poster: {e}")
            import traceback
            traceback.print_exc()

    def wrap_text(self, text, font, max_width):
        """Wrap text to fit within a given width"""
        words = text.split()
        lines = []
        current_line = []
        
        for word in words:
            # Add the word to the current line
            current_line.append(word)
            
            # Check if the current line is too wide
            test_line = " ".join(current_line)
            width = font.getlength(test_line) if hasattr(font, 'getlength') else font.getsize(test_line)[0]
            
            if width > max_width:
                # If too wide, remove the last word and add the current line to lines
                if len(current_line) > 1:
                    current_line.pop()
                    lines.append(" ".join(current_line))
                    current_line = [word]
                else:
                    # If a single word is too wide, keep it anyway
                    lines.append(test_line)
                    current_line = []
        
        # Add the last line
        if current_line:
            lines.append(" ".join(current_line))
        
        return "\n".join(lines)

    def cancel_ticket(self):
        """Handle ticket cancellation"""
        # Get booking ID and username
        booking_id = self.transaction_data.get('booking_id')
        if not booking_id:
            QMessageBox.warning(self, "Pembatalan Gagal", "ID Booking tidak ditemukan")
            return
        
        # Ask for confirmation
        confirm = QMessageBox()
        confirm.setWindowTitle("Konfirmasi Pembatalan")
        confirm.setText("Anda yakin ingin membatalkan tiket ini?")
        confirm.setInformativeText("Pembayaran akan dikembalikan ke saldo Anda")
        confirm.setIcon(QMessageBox.Question)
        confirm.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
        confirm.setDefaultButton(QMessageBox.No)
        
        if confirm.exec_() == QMessageBox.Yes:
            # Process cancellation
            # Get username from transaction data
            username = self.transaction_data.get('username')
            
            if not username:
                QMessageBox.warning(self, "Pembatalan Gagal", "Data pengguna tidak ditemukan")
                return
            
            # Call BookingModel to cancel booking
            from models import BookingModel
            
            success, message, result = BookingModel.cancel_booking(booking_id, username)
            
            if success:
                # Show success message
                QMessageBox.information(self, "Pembatalan Berhasil", message)
                
                # Emit signal to notify history page
                if result:
                    # Create cancellation transaction for history
                    cancellation_data = {
                        "type": "Pembatalan Tiket",
                        "timestamp": datetime.now().strftime("%d/%m/%Y %H:%M"),
                        "total": result["refund_amount"],  # Positive value for refund
                        "movie_title": self.transaction_data.get("movie_title", ""),
                        "cinema": self.transaction_data.get("cinema", ""),
                        "booking_id": booking_id,
                        "username": username,
                        "status": "Dikembalikan"
                    }
                    
                    self.ticket_cancelled.emit({
                        "new_saldo": result["new_saldo"],
                        "cancellation_data": cancellation_data,
                        "original_booking_id": booking_id
                    })
            else:
                # Show error message
                QMessageBox.critical(self, "Pembatalan Gagal", message)

class HistoryPage(QWidget):
    """Halaman untuk menampilkan riwayat transaksi"""
    update_balance = pyqtSignal(dict)  # Signal to update balance
    
    def __init__(self, user_data):
        super().__init__()
        self.user_data = user_data
        self.transactions = []
        self.init_ui()
        self.ensure_bank_icons_directory()
        self.ensure_food_icons_directory()
        self.load_history()
        
    def init_ui(self):
        # Create empty state widget that can be reused
        self.empty_state = QWidget()
        self.empty_state.setVisible(False)
        
        # Main layout
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(40, 40, 40, 40)
        main_layout.setSpacing(20)
        
        # Header section
        header_container = QWidget()
        header_layout = QHBoxLayout(header_container)
        header_layout.setContentsMargins(0, 0, 0, 0)
        
        # Title with icon
        title_container = QHBoxLayout()
        title_icon = QLabel()
        icon_path = os.path.join("assets", "icons", "history.png")
        if os.path.exists(icon_path):
            title_icon.setPixmap(QIcon(icon_path).pixmap(QSize(32, 32)))
        
        title = QLabel("Riwayat Transaksi")
        title.setStyleSheet("""
            QLabel {
                color: #FFFFFF;
                font-size: 28px;
                font-weight: 600;
                font-family: 'Poppins';
            }
        """)
        
        title_container.addWidget(title_icon)
        title_container.addWidget(title)
        title_container.addStretch()
        
        # Filter and search section
        filter_search_container = QWidget()
        filter_search_layout = QHBoxLayout(filter_search_container)
        filter_search_layout.setContentsMargins(0, 0, 0, 0)
        filter_search_layout.setSpacing(20)
        
        # Filter combo
        self.filter_combo = QComboBox()
        self.filter_combo.addItems(["Semua", "Tiket", "Makanan", "Top Up"])
        self.filter_combo.setStyleSheet("""
            QComboBox {
                background-color: #1F1F1F;
                color: #FFFFFF;
                border: 1px solid #333333;
                border-radius: 8px;
                padding: 8px 12px;
                min-width: 150px;
                font-family: 'Montserrat';
            }
            QComboBox::drop-down {
                border: none;
            }
            QComboBox::down-arrow {
                image: url(assets/icons/dropdown.png);
                width: 12px;
                height: 12px;
            }
            QComboBox QAbstractItemView {
                background-color: #1F1F1F;
                color: #FFFFFF;
                selection-background-color: #333333;
                border: 1px solid #333333;
            }
        """)
        self.filter_combo.currentTextChanged.connect(self.filter_transactions)
        
        # Search input
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Cari transaksi...")
        self.search_input.setStyleSheet("""
            QLineEdit {
                background-color: #1F1F1F;
                color: #FFFFFF;
                border: 1px solid #333333;
                border-radius: 8px;
                padding: 8px 12px;
                font-family: 'Montserrat';
            }
            QLineEdit::placeholder {
                color: #888888;
            }
        """)
        self.search_input.textChanged.connect(self.filter_transactions)
        
        filter_search_layout.addWidget(self.filter_combo)
        filter_search_layout.addWidget(self.search_input)
        filter_search_layout.addStretch()
        
        # Add header components to header layout
        header_layout.addLayout(title_container)
        header_layout.addWidget(filter_search_container)
        
        # Transactions container
        transactions_container = QWidget()
        transactions_container.setStyleSheet("""
            QWidget {
                background-color: #1A1A1A;
                border-radius: 12px;
            }
        """)
        
        # Transactions scroll area
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setStyleSheet("""
            QScrollArea {
                border: none;
                background-color: transparent;
            }
            QScrollBar:vertical {
                border: none;
                background-color: #1F1F1F;
                width: 8px;
                margin: 0px;
            }
            QScrollBar::handle:vertical {
                background-color: #333333;
                border-radius: 4px;
                min-height: 20px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                border: none;
                background: none;
            }
        """)
        
        # Transactions content widget
        transactions_widget = QWidget()
        self.transactions_layout = QVBoxLayout(transactions_widget)
        self.transactions_layout.setContentsMargins(20, 20, 20, 20)
        self.transactions_layout.setSpacing(12)
        self.transactions_layout.setAlignment(Qt.AlignTop)
        
        scroll_area.setWidget(transactions_widget)
        
        # Add scroll area to transactions container
        transactions_layout = QVBoxLayout(transactions_container)
        transactions_layout.setContentsMargins(0, 0, 0, 0)
        transactions_layout.addWidget(scroll_area)
        
        # Add all components to main layout
        main_layout.addWidget(header_container)
        main_layout.addWidget(transactions_container)
    
    def add_transaction(self, transaction_data):
        """Menambahkan transaksi baru ke history"""
        # Add timestamp if not present
        if "timestamp" not in transaction_data:
            transaction_data["timestamp"] = QDateTime.currentDateTime().toString("dd/MM/yyyy HH:mm")
        
        # Generate unique transaction ID if not present
        if "transaction_id" not in transaction_data:
            transaction_data["transaction_id"] = str(uuid.uuid4())
        
        # Check for duplicates using more specific criteria
        is_duplicate = False
        for existing_transaction in self.transactions:
            # For tickets, check specific ticket details
            if transaction_data["type"] == "Tiket" and existing_transaction.get("type") == "Tiket":
                if (existing_transaction.get("movie_title") == transaction_data.get("movie_title") and
                    existing_transaction.get("show_date") == transaction_data.get("show_date") and
                    existing_transaction.get("show_time") == transaction_data.get("show_time") and
                    existing_transaction.get("seats") == transaction_data.get("seats") and
                    existing_transaction.get("timestamp") == transaction_data.get("timestamp")):
                    is_duplicate = True
                    break
            # For food orders, check more than just transaction_id
            elif transaction_data["type"] == "Makanan" and existing_transaction.get("type") == "Makanan":
                # Check timestamp - if it's the same timestamp, it's likely a duplicate
                if existing_transaction.get("timestamp") == transaction_data.get("timestamp"):
                    # Also check total to be extra sure
                    if existing_transaction.get("total") == transaction_data.get("total"):
                        is_duplicate = True
                        break
                # Also check transaction_id if it exists
                elif transaction_data.get("transaction_id") and transaction_data["transaction_id"] == existing_transaction.get("transaction_id"):
                    is_duplicate = True
                    break
            # For other transactions, use transaction_id if available
            elif transaction_data.get("transaction_id"):
                if transaction_data["transaction_id"] == existing_transaction.get("transaction_id"):
                    is_duplicate = True
                    break
        
        # Only add if not a duplicate
        if not is_duplicate:
            # Add to transactions list
            self.transactions.insert(0, transaction_data)
            # Save to file
            self.save_history()
            # Refresh display
            self.filter_transactions()
            print(f"Added new transaction of type: {transaction_data.get('type')}")
        else:
            print(f"Skipped duplicate transaction of type: {transaction_data.get('type')}")
    
    def load_history(self):
        """Muat data riwayat dari penyimpanan"""
        if not self.user_data or 'username' not in self.user_data:
            return
            
        # Path file riwayat
        history_file = os.path.join("data", "history", f"{self.user_data['username']}.json")
        
        try:
            if os.path.exists(history_file):
                with open(history_file, 'r') as f:
                    self.transactions = json.load(f)
                    
                    # Process the loaded transactions to ensure they have a consistent format
                    for i, transaction in enumerate(self.transactions):
                        # Fix the old format where items is a list of lists instead of dictionaries
                        if isinstance(transaction, dict) and "items" in transaction:
                            if isinstance(transaction["items"], list):
                                # Check if the items list contains lists instead of dicts
                                for j, item in enumerate(transaction["items"]):
                                    if isinstance(item, list):
                                        # Convert [product_dict, quantity] to the new format
                                        product = item[0]
                                        quantity = item[1]
                                        self.transactions[i]["items"][j] = {
                                            "name": product,
                                            "quantity": quantity,
                                            "price": product.get("price", 0) * quantity 
                                        }
                        
                        # Fix dates in old format
                        if isinstance(transaction, dict) and "date" in transaction and "timestamp" not in transaction:
                            self.transactions[i]["timestamp"] = transaction["date"]
                    
                    self.filter_transactions()
        except Exception as e:
            print(f"Error loading history: {str(e)}")
            import traceback
            traceback.print_exc()
    
    def save_history(self):
        """Simpan data riwayat ke penyimpanan"""
        if not self.user_data or 'username' not in self.user_data:
            return
            
        # Buat direktori jika belum ada
        os.makedirs(os.path.join("data", "history"), exist_ok=True)
        
        # Path file riwayat
        history_file = os.path.join("data", "history", f"{self.user_data['username']}.json")
        
        try:
            with open(history_file, 'w') as f:
                json.dump(self.transactions, f, indent=4)
        except Exception as e:
            print(f"Error saving history: {str(e)}")
    
    def filter_transactions(self):
        """Filter transactions based on selected filter and search text"""
        filter_text = self.filter_combo.currentText()
        search_text = self.search_input.text().lower()
        
        # Clear current layout
        while self.transactions_layout.count():
            item = self.transactions_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        # Filter transactions
        filtered_transactions = []
        for transaction in self.transactions:
            transaction_type = transaction.get("type", "")
            
            # Apply type filter
            if filter_text != "Semua" and transaction_type != filter_text:
                continue
            
            # Apply search filter
            if search_text:
                search_found = False
                
                # Search in different fields based on transaction type
                if transaction_type == "Tiket":
                    searchable_fields = ["movie_title", "cinema", "booking_id"]
                elif transaction_type == "Makanan":
                    searchable_fields = ["items"]
                else:  # Top Up
                    searchable_fields = ["payment_method", "timestamp"]
                    
                for field in searchable_fields:
                    field_value = transaction.get(field, "")
                    
                    # Special handling for items list
                    if field == "items" and isinstance(field_value, list):
                        for item in field_value:
                            if isinstance(item, dict) and "name" in item:
                                # Handle nested name structure
                                if isinstance(item["name"], dict) and "name" in item["name"]:
                                    if search_text in item["name"]["name"].lower():
                                        search_found = True
                                        break
                                # Handle direct name
                                elif isinstance(item["name"], str) and search_text in item["name"].lower():
                                    search_found = True
                                    break
                                # Handle name stored directly in item
                                elif "name" in item and search_text in item["name"].lower():
                                    search_found = True
                                    break
                    elif isinstance(field_value, str) and search_text in field_value.lower():
                        search_found = True
                        break
                    
                if not search_found:
                    continue
                
            # If transaction passes all filters, add it to filtered list
            filtered_transactions.append(transaction)
        
        # Show filtered transactions
        if filtered_transactions:
            for transaction in filtered_transactions:
                # Create and add the transaction card
                card = TransactionCard(transaction)
                
                # Connect the ticket_cancelled signal
                card.ticket_cancelled.connect(self.on_ticket_cancelled)
                
                # Add shadow effect
                shadow = QGraphicsDropShadowEffect()
                shadow.setBlurRadius(15)
                shadow.setColor(QColor(0, 0, 0, 60))
                shadow.setOffset(0, 3)
                card.setGraphicsEffect(shadow)
                
                self.transactions_layout.addWidget(card)
            
            # Make sure empty state is hidden
            if hasattr(self, 'empty_state'):
                self.empty_state.setVisible(False)
        else:
            self._show_empty_state("Tidak ada transaksi yang ditemukan")
    
    def _show_empty_state(self, message):
        """Menampilkan pesan ketika tidak ada transaksi"""
        # Clear any existing widgets first
        while self.transactions_layout.count():
            item = self.transactions_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
                
        # Create empty state widget
        empty_widget = QWidget()
        empty_layout = QVBoxLayout(empty_widget)
        empty_layout.setAlignment(Qt.AlignCenter)
        
        empty_icon = QLabel()
        icon_path = os.path.join("assets", "icons", "empty.png")
        if os.path.exists(icon_path):
            empty_icon.setPixmap(QIcon(icon_path).pixmap(QSize(64, 64)))
        empty_icon.setAlignment(Qt.AlignCenter)
        
        empty_text = QLabel(message)
        empty_text.setStyleSheet("""
            color: #888888;
            font-size: 16px;
            font-family: 'Montserrat';
        """)
        empty_text.setAlignment(Qt.AlignCenter)
        
        empty_layout.addWidget(empty_icon)
        empty_layout.addWidget(empty_text)
        
        # Store the reference to the current empty state widget
        self.empty_state = empty_widget
        self.empty_state.setVisible(True)
        
        # Add the empty state widget to the layout
        self.transactions_layout.addWidget(empty_widget)
    
    def update_user_data(self, user_data):
        """Update data user dan muat ulang riwayat"""
        self.user_data = user_data
        self.load_history()
    
    def ensure_bank_icons_directory(self):
        """Memastikan direktori untuk ikon bank tersedia"""
        try:
            # Make sure all parent directories exist
            assets_dir = os.path.join("assets")
            icons_dir = os.path.join("assets", "icons")
            banks_dir = os.path.join("assets", "icons", "banks")
            
            if not os.path.exists(assets_dir):
                os.makedirs(assets_dir, exist_ok=True)
                print(f"Created assets directory at: {assets_dir}")
            
            if not os.path.exists(icons_dir):
                os.makedirs(icons_dir, exist_ok=True)
                print(f"Created icons directory at: {icons_dir}")
            
            if not os.path.exists(banks_dir):
                os.makedirs(banks_dir, exist_ok=True)
                print(f"Created banks directory at: {banks_dir}")
                
            # Create generic bank icons if they don't exist
            sample_banks = {
                "bca.png": (0, 106, 206),  # Blue
                "bni.png": (255, 91, 0),   # Orange
                "mandiri.png": (0, 120, 160),  # Blue-green
                "bri.png": (0, 149, 218)   # Light blue
            }
            
            for bank_file, color in sample_banks.items():
                bank_path = os.path.join(banks_dir, bank_file)
                if not os.path.exists(bank_path):
                    self.create_generic_bank_icon(bank_path, color)
                
        except Exception as e:
            print(f"Error in ensure_bank_icons_directory: {e}")
            import traceback
            traceback.print_exc()

    def create_generic_bank_icon(self, path, color):
        """Membuat ikon bank generik dengan inisial bank"""
        try:
            # Create a 100x100 transparent pixmap
            pixmap = QPixmap(100, 100)
            pixmap.fill(Qt.transparent)
            
            # Create painter
            painter = QPainter(pixmap)
            painter.setRenderHint(QPainter.Antialiasing)
            
            # Draw circular background
            painter.setBrush(QBrush(QColor(*color)))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(0, 0, 100, 100)
            
            # Draw bank name
            bank_name = os.path.basename(path).split('.')[0].upper()
            painter.setPen(QPen(QColor(255, 255, 255)))
            font = QFont("Arial", 36, QFont.Bold)
            painter.setFont(font)
            painter.drawText(pixmap.rect(), Qt.AlignCenter, bank_name)
            
            painter.end()
            
            # Save the pixmap
            pixmap.save(path)
            print(f"Created generic bank icon at: {path}")
        except Exception as e:
            print(f"Error creating generic bank icon: {e}")
            import traceback
            traceback.print_exc()

    def ensure_food_icons_directory(self):
        """Memastikan direktori untuk ikon makanan tersedia"""
        try:
            # Make sure all parent directories exist
            assets_dir = os.path.join("assets")
            icons_dir = os.path.join("assets", "icons")
            food_dir = os.path.join("assets", "icons", "food")
            
            if not os.path.exists(assets_dir):
                os.makedirs(assets_dir, exist_ok=True)
                print(f"Created assets directory at: {assets_dir}")
            
            if not os.path.exists(icons_dir):
                os.makedirs(icons_dir, exist_ok=True)
                print(f"Created icons directory at: {icons_dir}")
            
            if not os.path.exists(food_dir):
                os.makedirs(food_dir, exist_ok=True)
                print(f"Created food icons directory at: {food_dir}")
                
            # Create generic food icons if they don't exist
            sample_foods = {
                "popcorn.png": (255, 204, 0),  # Yellow for popcorn
                "soda.png": (180, 0, 0),       # Red for soda/drinks
                "hotdog.png": (180, 90, 0),    # Brown for hotdog
                "nachos.png": (230, 180, 0),   # Orange for nachos
                "burger.png": (130, 70, 0),    # Brown for burger
                "fries.png": (230, 180, 0),    # Golden for fries
                "water.png": (0, 140, 200),    # Blue for water
                "ice_cream.png": (240, 240, 240),  # White for ice cream
                "food_default.png": (100, 180, 100)  # Green for default
            }
            
            for food_file, color in sample_foods.items():
                food_path = os.path.join(food_dir, food_file)
                if not os.path.exists(food_path):
                    self.create_generic_food_icon(food_path, color)
                
        except Exception as e:
            print(f"Error in ensure_food_icons_directory: {e}")
            import traceback
            traceback.print_exc()

    def create_generic_food_icon(self, path, color):
        """Membuat ikon makanan generik"""
        try:
            # Create a 100x100 transparent pixmap
            pixmap = QPixmap(100, 100)
            pixmap.fill(Qt.transparent)
            
            # Create painter
            painter = QPainter(pixmap)
            painter.setRenderHint(QPainter.Antialiasing)
            
            # Draw circular background
            painter.setBrush(QBrush(QColor(*color)))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(0, 0, 100, 100)
            
            # Draw food name
            food_name = os.path.basename(path).split('.')[0].upper()
            painter.setPen(QPen(QColor(255, 255, 255)))
            font = QFont("Arial", 14, QFont.Bold)
            painter.setFont(font)
            painter.drawText(pixmap.rect(), Qt.AlignCenter, food_name)
            
            painter.end()
            
            # Save the pixmap
            pixmap.save(path)
            print(f"Created generic food icon at: {path}")
        except Exception as e:
            print(f"Error creating generic food icon: {e}")
            import traceback
            traceback.print_exc()

    def on_ticket_cancelled(self, data):
        """Handle ticket cancellation"""
        # Update user's balance
        new_saldo = data.get("new_saldo")
        if new_saldo is not None and self.user_data:
            self.user_data["saldo"] = new_saldo
            self.update_balance.emit({"new_saldo": new_saldo})
        
        # Add cancellation transaction to history
        cancellation_data = data.get("cancellation_data")
        if cancellation_data:
            self.add_transaction(cancellation_data)
        
        # Update original transaction status if possible
        booking_id = data.get("original_booking_id")
        if booking_id:
            # Find the transaction card with this booking ID and update its status
            for i in range(self.transactions_layout.count()):
                item = self.transactions_layout.itemAt(i)
                if item and item.widget():
                    card = item.widget()
                    if isinstance(card, TransactionCard) and card.transaction_data.get("booking_id") == booking_id:
                        # Update the card status or hide it
                        card.hide()  # Option 1: Hide the cancelled transaction
                        # Alternative: Update status instead of hiding
                        # card.transaction_data["status"] = "Dibatalkan"
                        # card.update()
                        break
        
        # Save updated history
        self.save_history() 
