# Nama: Excell Timothy Josua Tarigan
# NIM: 241524038
# Kelas: D4-1B
# Deskripsi: Halaman pemesanan tiket bioskop

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                          QPushButton, QFrame, QGridLayout, QLineEdit, QComboBox,
                          QButtonGroup, QRadioButton, QScrollArea, QMessageBox, QSpacerItem,
                          QSizePolicy, QGroupBox)
from PyQt5.QtGui import QFont, QPixmap, QIcon, QColor, QPalette
from PyQt5.QtCore import Qt, pyqtSignal, QSize, QDateTime, QDate, QTimer
import os
import json
import random
from datetime import datetime, timedelta
from models import UserModel, BookingModel
from helper import find_poster_for_film, setup_message_box
import re
import string
import time
from PyQt5.QtWidgets import QApplication
import qrcode
from io import BytesIO
import hashlib

# Data bioskop per kota
CINEMA_DATA = {
    "Jakarta": [
        "CGV Grand Indonesia",
        "XXI Plaza Indonesia",
        "XXI Kota Kasablanka",
        "CGV Central Park",
        "Cinema 21 Mall Taman Anggrek"
    ],
    "Bandung": [
        "CGV Paris Van Java",
        "XXI Cihampelas Walk",
        "CGV BEC Mall",
        "XXI Trans Studio Mall",
        "Cinema 21 Bandung Trade Center"
    ],
    "Surabaya": [
        "CGV Tunjungan Plaza",
        "XXI Pakuwon Mall",
        "Cinema 21 Grand City",
        "XXI Royal Plaza",
        "CGV Marvell City"
    ],
    "Yogyakarta": [
        "CGV Hartono Mall",
        "XXI Ambarrukmo Plaza",
        "CGV J-Walk",
        "XXI Sleman City Hall",
        "Cinema 21 Jogja City Mall"
    ],
    "Bali": [
        "XXI Beachwalk",
        "CGV Plaza Renon",
        "XXI Park 23",
        "XXI Level 21",
        "Cinema 21 Galeria Bali"
    ]
}

# City codes for booking ID
CITY_CODES = {
    "Jakarta": "jkt",
    "Bandung": "bdg",
    "Surabaya": "sby",
    "Yogyakarta": "yog",
    "Bali": "bli"
}

# Cinema type codes
CINEMA_TYPE_CODES = {
    "CGV": "1",
    "XXI": "2",
    "Cinema 21": "3"
}

# Daftar teater
THEATER_NUMBERS = ["Teater 1", "Teater 2", "Teater 3", "Teater 4", "Teater 5"]

# Function to generate user ID from username
def generate_user_id(username):
    """Convert username to numeric ID based on ASCII values"""
    # If username is longer than 8 chars, use only first 8
    username = username[:8]
    # Convert each character to its ASCII value and pad with zeros
    ascii_values = [str(ord(c)).zfill(3) for c in username]
    # Join all values together
    return ''.join(ascii_values)

# Function to generate film code
def generate_film_code(title):
    """Generate 3-character code from film title"""
    # Clean the title
    title = title.lower()
    # Remove special characters and spaces
    title = re.sub(r'[^a-z0-9]', '', title)
    
    if len(title) <= 3:
        # If title is 3 or fewer characters, use the whole title
        return title.ljust(3, 'x')
    elif ":" in title:
        # If title has a colon, use first letters of words before and after
        parts = title.split(":")
        before = parts[0].strip()
        after = parts[1].strip()
        if before and after:
            # First letter of each word in before part + first letter of first word after
            before_code = ''.join([word[0] for word in before.split() if word])[:2]
            after_code = after.split()[0][0] if after.split() else 'x'
            return (before_code + after_code)[:3]
    
    # Default: First letter of first 3 words or first 3 letters of first word
    words = title.split()
    if len(words) >= 3:
        return ''.join([word[0] for word in words[:3]])
    else:
        # Use first 3 letters of first word
        return words[0][:3]

# Function to generate cinema ID
def generate_cinema_id(city, cinema_name):
    """Generate cinema ID with city code and cinema number"""
    city_code = CITY_CODES.get(city, "xxx")[:3]
    
    # Get cinema type (CGV, XXI, etc.)
    cinema_type = None
    for key in CINEMA_TYPE_CODES:
        if key in cinema_name:
            cinema_type = CINEMA_TYPE_CODES[key]
            break
    
    if not cinema_type:
        cinema_type = "0"  # Unknown cinema type
    
    # Get cinema number based on position in the list for that city
    cinema_list = CINEMA_DATA.get(city, [])
    try:
        cinema_number = str(cinema_list.index(cinema_name) + 1).zfill(2)
    except ValueError:
        cinema_number = "00"  # Unknown cinema
    
    return f"{city_code}{cinema_type}{cinema_number}"

# Function to process theater number
def process_theater(theater_name):
    """Extract theater number from theater name"""
    match = re.search(r'\d+', theater_name)
    if match:
        return match.group()
    return "0"  # Default if no number found

# Function to format date for booking ID
def format_date_for_id(date_str):
    """Format date for booking ID (DDMMYY)"""
    # Try to parse the date
    try:
        # Handle both standard and localized formats
        try:
            date_obj = datetime.strptime(date_str, "%d %B %Y")
        except ValueError:
            # Try another format
            date_obj = datetime.strptime(date_str, "%d %b %Y")
            
        # Format as DDMMYY
        return date_obj.strftime("%d%m%y")
    except Exception as e:
        print(f"Error formatting date: {e}")
        # Return default if parsing fails
        return "000000"

# Function to format time for booking ID
def format_time_for_id(time_str):
    """Format time for booking ID (HHMM)"""
    # Remove colon from time (e.g., "10:30" -> "1030")
    return time_str.replace(":", "")

# Function to format seats for booking ID
def format_seats_for_id(seats):
    """Format seat list for booking ID"""
    if not seats:
        return "NONE"
    
    # Take up to 3 seats for the ID
    seats_for_id = sorted(seats)[:3]
    return ''.join(seats_for_id)

