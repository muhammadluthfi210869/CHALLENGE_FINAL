from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                          QPushButton, QFrame, QScrollArea, QSizePolicy, QGridLayout, QMessageBox, QFileDialog, QDialog)
from PyQt5.QtGui import QFont, QPixmap, QIcon, QPainter, QColor, QPen, QBrush
from PyQt5.QtCore import Qt, pyqtSignal, QSize, QRect, QRectF, QDate, QDateTime, QTimer
import os
import json
import qrcode
from PIL import Image, ImageDraw, ImageFont, ImageQt
import io
import uuid
import tempfile
import shutil
import traceback
import time
from datetime import datetime
import random

from models import UserModel
from helper import find_poster_for_film

class TicketPage(QWidget):
    """Halaman untuk menampilkan e-ticket"""
    
    back_to_movies = pyqtSignal()
    show_history = pyqtSignal()  # Signal baru untuk menampilkan history
    
    def __init__(self, user_data=None):
        super().__init__()
        self.user_data = user_data
        self.booking_data = None
        self.ticket_image_path = None
        self.init_ui()
        
    def init_ui(self):
        # Layout utama
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(40, 40, 40, 40)
        main_layout.setSpacing(30)
        
        # Header dengan tombol kembali
        header_layout = QHBoxLayout()
        
        # Tombol kembali
        back_button = QPushButton("← Kembali ke Daftar Film")
        back_button.setStyleSheet("""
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
        back_button.setCursor(Qt.PointingHandCursor)
        back_button.clicked.connect(self.back_to_movies.emit)
        
        # Judul halaman
        title_label = QLabel("E-Ticket")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("""
            QLabel {
                color: #FFFFFF;
                font-size: 24px;
                font-weight: bold;
                font-family: 'Montserrat';
            }
        """)
        
        header_layout.addWidget(back_button)
        header_layout.addStretch()
        header_layout.addWidget(title_label)
        header_layout.addStretch()
        
        main_layout.addLayout(header_layout)
        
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
        """)
        
        content_layout = QVBoxLayout(content_container)
        content_layout.setContentsMargins(30, 30, 30, 30)
        content_layout.setSpacing(20)
        
        # E-ticket preview
        self.ticket_preview = QLabel()
        self.ticket_preview.setAlignment(Qt.AlignCenter)
        self.ticket_preview.setMinimumSize(400, 600)
        self.ticket_preview.setStyleSheet("""
            QLabel {
                background-color: #1E1E1E;
                border-radius: 10px;
            }
        """)
        content_layout.addWidget(self.ticket_preview)
        
        # Buttons container
        buttons_container = QWidget()
        buttons_layout = QHBoxLayout(buttons_container)
        buttons_layout.setContentsMargins(0, 10, 0, 0)
        buttons_layout.setSpacing(15)
        
        # Download button
        download_button = QPushButton("Download E-Ticket")
        download_button.setCursor(Qt.PointingHandCursor)
        download_button.setStyleSheet("""
            QPushButton {
                background-color: #FFD700;
                color: #000000;
                border: none;
                border-radius: 5px;
                padding: 12px;
                font-weight: bold;
                font-family: 'Montserrat';
                font-size: 14px;
                min-width: 200px;
            }
            QPushButton:hover {
                background-color: #F5CB0C;
            }
            QPushButton:pressed {
                background-color: #E6C000;
            }
        """)
        download_button.clicked.connect(self.download_ticket)
        
        # View History button
        history_button = QPushButton("View Ticket History")
        history_button.setCursor(Qt.PointingHandCursor)
        history_button.setStyleSheet("""
            QPushButton {
                background-color: #333333;
                color: #FFFFFF;
                border: none;
                border-radius: 5px;
                padding: 12px;
                font-weight: bold;
                font-family: 'Montserrat';
                font-size: 14px;
                min-width: 180px;
            }
            QPushButton:hover {
                background-color: #444444;
            }
            QPushButton:pressed {
                background-color: #222222;
            }
        """)
        history_button.clicked.connect(self.show_history.emit)
        
        buttons_layout.addWidget(download_button)
        buttons_layout.addWidget(history_button)
        
        content_layout.addWidget(buttons_container)
        
        main_layout.addWidget(content_container)
        
        # Set window background
        self.setStyleSheet("background-color: #1E1E1E;")
        
    def generate_qr_code(self, data, size=200):
        """Generate QR code from data"""
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(json.dumps(data))
        qr.make(fit=True)
        
        qr_image = qr.make_image(fill_color="black", back_color="white")
        return qr_image.resize((size, size))
        
    def generate_e_ticket(self, ticket_data, save_path=None):
        """Generate e-ticket image"""
        try:
            # Create e-ticket image with dark theme background
            ticket_width = 600
            ticket_height = 900
            ticket_image = Image.new("RGB", (ticket_width, ticket_height), (30, 30, 30))  # Dark gray background
            draw = ImageDraw.Draw(ticket_image)
            
            # Try to load fonts - use Montserrat if available, otherwise default
            try:
                title_font = ImageFont.truetype("Montserrat-Bold.ttf", 28)
                header_font = ImageFont.truetype("Montserrat-Bold.ttf", 20)
                section_font = ImageFont.truetype("Montserrat-Bold.ttf", 16)
                id_font = ImageFont.truetype("Montserrat-SemiBold.ttf", 14)
                label_font = ImageFont.truetype("Montserrat-SemiBold.ttf", 12)
                content_font = ImageFont.truetype("Montserrat-Regular.ttf", 14)
                large_font = ImageFont.truetype("Montserrat-Bold.ttf", 24)
            except IOError:
                # Fallback to default font if Montserrat is not available
                title_font = ImageFont.load_default()
                header_font = ImageFont.load_default()
                section_font = ImageFont.load_default()
                id_font = ImageFont.load_default()
                label_font = ImageFont.load_default()
                content_font = ImageFont.load_default()
                large_font = ImageFont.load_default()
            
            # Colors to match the app's theme
            accent_color = (255, 215, 0)  # Gold/Yellow accent color (#FFD700)
            text_color = (255, 255, 255)  # White for main text
            label_color = (180, 180, 180)  # Light gray for labels
            divider_color = (60, 60, 60)  # Darker gray for dividers
            
            # Generate IDs if not provided
            transaction_id = ticket_data.get('transaction_id', '')
            if not transaction_id:
                transaction_id = ''.join(random.choices('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789', k=12))
                
            booking_id = ticket_data.get('booking_id', '')
            if not booking_id:
                booking_id = ''.join(random.choices('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789', k=8))
            
            # Format IDs with spaces for readability
            formatted_trans_id = ' '.join([transaction_id[i:i+4] for i in range(0, len(transaction_id), 4)])
            formatted_booking_id = ' '.join([booking_id[i:i+4] for i in range(0, len(booking_id), 4)])
            
            # Header with logo and title
            y_pos = 40
            
            # App logo/brand name at the top
            draw.text((ticket_width // 2, y_pos), "CinemaTIX", fill=accent_color, font=title_font, anchor="mm")
            y_pos += 40
            
            # E-Ticket title
            draw.text((ticket_width // 2, y_pos), "E-TICKET", fill=text_color, font=header_font, anchor="mm")
            y_pos += 40
            
            # Draw a decorative line
            draw.line([(50, y_pos), (ticket_width - 50, y_pos)], fill=accent_color, width=2)
            y_pos += 25
            
            # Transaction & Booking ID section
            # Transaction ID
            draw.text((40, y_pos), "Transaction ID:", fill=label_color, font=label_font)
            draw.text((180, y_pos), formatted_trans_id, fill=text_color, font=id_font)
            y_pos += 25
            
            # Booking ID
            draw.text((40, y_pos), "Booking ID:", fill=label_color, font=label_font)
            draw.text((180, y_pos), formatted_booking_id, fill=text_color, font=id_font)
            y_pos += 35
            
            # Film details section with rounded rectangle background
            section_height = 130
            draw.rectangle([(30, y_pos), (ticket_width - 30, y_pos + section_height)], 
                          fill=(45, 45, 45), outline=divider_color, width=1)
            
            # Film title
            movie_title = ticket_data.get('movie_title', 'Unknown Movie')
            draw.text((ticket_width // 2, y_pos + 20), movie_title, fill=accent_color, font=section_font, anchor="mm")
            
            # Film details in two columns
            left_col_x = 50
            right_col_x = ticket_width // 2 + 30
            details_y = y_pos + 50
            
            # Left column
            draw.text((left_col_x, details_y), "Cinema:", fill=label_color, font=label_font)
            draw.text((left_col_x, details_y + 25), "Theater:", fill=label_color, font=label_font)
            draw.text((left_col_x, details_y + 50), "Studio:", fill=label_color, font=label_font)
            
            # Right column (values)
            cinema = ticket_data.get('cinema', 'N/A')
            theater = ticket_data.get('theater', 'N/A')
            studio = ticket_data.get('studio_type', 'N/A')
            
            draw.text((left_col_x + 80, details_y), cinema, fill=text_color, font=content_font)
            draw.text((left_col_x + 80, details_y + 25), theater, fill=text_color, font=content_font)
            draw.text((left_col_x + 80, details_y + 50), studio, fill=text_color, font=content_font)
            
            # Date and time
            draw.text((right_col_x, details_y), "Date:", fill=label_color, font=label_font)
            draw.text((right_col_x, details_y + 25), "Time:", fill=label_color, font=label_font)
            
            show_date = ticket_data.get('show_date', 'N/A')
            show_time = ticket_data.get('show_time', 'N/A')
            
            draw.text((right_col_x + 60, details_y), show_date, fill=text_color, font=content_font)
            draw.text((right_col_x + 60, details_y + 25), show_time, fill=text_color, font=content_font)
            
            y_pos += section_height + 30
            
            # QR Code section
            # Create a scannable ticket format in JSON
            qr_ticket_data = {
                "ticket_type": "cinema",
                "app": "CinemaTIX",
                "transaction_id": transaction_id,
                "booking_id": booking_id,
                "film": movie_title,
                "cinema": cinema,
                "theater": theater, 
                "studio": studio,
                "date": show_date,
                "time": show_time,
                "seats": ticket_data.get('seats', []),
                "price": ticket_data.get('total_price', 0),
                "valid_until": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            
            # Convert to JSON string for QR code
            qr_data = json.dumps(qr_ticket_data)
            
            # Create QR code with better scanning parameters
            qr = qrcode.QRCode(
                version=None,  # Auto-determine version for sufficient data
                error_correction=qrcode.constants.ERROR_CORRECT_H,  # Higher error correction
                box_size=12,
                border=4,
            )
            qr.add_data(qr_data)
            qr.make(fit=True)
            
            qr_img = qr.make_image(fill_color="black", back_color="white")
            qr_size = 220
            qr_img = qr_img.resize((qr_size, qr_size))
            
            # Add a decorative border to QR
            qr_border = 5
            draw.rectangle(
                [(ticket_width // 2 - qr_size // 2 - qr_border, y_pos - qr_border),
                 (ticket_width // 2 + qr_size // 2 + qr_border, y_pos + qr_size + qr_border)],
                fill=(45, 45, 45), outline=accent_color, width=2
            )
            
            # Paste QR code
            ticket_image.paste(qr_img, (ticket_width // 2 - qr_size // 2, y_pos))
            
            y_pos += qr_size + 30
            
            # Seats section
            draw.text((ticket_width // 2, y_pos), "SEATS", fill=accent_color, font=section_font, anchor="mm")
            y_pos += 25
            
            # Seats with large font
            seats = ticket_data.get('seats', [])
            seat_text = ', '.join(seats) if seats else "N/A"
            
            if len(seat_text) > 25:  # If too many seats, use smaller font
                seat_font = content_font
            else:
                seat_font = large_font
                
            draw.text((ticket_width // 2, y_pos), seat_text, fill=text_color, font=seat_font, anchor="mm")
            y_pos += 40
            
            # Price section
            draw.text((ticket_width // 2, y_pos), "TOTAL PRICE", fill=accent_color, font=section_font, anchor="mm")
            y_pos += 25
            
            # Format price
            price = ticket_data.get('total_price', 0)
            price_text = f"Rp {price:,}".replace(',', '.')
            draw.text((ticket_width // 2, y_pos), price_text, fill=text_color, font=large_font, anchor="mm")
            y_pos += 40
            
            # Footer with instruction
            footer_y = ticket_height - 80
            draw.text((ticket_width // 2, footer_y), "Please show this e-ticket to the cinema staff", 
                     fill=text_color, font=content_font, anchor="mm")
            
            footer_y += 25
            draw.text((ticket_width // 2, footer_y), "Thank you for using CinemaTIX!", 
                     fill=accent_color, font=content_font, anchor="mm")
            
            # Save the ticket image
            if not save_path:
                downloads_path = os.path.join(os.path.expanduser("~"), "Downloads")
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"e-ticket_{booking_id.replace(' ', '')}_{timestamp}.png"
                save_path = os.path.join(downloads_path, filename)
            
            ticket_image.save(save_path, "PNG")
            return save_path
            
        except Exception as e:
            print(f"Error generating e-ticket: {str(e)}")
            import traceback
            traceback.print_exc()
            
            # Create a simple error ticket image
            error_image = Image.new("RGB", (600, 800), (30, 30, 30))
            draw = ImageDraw.Draw(error_image)
            try:
                font = ImageFont.truetype("Montserrat-Bold.ttf", 20)
            except IOError:
                font = ImageFont.load_default()
            
            draw.text((300, 400), "Error generating e-ticket", fill=(255, 0, 0), font=font, anchor="mm")
            
            if not save_path:
                downloads_path = os.path.join(os.path.expanduser("~"), "Downloads")
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                save_path = os.path.join(downloads_path, f"error_e-ticket_{timestamp}.png")
            
            error_image.save(save_path, "PNG")
            return save_path
        
    def display_ticket(self, booking_data):
        """Display e-ticket in a pop-up window"""
        try:
            # Store booking data for download
            self.booking_data = booking_data
            
            # Generate e-ticket image
            ticket_path = self.generate_e_ticket(booking_data)
            self.ticket_image_path = ticket_path
            
            if ticket_path and os.path.exists(ticket_path):
                # Create dialog with dark theme
                ticket_dialog = QDialog()
                movie_title = booking_data.get('movie_title', '')
                ticket_dialog.setWindowTitle(f"E-Ticket: {movie_title}")
                ticket_dialog.setWindowIcon(QIcon("assets/icons/ticket.png"))
                ticket_dialog.setMinimumSize(620, 980)  # Increase height to fit buttons
                
                # Set dialog style with clean dark theme
                ticket_dialog.setStyleSheet("""
                    QDialog {
                        background-color: #000000;
                    }
                    QLabel {
                        color: white;
                        font-family: 'Montserrat';
                    }
                    QPushButton {
                        border-radius: 5px;
                        padding: 15px 20px;
                        font-weight: bold;
                        font-family: 'Montserrat';
                        font-size: 14px;
                        min-width: 200px;
                        margin: 5px;
                    }
                    QPushButton#downloadBtn {
                        background-color: #FFD700;
                        color: black;
                    }
                    QPushButton#downloadBtn:hover {
                        background-color: #F5CB0C;
                    }
                    QPushButton#closeBtn {
                        background-color: #333333;
                        color: #FFFFFF;
                    }
                    QPushButton#closeBtn:hover {
                        background-color: #444444;
                    }
                """)
                
                # Create layout
                layout = QVBoxLayout(ticket_dialog)
                layout.setContentsMargins(10, 10, 10, 20)
                layout.setSpacing(15)
                
                # Add ticket preview
                ticket_image = QPixmap(ticket_path)
                image_label = QLabel()
                image_label.setPixmap(ticket_image.scaled(600, 900, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                image_label.setAlignment(Qt.AlignCenter)
                
                # Add buttons container with visible styling
                buttons_container = QFrame()
                buttons_container.setFrameShape(QFrame.StyledPanel)
                buttons_container.setStyleSheet("""
                    QFrame {
                        background-color: #1E1E1E;
                        border-radius: 5px;
                        padding: 10px;
                        margin-top: 10px;
                    }
                """)
                buttons_layout = QHBoxLayout(buttons_container)
                buttons_layout.setContentsMargins(10, 10, 10, 10)
                buttons_layout.setSpacing(20)
                
                # Add download button with clear styling
                download_button = QPushButton("Download E-Ticket")
                download_button.setObjectName("downloadBtn")
                download_button.setCursor(Qt.PointingHandCursor)
                download_button.setFixedHeight(50)
                
                # Function to save ticket
                def save_ticket():
                    # Use file dialog to get save location
                    save_path, _ = QFileDialog.getSaveFileName(
                        ticket_dialog,
                        "Simpan E-Ticket",
                        os.path.join(os.path.expanduser("~"), "Downloads", 
                                    f"e-ticket_{booking_data.get('booking_id', '').replace(' ', '')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"),
                        "PNG Files (*.png)"
                    )
                    
                    if save_path:
                        # Generate ticket again but directly save to the selected path
                        try:
                            self.generate_e_ticket(booking_data, save_path)
                            QMessageBox.information(ticket_dialog, "Berhasil", f"E-Ticket berhasil disimpan di {save_path}")
                        except Exception as e:
                            QMessageBox.warning(ticket_dialog, "Error", f"Gagal menyimpan e-ticket: {str(e)}")
                            print(f"Error saving ticket: {e}")
                
                download_button.clicked.connect(save_ticket)
                buttons_layout.addWidget(download_button)
                
                # Add close button
                close_button = QPushButton("Close")
                close_button.setObjectName("closeBtn")
                close_button.setCursor(Qt.PointingHandCursor)
                close_button.setFixedHeight(50)
                close_button.clicked.connect(ticket_dialog.accept)
                buttons_layout.addWidget(close_button)
                
                # Add components to main layout
                layout.addWidget(image_label)
                layout.addWidget(buttons_container)
                
                # Show dialog
                ticket_dialog.exec_()
                
                # Also display in the main UI
                if hasattr(self, 'ticket_preview') and self.ticket_preview:
                    pixmap = QPixmap(ticket_path)
                    scaled_pixmap = pixmap.scaled(400, 600, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                    self.ticket_preview.setPixmap(scaled_pixmap)
                    self.ticket_preview.setAlignment(Qt.AlignCenter)
            else:
                QMessageBox.warning(self, "Error", "Gagal menghasilkan e-ticket")
        
        except Exception as e:
            print(f"Error displaying ticket: {str(e)}")
            import traceback
            traceback.print_exc()
            QMessageBox.warning(self, "Error", f"Terjadi kesalahan: {str(e)}")
        
    def download_ticket(self):
        """Download the e-ticket"""
        if not self.booking_data:
            QMessageBox.warning(self, "Error", "Tidak ada data tiket untuk diunduh")
            return
            
        # Get booking ID from booking data or use a default
        booking_id = self.booking_data.get('booking_id', 'UNKNOWN')
        movie_title = self.booking_data.get('movie_title', 'Ticket')
            
        # Open file dialog with filename including booking ID
        file_name, _ = QFileDialog.getSaveFileName(
            self,
            "Simpan E-Ticket",
            os.path.join(os.path.expanduser("~"), "Downloads", 
                       f"e-ticket_{booking_id}_{movie_title.replace(' ', '_')}.png"),
            "PNG Files (*.png)"
        )
        
        if file_name:
            try:
                # Generate fresh ticket directly to the selected location
                success_path = self.generate_e_ticket(self.booking_data, file_name)
                if success_path and os.path.exists(success_path):
                    QMessageBox.information(self, "Berhasil", f"E-Ticket berhasil disimpan di {success_path}")
                else:
                    QMessageBox.warning(self, "Error", "Gagal menyimpan e-ticket")
            except Exception as e:
                QMessageBox.warning(self, "Error", f"Gagal menyimpan e-ticket: {str(e)}")
                print(f"Error saving ticket: {str(e)}")
                import traceback
                traceback.print_exc()
    
    def __del__(self):
        """Cleanup temporary files when object is destroyed"""
        if self.ticket_image_path and os.path.exists(self.ticket_image_path):
            try:
                os.remove(self.ticket_image_path)
            except:
                pass 
