# Nama: Excell Timothy Josua Tarigan
# NIM: 241524038
# Kelas: D4-1B
# Deskripsi: Aplikasi Bioskop dengan GUI menggunakan PyQt5 dan Flask

import sys
import os
from PyQt5.QtWidgets import QApplication
from flask import Flask
from flask_bcrypt import Bcrypt
import threading
import sqlite3

from login_window import LoginWindow
from models import UserModel, MovieModel

# Inisialisasi Flask
app = Flask(__name__)
app.secret_key = os.urandom(24)
bcrypt = Bcrypt(app)

# Konfigurasi database
DATABASE = 'bioskop.db'

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    try:
        with app.app_context():
            db = get_db()
            
            # Buat tabel users jika belum ada
            db.cursor().execute('''
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nama TEXT NOT NULL,
                    username TEXT UNIQUE NOT NULL,
                    password TEXT NOT NULL,
                    usia INTEGER NOT NULL,
                    genre_favorit TEXT,
                    saldo INTEGER DEFAULT 0
                )
            ''')
            
            # Buat tabel movies jika belum ada
            db.cursor().execute('''
                CREATE TABLE IF NOT EXISTS movies (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    genre TEXT NOT NULL,
                    duration INTEGER NOT NULL,
                    price INTEGER NOT NULL,
                    synopsis TEXT,
                    director TEXT,
                    cast TEXT,
                    schedule TEXT,
                    imdb_rating TEXT,
                    poster_path TEXT
                )
            ''')
            
            db.commit()
    except Exception as e:
        print(f"Error initializing database: {e}")

# Jalankan server Flask di thread terpisah
def run_flask():
    app.run(debug=False, port=5000)

if __name__ == "__main__":
    # Buat database jika belum ada
    if not os.path.exists(DATABASE):
        print("Creating database...")
        init_db()
    else:
        # Pastikan skema database up to date
        print("Updating database schema...")
        init_db()
    
    # Initialize models
    try:
        UserModel.init_db()
        MovieModel.initialize_movies()
    except Exception as e:
        print(f"Error initializing models: {e}")
    
    # Jalankan server Flask di thread terpisah
    flask_thread = threading.Thread(target=run_flask)
    flask_thread.daemon = True
    flask_thread.start()
    
    # Jalankan aplikasi PyQt
    app_qt = QApplication(sys.argv)
    login_window = LoginWindow(bcrypt)
    login_window.show()
    sys.exit(app_qt.exec_()) 