# Main function to generate booking ID
def generate_booking_id(is_presale, username, movie_title, city, cinema, theater, seats, date_str, time_str, is_vip):
    """Generate a unique booking ID based on booking parameters"""
    try:
        # Generate USER ID component
        user_id = generate_user_id(username)
        
        # Generate Film code
        film_code = generate_film_code(movie_title)
        
        # Generate Cinema ID
        cinema_id = generate_cinema_id(city, cinema)
        
        # Get theater number
        theater_num = process_theater(theater)
        
        # Get first seat or default
        first_seat = seats[0].replace(' ', '') if seats else 'XX'
        
        # Format date and time based on booking type
        if not is_presale:
            # For regular bookings, use the format 'DDMM'
            date_code = datetime.strptime(date_str, "%d %B %Y").strftime("%d%m")
            # Time without colon: "10:00" -> "1000"
            time_code = time_str.replace(':', '')
        else:
            # For presale, use special code
            date_code = "0000"
            time_code = "0000"
        
        # Studio type code
        studio_code = "VIP" if is_vip else "REG"
        
        # Create the booking ID with prefix based on booking type
        prefix = "PRE" if is_presale else "OST"
        
        # Format: PRE/OST-(USER ID)-(Film)-(Bioskop ID)-(Theater)-(Kursi)-(Tanggal)-(Waktu tanpa titik)-(VIP/Regular)
        booking_id = f"{prefix}-{user_id}-{film_code}-{cinema_id}-{theater_num}-{first_seat}-{date_code}-{time_code}-{studio_code}"
        
        return booking_id
    except Exception as e:
        print(f"Error generating booking ID: {str(e)}")
        # Fallback to a simple format
        return f"BKG-{int(time.time())}-{username[:3].upper()}"

class SeatButton(QPushButton):
    """Custom button untuk pemilihan kursi"""
    def __init__(self, row, col):
        super().__init__()
        self.row = row
        self.col = col
        self.is_selected = False
        self.is_booked = False  # Untuk kursi yang sudah dipesan
        
        # Set tampilan awal
        self.setFixedSize(40, 40)
        self.setText(f"{chr(65+row)}{col+1}")  # Contoh: A1, B2, dst
        self.setCursor(Qt.PointingHandCursor)
        self.setFont(QFont("Montserrat", 10, QFont.Bold))
        self.update_style()
        
    def update_style(self):
        """Update tampilan button berdasarkan status"""
        base_style = """
            QPushButton {
                color: white;
                border: none;
                border-radius: 5px;
                font-weight: bold;
                font-family: 'Montserrat';
                font-size: 10pt;
                text-align: center;
                padding: 2px;
                margin: 2px;
            }
            QPushButton:hover {
                font-size: 11pt;
                margin: 0px;
            }
        """
        
        if self.is_booked:
            # Kursi sudah dipesan
            self.setStyleSheet(base_style + """
                QPushButton {
                    background-color: #666666;
                    color: white;
                }
                QPushButton:hover {
                    background-color: #666666;
                }
            """)
            self.setEnabled(False)
        elif self.is_selected:
            # Kursi dipilih
            self.setStyleSheet(base_style + """
                QPushButton {
                    background-color: #FFD700;
                    color: black;
                }
                QPushButton:hover {
                    background-color: #F5CB0C;
                }
            """)
            self.setEnabled(True)  # Explicitly enable selected seats
        else:
            # Kursi tersedia
            self.setStyleSheet(base_style + """
                QPushButton {
                    background-color: #28a745;
                    color: white;
                }
                QPushButton:hover {
                    background-color: #218838;
                }
            """)
            self.setEnabled(True)  # Explicitly enable available seats
    
    def toggle_selection(self):
        """Toggle status pemilihan kursi"""
        if not self.is_booked:
            self.is_selected = not self.is_selected
            self.update_style()

class BookingPage(QWidget):
    """Halaman untuk pemesanan tiket bioskop"""
    
    back_to_detail = pyqtSignal()
    booking_confirmed = pyqtSignal(dict)
    payment_processed = pyqtSignal(dict)  # Signal baru untuk menandakan pembayaran berhasil
    
    def __init__(self, user_data=None):
        super().__init__()
        self.user_data = user_data
        self.movie_data = None
        self.is_presale = False  # Default to regular movies
        self.selected_seats = []
        self.booked_seats = []
        self.total_price = 0
        self.seat_buttons = []
        self._time_passed_warned = False  # Flag to prevent multiple warnings
        self.init_ui()
        
    def init_ui(self):
        # Layout utama
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(40, 40, 40, 40)
        main_layout.setSpacing(30)
        
        # Header dengan tombol kembali
        header_layout = QHBoxLayout()
        
        # Tombol kembali
        self.back_button = QPushButton("← Kembali ke Detail Film")
        self.back_button.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #FFFFFF;
                border: none;
                font-weight: bold;
                font-family: 'Montserrat';
                font-size: 14px;
                text-align: left;
                padding: 8px 0;
            }
            QPushButton:hover {
                color: #FFD700;
            }
        """)
        self.back_button.setCursor(Qt.PointingHandCursor)
        self.back_button.clicked.connect(self.on_back_clicked)
        
        # Judul halaman
        title_label = QLabel("Pemesanan Tiket")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("""
            QLabel {
                color: #FFFFFF;
                font-size: 24px;
                font-weight: bold;
                font-family: 'Montserrat';
            }
        """)
        
        header_layout.addWidget(self.back_button)
        header_layout.addStretch()
        header_layout.addWidget(title_label)
        header_layout.addStretch()
        
        main_layout.addLayout(header_layout)
        
        # Scroll Area untuk konten
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setStyleSheet("""
            QScrollArea {
                background-color: transparent;
                border: none;
            }
            QScrollBar:vertical {
                background-color: #2D2D2D;
                width: 12px;
            }
            QScrollBar::handle:vertical {
                background-color: #404040;
                border-radius: 6px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)
        
        # Container untuk konten
        content_container = QWidget()
        content_container.setObjectName("content_container")
        content_container.setStyleSheet("""
            #content_container {
                background-color: #2D2D2D;
                border-radius: 10px;
            }
            QLabel {
                color: #FFFFFF;
                font-family: 'Montserrat';
            }
            QComboBox {
                background-color: #404040;
                color: #FFFFFF;
                border: 1px solid #505050;
                border-radius: 5px;
                padding: 8px;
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
                background-color: #404040;
                color: #FFFFFF;
                selection-background-color: #505050;
                selection-color: #FFFFFF;
            }
        """)
        
        content_layout = QVBoxLayout(content_container)
        content_layout.setContentsMargins(30, 30, 30, 30)
        content_layout.setSpacing(20)
        
        # Film info
        movie_info = QHBoxLayout()
        
        self.poster_label = QLabel()
        self.poster_label.setFixedSize(200, 300)
        self.poster_label.setStyleSheet("background-color: #1E1E1E; border-radius: 5px;")
        movie_info.addWidget(self.poster_label)
        
        movie_details = QVBoxLayout()
        movie_details.setSpacing(10)
        
        self.title_label = QLabel()
        self.title_label.setStyleSheet("font-size: 24px; font-weight: bold;")
        
        self.info_label = QLabel()
        self.info_label.setStyleSheet("color: #CCCCCC;")
        
        movie_details.addWidget(self.title_label)
        movie_details.addWidget(self.info_label)
        movie_details.addStretch()
        
        movie_info.addLayout(movie_details)
        content_layout.addLayout(movie_info)
        
        # Separator
        separator = QFrame()
        separator.setFrameShape(QFrame.HLine)
        separator.setStyleSheet("background-color: #404040;")
        content_layout.addWidget(separator)
        
        # Booking form
        form_layout = QGridLayout()
        form_layout.setVerticalSpacing(15)
        form_layout.setHorizontalSpacing(30)
        
        # Kota
        city_container = QHBoxLayout()
        city_label = QLabel("Kota:")
        city_label.setStyleSheet("font-weight: bold; min-width: 100px;")
        self.city_combo = QComboBox()
        self.city_combo.addItems(list(CINEMA_DATA.keys()))
        self.city_combo.currentTextChanged.connect(self.on_city_changed)
        
        city_container.addWidget(city_label)
        city_container.addWidget(self.city_combo)
        
        # Add city container to the first row of the form layout
        form_layout.addLayout(city_container, 0, 0, 1, 2)
        
        # Bioskop
        cinema_label = QLabel("Bioskop:")
        self.cinema_combo = QComboBox()
        self.cinema_combo.currentTextChanged.connect(self.on_cinema_changed)
        form_layout.addWidget(cinema_label, 1, 0)
        form_layout.addWidget(self.cinema_combo, 1, 1)
        
        # Theater
        theater_label = QLabel("Theater:")
        self.theater_combo = QComboBox()
        self.theater_combo.addItems(THEATER_NUMBERS)
        form_layout.addWidget(theater_label, 2, 0)
        form_layout.addWidget(self.theater_combo, 2, 1)
        
        # Tipe Studio
        studio_label = QLabel("Tipe Studio:")
        self.studio_combo = QComboBox()
        self.studio_combo.addItems(["Regular", "VIP"])
        self.studio_combo.currentTextChanged.connect(self.on_studio_changed)
        form_layout.addWidget(studio_label, 3, 0)
        form_layout.addWidget(self.studio_combo, 3, 1)
        
        content_layout.addLayout(form_layout)
        
        # Separator
        separator2 = QFrame()
        separator2.setFrameShape(QFrame.HLine)
        separator2.setStyleSheet("background-color: #404040;")
        content_layout.addWidget(separator2)
        
        # Layout untuk memilih jadwal dan kursi
        schedule_seat_container = QFrame()
        schedule_seat_container.setStyleSheet("""
            QFrame {
                background-color: #1A1A1A;
                border-radius: 10px;
            }
        """)
        schedule_seat_layout = QVBoxLayout(schedule_seat_container)
        schedule_seat_layout.setContentsMargins(20, 20, 20, 20)
        
        # Label untuk jadwal
        schedule_label = QLabel("Pilih Jadwal")
        schedule_label.setStyleSheet("""
            QLabel {
                color: #FFFFFF;
                font-size: 16px;
                font-weight: bold;
                font-family: 'Montserrat';
            }
        """)
        
        # Container untuk jadwal
        schedule_container = QWidget()
        schedule_layout = QGridLayout(schedule_container)
        schedule_layout.setContentsMargins(0, 10, 0, 10)
        schedule_layout.setHorizontalSpacing(15)
        schedule_layout.setVerticalSpacing(10)
        
        # Dropdown untuk jadwal
        date_label = QLabel("Tanggal:")
        date_label.setStyleSheet("""
            QLabel {
                color: #DDDDDD;
                font-size: 14px;
                font-family: 'Montserrat';
            }
        """)
        
        self.date_combo = QComboBox()
        self.date_combo.setStyleSheet("""
            QComboBox {
                background-color: #333333;
                color: #FFFFFF;
                border: none;
                border-radius: 5px;
                padding: 8px;
                font-size: 14px;
                font-family: 'Montserrat';
            }
            QComboBox:hover {
                background-color: #3A3A3A;
            }
            QComboBox::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: right center;
                width: 20px;
                border-left: none;
            }
        """)
        
        time_label = QLabel("Waktu:")
        time_label.setStyleSheet("""
            QLabel {
                color: #DDDDDD;
                font-size: 14px;
                font-family: 'Montserrat';
            }
        """)
        
        self.time_combo = QComboBox()
        self.time_combo.setStyleSheet("""
            QComboBox {
                background-color: #333333;
                color: #FFFFFF;
                border: none;
                border-radius: 5px;
                padding: 8px;
                font-size: 14px;
                font-family: 'Montserrat';
            }
            QComboBox:hover {
                background-color: #3A3A3A;
            }
            QComboBox::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: right center;
                width: 20px;
                border-left: none;
            }
        """)
        
        # Add standard movie times
        standard_times = ["10:00", "12:30", "15:00", "17:30", "20:00", "22:30"]
        self.time_combo.addItems(standard_times)
        
        # Replace the schedule_combo with date_combo in the layout
        schedule_layout.addWidget(date_label, 0, 0)
        schedule_layout.addWidget(self.date_combo, 0, 1)
        schedule_layout.addWidget(time_label, 1, 0)
        schedule_layout.addWidget(self.time_combo, 1, 1)
        
        schedule_seat_layout.addWidget(schedule_label)
        schedule_seat_layout.addWidget(schedule_container)
        
        # Add the schedule section to the main content layout
        content_layout.addWidget(schedule_seat_container)
        
        # Seat Selection Section
        seat_selection_container = QFrame()
        seat_selection_container.setStyleSheet("""
            QFrame {
                background-color: #1A1A1A;
                border-radius: 10px;
            }
        """)
        seat_section = QVBoxLayout(seat_selection_container)
        seat_section.setContentsMargins(20, 20, 20, 20)
        
        # Screen
        screen_label = QLabel("LAYAR")
        screen_label.setAlignment(Qt.AlignCenter)
        screen_label.setStyleSheet("""
            QLabel {
                background-color: #404040;
                color: #FFFFFF;
                padding: 10px;
                border-radius: 5px;
                font-weight: bold;
            }
        """)
        seat_section.addWidget(screen_label)
        seat_section.addSpacing(30)
        
        # Seat Grid
        self.seat_grid = QGridLayout()
        self.seat_grid.setSpacing(5)
        
        # Create 10x10 seat grid
        self.seat_buttons = []
        for row in range(10):
            row_buttons = []
            for col in range(10):
                seat = SeatButton(row, col)
                seat.clicked.connect(self.on_seat_clicked)
                self.seat_grid.addWidget(seat, row, col)
                row_buttons.append(seat)
            self.seat_buttons.append(row_buttons)
        
        seat_section.addLayout(self.seat_grid)
        seat_section.addSpacing(20)
        
        # Legend
        legend_layout = QHBoxLayout()
        legend_layout.setSpacing(20)
        
        # Available
        available_layout = QHBoxLayout()
        available_box = QLabel("A1")
        available_box.setFixedSize(30, 30)
        available_box.setAlignment(Qt.AlignCenter)
        available_box.setStyleSheet("""
            QLabel {
                background-color: #28a745;
                color: white;
                border-radius: 3px;
                font-family: 'Montserrat';
                font-weight: bold;
                font-size: 10pt;
            }
        """)
        available_text = QLabel("Tersedia")
        available_text.setStyleSheet("color: #FFFFFF; font-family: 'Montserrat';")
        available_layout.addWidget(available_box)
        available_layout.addWidget(available_text)
        
        # Selected
        selected_layout = QHBoxLayout()
        selected_box = QLabel("B2")
        selected_box.setFixedSize(30, 30)
        selected_box.setAlignment(Qt.AlignCenter)
        selected_box.setStyleSheet("""
            QLabel {
                background-color: #FFD700;
                color: black;
                border-radius: 3px;
                font-family: 'Montserrat';
                font-weight: bold;
                font-size: 10pt;
            }
        """)
        selected_text = QLabel("Dipilih")
        selected_text.setStyleSheet("color: #FFFFFF; font-family: 'Montserrat';")
        selected_layout.addWidget(selected_box)
        selected_layout.addWidget(selected_text)
        
        # Booked
        booked_layout = QHBoxLayout()
        booked_box = QLabel("C3")
        booked_box.setFixedSize(30, 30)
        booked_box.setAlignment(Qt.AlignCenter)
        booked_box.setStyleSheet("""
            QLabel {
                background-color: #666666;
                color: white;
                border-radius: 3px;
                font-family: 'Montserrat';
                font-weight: bold;
                font-size: 10pt;
            }
        """)
        booked_text = QLabel("Terpesan")
        booked_text.setStyleSheet("color: #FFFFFF; font-family: 'Montserrat';")
        booked_layout.addWidget(booked_box)
        booked_layout.addWidget(booked_text)
        
        legend_layout.addLayout(available_layout)
        legend_layout.addLayout(selected_layout)
        legend_layout.addLayout(booked_layout)
        legend_layout.addStretch()
        
        seat_section.addLayout(legend_layout)
        
        # Add seat selection container to content layout
        content_layout.addWidget(seat_selection_container)
        
        # Separator
        separator3 = QFrame()
        separator3.setFrameShape(QFrame.HLine)
        separator3.setStyleSheet("background-color: #404040;")
        content_layout.addWidget(separator3)
        
        # Booking Summary
        summary_layout = QVBoxLayout()
        
        summary_title = QLabel("Ringkasan Pemesanan")
        summary_title.setStyleSheet("""
            QLabel {
                color: #FFFFFF;
                font-size: 18px;
                font-weight: bold;
                margin-bottom: 10px;
            }
        """)
        summary_layout.addWidget(summary_title)
        
        # Selected Seats
        seats_layout = QHBoxLayout()
        seats_label = QLabel("Kursi Dipilih:")
        self.selected_seats_label = QLabel("Belum ada kursi dipilih")
        self.selected_seats_label.setStyleSheet("color: #CCCCCC;")
        seats_layout.addWidget(seats_label)
        seats_layout.addWidget(self.selected_seats_label)
        seats_layout.addStretch()
        summary_layout.addLayout(seats_layout)
        
        # Number of Tickets
        tickets_layout = QHBoxLayout()
        tickets_label = QLabel("Jumlah Tiket:")
        self.tickets_count_label = QLabel("0")
        self.tickets_count_label.setStyleSheet("color: #CCCCCC;")
        tickets_layout.addWidget(tickets_label)
        tickets_layout.addWidget(self.tickets_count_label)
        tickets_layout.addStretch()
        summary_layout.addLayout(tickets_layout)
        
        # Total Price
        price_layout = QHBoxLayout()
        price_label = QLabel("Total Harga:")
        self.total_price_label = QLabel("Rp 0")
        self.total_price_label.setStyleSheet("""
            QLabel {
                color: #FFD700;
                font-weight: bold;
                font-size: 18px;
            }
        """)
        price_layout.addWidget(price_label)
        price_layout.addWidget(self.total_price_label)
        price_layout.addStretch()
        summary_layout.addLayout(price_layout)
        
        content_layout.addLayout(summary_layout)
        
        # Tombol konfirmasi
        self.confirm_button = QPushButton("Konfirmasi Pesanan")
        self.confirm_button.setCursor(Qt.PointingHandCursor)
        self.confirm_button.setEnabled(False)
        self.confirm_button.setStyleSheet("""
            QPushButton {
                background-color: #FFD700;
                color: #000000;
                border: none;
                border-radius: 5px;
                padding: 12px;
                font-weight: bold;
                font-family: 'Montserrat';
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #F5CB0C;
            }
            QPushButton:pressed {
                background-color: #E6C000;
            }
            QPushButton:disabled {
                background-color: #666666;
                color: #CCCCCC;
            }
        """)
        self.confirm_button.clicked.connect(self.on_confirm_clicked)
        
        # Create a row layout for buttons
        button_row = QHBoxLayout()
        
        # Add clear selection button
        self.clear_button = QPushButton("Hapus Pilihan")
        self.clear_button.setCursor(Qt.PointingHandCursor)
        self.clear_button.setStyleSheet("""
            QPushButton {
                background-color: #404040;
                color: #FFFFFF;
                border: none;
                border-radius: 5px;
                padding: 12px;
                font-weight: bold;
                font-family: 'Montserrat';
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #4A4A4A;
            }
            QPushButton:pressed {
                background-color: #353535;
            }
        """)
        self.clear_button.clicked.connect(self.clear_selection)
        
        # Add buttons to the row
        button_row.addWidget(self.clear_button)
        button_row.addWidget(self.confirm_button)
        
        content_layout.addLayout(button_row)
        
        # Set scroll area content
        scroll_area.setWidget(content_container)
        main_layout.addWidget(scroll_area)
        
        # Set window background
        self.setStyleSheet("background-color: #1E1E1E;")
        
    def setup_for_movie(self, movie_data):
        """Setup halaman booking untuk film tertentu"""
        self.movie_data = movie_data
        
        # Reset selected seats when loading a movie
        self.selected_seats = []
        
        # Check if this is a pre-sale movie
        movie_title = movie_data.get("title", "").lower()
        presale_movies = ["avenger", "avengers", "spider-man", "spiderman", "batman", "joker", "the inception", "inception"]
        self.is_presale = any(title in movie_title for title in presale_movies)
        
        # Set poster
        poster_path = movie_data.get("poster_path")
        if poster_path and os.path.exists(poster_path):
            pixmap = QPixmap(poster_path)
            self.poster_label.setPixmap(pixmap.scaled(
                self.poster_label.width(),
                self.poster_label.height(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            ))
        
        # Set informasi film
        self.title_label.setText(movie_data["title"])
        self.info_label.setText(f"{movie_data['genre']} • {movie_data['duration']} menit")
        
        # Clear date combo box
        self.date_combo.clear()
        
        if self.is_presale:
            # Pre-sale movies use future dates (2026)
            presale_schedules = {
                "avenger": ["15 Januari 2026", "20 Januari 2026", "25 Januari 2026"],
                "spiderman": ["12 Februari 2026", "14 Februari 2026", "20 Februari 2026"],
                "batman": ["5 Maret 2026", "10 Maret 2026", "15 Maret 2026"],
                "joker": ["3 April 2026", "8 April 2026", "12 April 2026"],
                "inception": ["7 Mei 2026", "12 Mei 2026", "17 Mei 2026"]
            }
            
            # Find matching presale dates
            selected_dates = None
            for key, dates in presale_schedules.items():
                if key in movie_title:
                    selected_dates = dates
                    break
            
            # If no match found, use the avenger dates as default
            if not selected_dates:
                selected_dates = presale_schedules["avenger"]
                
            # Add the dates to combo box
            self.date_combo.addItems(selected_dates)
            self.date_combo.setEnabled(True)
            self.date_combo.setStyleSheet("""
                QComboBox {
                    background-color: #333333;
                    color: #FFFFFF;
                    border: none;
                    border-radius: 5px;
                    padding: 8px;
                    font-size: 14px;
                    font-family: 'Montserrat';
                }
                QComboBox:hover {
                    background-color: #3A3A3A;
                }
                QComboBox::drop-down {
                    subcontrol-origin: padding;
                    subcontrol-position: right center;
                    width: 20px;
                    border-left: none;
                }
            """)
        else:
            # Regular movies use current date only
            today = datetime.now()
            formatted_date = today.strftime("%d %B %Y")  # Today's date
            
            # Set current date and disable dropdown
            self.date_combo.addItem(formatted_date)
            self.date_combo.setEnabled(False)
            self.date_combo.setStyleSheet("""
                QComboBox {
                    background-color: #252525;
                    color: #FFFFFF;
                    border: none;
                    border-radius: 5px;
                    padding: 8px;
                    font-size: 14px;
                    font-family: 'Montserrat';
                }
                QComboBox::drop-down {
                    width: 0px;
                    border-left: none;
                }
            """)
        
        # Update cinema list based on selected city
        self.on_city_changed(self.city_combo.currentText())
        
        # Connect signals for seat availability updates
        self.date_combo.currentTextChanged.connect(self.update_seat_availability)
        self.time_combo.currentTextChanged.connect(self.update_seat_availability)
        self.cinema_combo.currentTextChanged.connect(self.update_seat_availability)
        self.theater_combo.currentTextChanged.connect(self.update_seat_availability)
        
    def on_city_changed(self, city):
        """Handler when city is changed"""
        self.cinema_combo.clear()
        
        # Use the CINEMA_DATA dictionary defined at the top of the file
        cinemas = CINEMA_DATA.get(city, [])
        
        if not cinemas:
            print(f"Warning: No cinemas found for city {city}")
        
        self.cinema_combo.addItems(cinemas)
        
        # If cinemas are available, trigger cinema changed to update theaters
        if cinemas and self.cinema_combo.count() > 0:
            self.on_cinema_changed(self.cinema_combo.currentText())
    
    def on_cinema_changed(self, cinema):
        """Handler when cinema is changed"""
        self.theater_combo.clear()
        theaters = [f"Theater {i}" for i in range(1, 6)]
        self.theater_combo.addItems(theaters)
        
        # Update seat availability after theater change
        self.update_seat_availability()
    
    def update_seat_availability(self):
        """Update the seat availability based on current selections"""
        # Only proceed if we have all necessary data
        if not self.movie_data:
            return
            
        movie_title = self.movie_data["title"]
        cinema = self.cinema_combo.currentText()
        theater = self.theater_combo.currentText()
        show_date = self.date_combo.currentText()
        show_time = self.time_combo.currentText()
        
        # Skip if any selection is empty
        if not all([movie_title, cinema, theater, show_date, show_time]):
            return
            
        # Check if the SPECIFIC show time has passed (for non-presale movies)
        # This fixes the issue where all showtimes were being disabled if one had passed
        if not self.is_presale:
            try:
                # Parse current date and selected time
                current_datetime = datetime.now()
                selected_date = datetime.strptime(show_date, "%d %B %Y")
                hour, minute = map(int, show_time.split(':'))
                selected_datetime = selected_date.replace(hour=hour, minute=minute)
                
                # Only disable this specific showtime if it has passed
                if selected_datetime < current_datetime:
                    # Mark all seats as booked if the showtime has passed
                    self.booked_seats = [f"{chr(65+row)}{col+1}" for row in range(10) for col in range(10)]
                    self.refresh_seat_grid()
                    
                    # Optionally show a message that this showtime has passed
                    if not hasattr(self, '_time_passed_warned') or not self._time_passed_warned:
                        self._time_passed_warned = True
                        QTimer.singleShot(100, lambda: self.show_time_passed_warning())
                    return
                else:
                    # Reset time passed warning flag when viewing future showtimes
                    self._time_passed_warned = False
            except Exception as e:
                print(f"Error validating show time: {str(e)}")
                # Continue even if validation fails
        
        print(f"Checking seat availability for: {movie_title}, {cinema}, {theater}, {show_date}, {show_time}")
        
        # Get booked seats from database
        self.booked_seats = BookingModel.check_seat_availability(
            movie_title, cinema, theater, show_date, show_time
        )
        
        print(f"Booked seats: {self.booked_seats}")
        
        # Remove any booked seats from selected seats to avoid showing them as selected
        self.selected_seats = [seat for seat in self.selected_seats if seat not in self.booked_seats]
        
        # Update seat buttons
        self.refresh_seat_grid()
    
    def refresh_seat_grid(self):
        """Refresh the seat grid based on booked and selected seats"""
        for row in range(10):
            for col in range(10):
                button = self.seat_buttons[row][col]
                seat_id = f"{chr(65+row)}{col+1}"
                
                # Check if this seat is booked
                if seat_id in self.booked_seats:
                    button.is_booked = True
                    button.is_selected = False  # Ensure booked seats are never shown as selected
                    button.setEnabled(False)  # Explicitly disable booked seats
                else:
                    button.is_booked = False
                    # Only preserve selection state for unbooked seats
                    button.is_selected = seat_id in self.selected_seats
                    button.setEnabled(True)  # Explicitly enable available seats
                
                # Update button appearance
                button.update_style()
    
    def on_seat_clicked(self):
        """Handler when a seat is clicked"""
        button = self.sender()
        if not button.is_booked:  # Only allow selection if seat is not booked
            button.toggle_selection()
            self.update_booking_summary()
    
    def update_booking_summary(self):
        """Update booking summary information"""
        self.selected_seats = []  # Reset selected seats
        for row in range(10):
            for col in range(10):
                button = self.seat_buttons[row][col]
                if button.is_selected:
                    self.selected_seats.append(f"{chr(65+row)}{col+1}")
        
        # Update selected seats label
        if self.selected_seats:
            self.selected_seats_label.setText(", ".join(sorted(self.selected_seats)))
            self.tickets_count_label.setText(str(len(self.selected_seats)))
            
            # Calculate total price
            base_price = self.movie_data.get("price", 0)
            vip_additional = 50000 if self.studio_combo.currentText() == "VIP" else 0
            self.total_price = (base_price + vip_additional) * len(self.selected_seats)
            self.total_price_label.setText(f"Rp {self.total_price:,}".replace(',', '.'))
            
            # Enable confirm button
            self.confirm_button.setEnabled(True)
        else:
            self.selected_seats_label.setText("Belum ada kursi dipilih")
            self.tickets_count_label.setText("0")
            self.total_price_label.setText("Rp 0")
            self.total_price = 0
            self.confirm_button.setEnabled(False)
    
    def on_studio_changed(self, studio_type):
        """Handler when studio type is changed"""
        self.update_booking_summary()
        
    def on_confirm_clicked(self):
        """Handler untuk konfirmasi pemesanan"""
        if not self.selected_seats:
            msg = QMessageBox(self)
            setup_message_box(msg, 
                            "Peringatan", 
                            "Silakan pilih kursi terlebih dahulu!", 
                            icon=QMessageBox.Warning)
            msg.exec_()
            return
        
        # Validate that the selected showtime hasn't passed
        show_date = self.date_combo.currentText()
        show_time = self.time_combo.currentText()
        
        # Parse the show date and time
        try:
            # Convert show date and time to datetime object
            date_format = "%d %B %Y" if not self.is_presale else "%B %Y"
            parsed_date = datetime.strptime(show_date, date_format)
            
            # For non-presale, check if the datetime has passed
            if not self.is_presale:
                # Parse time (format: "10:00")
                hour, minute = map(int, show_time.split(':'))
                show_datetime = parsed_date.replace(hour=hour, minute=minute)
                
                # Compare with current datetime
                current_datetime = datetime.now()
                if show_datetime < current_datetime:
                    expired_msg = QMessageBox(self)
                    setup_message_box(expired_msg,
                                    "Jadwal Tidak Tersedia",
                                    "Waktu pemutaran film ini telah berlalu.",
                                    "Silakan pilih jadwal lain yang tersedia.",
                                    QMessageBox.Warning)
                    expired_msg.exec_()
                    return
        except Exception as e:
            print(f"Error validating showtime: {str(e)}")
            # Continue even if validation fails to avoid blocking users
        
        # Double-check if any selected seats are already booked
        movie_title = self.movie_data["title"]
        cinema = self.cinema_combo.currentText()
        theater = self.theater_combo.currentText()
        show_date = self.date_combo.currentText()
        show_time = self.time_combo.currentText()
        
        # Get latest booked seats
        latest_booked = BookingModel.check_seat_availability(
            movie_title, cinema, theater, show_date, show_time
        )
        
        # Check if any of our selected seats are now booked
        conflict_seats = [seat for seat in self.selected_seats if seat in latest_booked]
        if conflict_seats:
            conflict_msg = QMessageBox(self)
            setup_message_box(conflict_msg,
                            "Kursi Sudah Dipesan",
                            f"Maaf, kursi {', '.join(conflict_seats)} baru saja dipesan oleh orang lain.",
                            "Silakan pilih kursi lain.",
                            QMessageBox.Warning)
            conflict_msg.exec_()
            
            # Update seat availability to reflect latest changes
            self.booked_seats = latest_booked
            self.refresh_seat_grid()
            self.update_booking_summary()
            return
            
        # Get current user balance
        current_saldo = self.user_data.get('saldo', 0)
        
        if current_saldo < self.total_price:
            msg = QMessageBox(self)
            setup_message_box(msg,
                            "Saldo Tidak Mencukupi",
                            f"Saldo Anda (Rp {current_saldo:,}) tidak mencukupi untuk pembelian ini (Rp {self.total_price:,})".replace(',', '.'),
                            "Silakan top up saldo Anda terlebih dahulu.",
                            QMessageBox.Warning)
            msg.exec_()
            return
        
        # Generate booking ID
        is_vip = self.studio_combo.currentText() == "VIP"
        city = self.city_combo.currentText()
        cinema = self.cinema_combo.currentText()
        theater = self.theater_combo.currentText()
        date_str = self.date_combo.currentText()
        time_str = self.time_combo.currentText()
        
        booking_id = generate_booking_id(
            self.is_presale,
            self.user_data['username'],
            self.movie_data["title"],
            city,
            cinema,
            theater,
            self.selected_seats,
            date_str,
            time_str,
            is_vip
        )
        
        # Generate transaction ID (timestamp + random 4 digits)
        import random
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        random_digits = ''.join([str(random.randint(0, 9)) for _ in range(4)])
        transaction_id = f"TRX{timestamp}{random_digits}"
            
        # Konfirmasi pembelian
        booking_type = "Pre-Sale" if self.is_presale else "On-Site"
        confirm_msg = QMessageBox(self)
        studio_info = f" di Studio {self.studio_combo.currentText()}" if self.studio_combo.currentText() else ""
        seats_text = ", ".join(self.selected_seats)
        
        confirm_msg_text = (
            f"Detail Pemesanan:\n"
            f"Film: {self.movie_data['title']}\n"
            f"Bioskop: {self.cinema_combo.currentText()}\n"
            f"Theater: {self.theater_combo.currentText()}{studio_info}\n"
            f"Tanggal: {self.date_combo.currentText()}\n"
            f"Waktu: {self.time_combo.currentText()}\n"
            f"Kursi: {seats_text}\n"
            f"Tipe Pemesanan: {booking_type}\n"
            f"Total: Rp {self.total_price:,}".replace(',', '.')
        )
        
        setup_message_box(confirm_msg,
                         "Konfirmasi Pembelian",
                         f"Anda akan membeli {len(self.selected_seats)} tiket {booking_type}",
                         confirm_msg_text,
                         QMessageBox.Question)
        confirm_msg.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
        confirm_msg.setDefaultButton(QMessageBox.No)
        
        if confirm_msg.exec_() == QMessageBox.Yes:
            # Process payment
            success, message, new_saldo = UserModel.update_saldo(
                self.user_data['username'],
                -self.total_price
            )
            
            if success:
                # Update user data
                self.user_data['saldo'] = new_saldo
                
                # Prepare ticket data
                ticket_data = {
                    "booking_id": booking_id,
                    "transaction_id": transaction_id,
                    "movie_title": self.movie_data["title"],
                    "cinema": self.cinema_combo.currentText(),
                    "theater": self.theater_combo.currentText(),
                    "studio_type": self.studio_combo.currentText(),
                    "seats": self.selected_seats,
                    "total_price": self.total_price,
                    "show_date": self.date_combo.currentText(),
                    "show_time": self.time_combo.currentText(),
                    "city": self.city_combo.currentText(),
                    "is_presale": self.is_presale,
                    "username": self.user_data['username'],
                    "status": "Sukses",
                    "timestamp": QDateTime.currentDateTime().toString("dd/MM/yyyy HH:mm")
                }
                
                # Save booking to database
                booking_success, booking_message = BookingModel.save_booking(ticket_data)
                
                if not booking_success:
                    # If booking fails, refund the payment
                    refund_success, refund_message, refund_saldo = UserModel.update_saldo(
                        self.user_data['username'],
                        self.total_price  # Refund the amount
                    )
                    
                    # Show error message
                    error_msg = QMessageBox(self)
                    setup_message_box(error_msg,
                                    "Pemesanan Gagal",
                                    "Terjadi kesalahan saat menyimpan pemesanan Anda.",
                                    f"{booking_message}\nSaldo Anda telah dikembalikan.",
                                    QMessageBox.Critical)
                    error_msg.exec_()
                    
                    # Update user data with refunded saldo
                    if refund_success:
                        self.user_data['saldo'] = refund_saldo
                        
                    # Update seat availability
                    self.update_seat_availability()
                    return
                
                # Show success message
                success_msg = QMessageBox(self)
                setup_message_box(success_msg,
                                "Pembelian Berhasil",
                                "Tiket berhasil dipesan!",
                                "E-Ticket Anda telah dibuat dan dapat diakses di halaman History.\nAnda juga akan melihat e-ticket Anda segera setelah ini.",
                                QMessageBox.Information)
                success_msg.exec_()
                
                # Emit booking confirmed signal for e-ticket
                self.booking_confirmed.emit(ticket_data)
                
                # Clear any existing ticket processed flag
                if hasattr(self, '_ticket_processed'):
                    delattr(self, '_ticket_processed')
                
                # Emit payment processed signal for history and balance update
                self.payment_processed.emit({
                    "new_saldo": new_saldo,
                    "ticket_data": ticket_data
                })
                
                # Go back to movie detail
                self.back_to_detail.emit()
            else:
                # Show error message
                error_msg = QMessageBox(self)
                setup_message_box(error_msg,
                                "Pembelian Gagal",
                                "Terjadi kesalahan saat memproses pembayaran.",
                                message,
                                QMessageBox.Critical)
                error_msg.exec_()
    
    def on_back_clicked(self):
        """Handler ketika tombol kembali diklik"""
        self.back_to_detail.emit()
    
    def find_poster_for_film(self, title):
        """Mencari poster film berdasarkan judul"""
        # Path ke folder assets
        assets_folder = 'assets'
        
        # Normalisasi judul untuk pencarian file
        normalized_title = title.lower().replace(' ', '_').replace(':', '').replace('-', '_')
        
        # Cek semua file di folder assets
        for filename in os.listdir(assets_folder):
            # Jika nama file mengandung judul film
            file_lower = filename.lower()
            if normalized_title in file_lower or title.lower().replace(' ', '') in file_lower:
                return os.path.join(assets_folder, filename)
        
        # Jika tidak menemukan kecocokan persis, coba dengan sebagian judul
        for filename in os.listdir(assets_folder):
            file_lower = filename.lower()
            words = title.lower().split()
            for word in words:
                if len(word) > 3 and word in file_lower:  # Cari kata dengan panjang >3 karakter
                    return os.path.join(assets_folder, filename)
        
        # Default placeholder
        return "no_poster.jpg"

    def show_time_passed_warning(self):
        """Show a warning that the selected showtime has passed"""
        warning_msg = QMessageBox(self)
        setup_message_box(warning_msg,
                        "Waktu Telah Berlalu",
                        "Jadwal film yang Anda pilih telah berlalu.",
                        "Silakan pilih waktu lain yang tersedia.",
                        QMessageBox.Warning)
        warning_msg.exec_()

    def save_booking(self):
        """Save booking to database and complete transaction"""
        # Check if seats are selected
        if not self.selected_seats:
            QMessageBox.warning(self, "Peringatan", "Silakan pilih kursi terlebih dahulu!")
            return False
        
        # Get current user
        if not self.user_data or 'username' not in self.user_data:
            QMessageBox.warning(self, "Peringatan", "Silakan login terlebih dahulu untuk melakukan pemesanan!")
            return False
        
        # Validate that the selected showtime hasn't passed
        show_date = self.date_combo.currentText()
        show_time = self.time_combo.currentText()
        
        # Parse the show date and time
        try:
            # Convert show date and time to datetime object
            date_format = "%d %B %Y" if not self.is_presale else "%B %Y"
            parsed_date = datetime.strptime(show_date, date_format)
            
            # For non-presale, check if the datetime has passed
            if not self.is_presale:
                # Parse time (format: "10:00")
                hour, minute = map(int, show_time.split(':'))
                show_datetime = parsed_date.replace(hour=hour, minute=minute)
                
                # Compare with current datetime
                current_datetime = datetime.now()
                if show_datetime < current_datetime:
                    QMessageBox.warning(self, "Jadwal Tidak Tersedia", 
                                       "Waktu pemutaran film ini telah berlalu.\nSilakan pilih jadwal lain yang tersedia.")
                    return False
        except Exception as e:
            print(f"Error validating showtime: {str(e)}")
        
        # Create a more readable transaction ID
        formatted_date = datetime.now().strftime("%Y%m%d")
        formatted_time = datetime.now().strftime("%H%M")
        seats_short = ''.join([seat.replace(' ', '') for seat in sorted(self.selected_seats)[:2]])
        cinema_code = ''.join([c[0] for c in self.cinema_combo.currentText().split() if c])[:3].upper()
        transaction_id = f"CIN-{cinema_code}-{formatted_date}-{formatted_time}-{seats_short}"
        
        # Calculate final price
        seat_price = self.movie_data.get("price", 50000)
        vip_additional = 50000 if self.studio_combo.currentText() == "VIP" else 0
        final_price = (seat_price + vip_additional) * len(self.selected_seats)
        
        # Build QR code data
        qr_data = {
            "transaction_id": transaction_id,
            "movie": self.movie_data["title"],
            "cinema": self.cinema_combo.currentText(),
            "theater": self.theater_combo.currentText(),
            "date": show_date,
            "time": show_time,
            "seats": sorted(self.selected_seats),
            "price": final_price,
            "username": self.user_data['username'],
            "booking_type": "Pre-Sale" if self.is_presale else "Regular",
            "timestamp": datetime.now().isoformat()
        }
        
        # Process payment
        if not self.process_payment(final_price):
            QMessageBox.critical(self, "Pembayaran Gagal", "Terjadi kesalahan saat memproses pembayaran.")
            return False
        
        # Prepare booking data for database
        is_vip = self.studio_combo.currentText() == "VIP"
        city = self.city_combo.currentText()
        cinema = self.cinema_combo.currentText()
        theater = self.theater_combo.currentText()
        date_str = show_date
        time_str = show_time
        
        # Generate booking ID for database
        booking_id = generate_booking_id(
            self.is_presale,
            self.user_data['username'],
            self.movie_data["title"],
            city,
            cinema,
            theater,
            self.selected_seats,
            date_str,
            time_str,
            is_vip
        )
        
        # Prepare data for database
        booking_data = {
            'booking_id': booking_id,
            'transaction_id': transaction_id,
            'movie_title': self.movie_data["title"],
            'cinema': cinema,
            'theater': theater,
            'studio_type': self.studio_combo.currentText(),
            'show_date': date_str,
            'show_time': time_str,
            'seats': self.selected_seats,
            'username': self.user_data['username'],
            'is_presale': self.is_presale,
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'price': final_price
        }
        
        # Save to database
        try:
            success, message = BookingModel.save_booking(booking_data)
            
            if success:
                # Update user's balance
                UserModel.update_balance(self.user_data['username'], -final_price)
                
                # Show success message
                success_msg = QMessageBox(self)
                setup_message_box(success_msg,
                                "Pemesanan Berhasil",
                                f"Pemesanan tiket berhasil!\n\n"
                                f"Film: {self.movie_data['title']}\n"
                                f"Bioskop: {cinema}\n"
                                f"Studio: {theater} ({self.studio_combo.currentText()})\n"
                                f"Tanggal: {date_str}\n"
                                f"Waktu: {time_str}\n"
                                f"Kursi: {', '.join(sorted(self.selected_seats))}\n"
                                f"Total Harga: Rp {final_price:,}".replace(',', '.'),
                                QMessageBox.Information)
                success_msg.exec_()
                
                # Generate e-ticket
                self.generate_eticket(booking_data)
                
                # Clear selected seats
                self.clear_selection()
                
                return True
            else:
                # Refund the payment
                self.refund_user(final_price)
                
                # Show error message
                QMessageBox.critical(self, "Gagal Menyimpan", f"Pemesanan gagal: {message}")
                return False
        except Exception as e:
            # Refund the payment
            self.refund_user(final_price)
            
            QMessageBox.critical(self, "Error", f"Terjadi kesalahan: {str(e)}")
            return False

    def process_payment(self, amount):
        """Process payment for the booking"""
        try:
            # In a real application, this would integrate with a payment gateway
            # For demo purposes, we'll simulate a successful payment
            print(f"Processing payment of Rp {amount:,}")
            
            # Show a payment simulation dialog
            payment_dialog = QMessageBox(self)
            payment_dialog.setWindowTitle("Proses Pembayaran")
            payment_dialog.setText(f"Memproses pembayaran sebesar Rp {amount:,}".replace(',', '.'))
            payment_dialog.setIcon(QMessageBox.Information)
            payment_dialog.setStandardButtons(QMessageBox.NoButton)
            payment_dialog.show()
            
            # Simulate payment processing delay
            QApplication.processEvents()
            time.sleep(1.5)
            
            # Close the dialog
            payment_dialog.close()
            
            # Return success
            return True
        except Exception as e:
            print(f"Payment processing error: {str(e)}")
            return False

    def refund_user(self, amount):
        """Refund a payment if booking fails"""
        try:
            # In a real application, this would integrate with a payment gateway
            # For demo purposes, we'll just log the refund
            print(f"Refunding payment of Rp {amount:,}")
            return True
        except Exception as e:
            print(f"Refund processing error: {str(e)}")
            return False

    def generate_eticket(self, ticket_data):
        """Generate an e-ticket with QR code based on booking data"""
        try:
            # Create QR code with booking information
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=4,
            )
            
            # Add booking details to QR code
            qr_data = (
                f"CINEMATIX E-TICKET\n"
                f"BOOKING ID: {ticket_data['booking_id']}\n"
                f"TRANSACTION ID: {ticket_data['transaction_id']}\n"
                f"MOVIE: {ticket_data['movie_title']}\n"
                f"DATE: {ticket_data['show_date']}\n"
                f"TIME: {ticket_data['show_time']}\n"
                f"CINEMA: {ticket_data['cinema']}\n"
                f"THEATER: {ticket_data['theater']}\n"
                f"STUDIO TYPE: {ticket_data['studio_type']}\n"
                f"SEATS: {', '.join(ticket_data['seats'])}\n"
                f"TOTAL: Rp {ticket_data['total_price']:,}".replace(',', '.')+"\n"
                f"BOOKING TYPE: {'Pre-Sale' if ticket_data['is_presale'] else 'Regular'}\n"
                f"USERNAME: {ticket_data['username']}\n"
                f"TIMESTAMP: {ticket_data['timestamp']}"
            )
            qr.add_data(qr_data)
            qr.make(fit=True)
            
            # Create QR code image
            img = qr.make_image(fill_color="black", back_color="white")
            
            # Convert image to bytes for saving
            buffer = BytesIO()
            img.save(buffer)
            
            # Add QR code image to ticket data
            ticket_data['qr_code'] = buffer.getvalue()
            
            # Save to user's tickets
            user_tickets = self.user_data.get('tickets', [])
            user_tickets.append(ticket_data)
            self.user_data['tickets'] = user_tickets
            
            return True, "E-ticket generated successfully"
        except Exception as e:
            print(f"Error generating e-ticket: {str(e)}")
            return False, f"Failed to generate e-ticket: {str(e)}"
    
    def clear_selection(self):
        """Clear all selected seats and reset display"""
        # Reset all selected seats
        for row in range(10):
            for col in range(10):
                button = self.seat_buttons[row][col]
                if button.is_selected:
                    button.is_selected = False
                    button.update_style()
        
        # Clear selected seats list
        self.selected_seats = []
        
        # Update booking summary
        self.update_booking_summary()
        
        # Disable confirm button
        self.confirm_button.setEnabled(False)
        
    def reset_selections(self):
        """Reset all selections to default values"""
        # Reset dropdown selections
        self.city_combo.setCurrentIndex(0)  # Reset to first city
        self.studio_combo.setCurrentIndex(0)  # Reset to first studio type
        
        # Clear seat selections
        self.clear_selection()
        
        # Update the booking summary
        self.update_booking_summary()
        
        # Refresh the UI
        if self.movie_data:
            self.setup_for_movie(self.movie_data) 