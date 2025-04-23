# Nama : Muhammad Danish Aufa
# NIM : 241524052
# Kelas : 1B-D4

import sqlite3
from flask_bcrypt import Bcrypt
from datetime import datetime
import json
import os
import bcrypt
import random
import time

# Database constants
DATABASE = 'data/cinema.db'
DATABASE_DIR = 'data'

# Ensure the data directory exists
if not os.path.exists(DATABASE_DIR):
    os.makedirs(DATABASE_DIR)

def fix_database_locks():
    """Fix any database locks by running maintenance queries"""
    try:
        # Create a temporary connection to run maintenance
        conn = sqlite3.connect(DATABASE, timeout=10)
        cursor = conn.cursor()
        
        # Run PRAGMA commands to optimize and release locks
        cursor.execute("PRAGMA busy_timeout = 10000")  # 10 second timeout
        cursor.execute("PRAGMA journal_mode = WAL")    # Write-Ahead Logging for better concurrency
        cursor.execute("PRAGMA synchronous = NORMAL")  # Balance between safety and performance
        cursor.execute("PRAGMA temp_store = MEMORY")   # Use memory for temporary storage
        cursor.execute("PRAGMA mmap_size = 30000000")  # Allocate 30MB for memory-mapped I/O
        cursor.execute("PRAGMA optimize")              # Run database optimization
        
        # Force closing of any leftover transactions
        conn.commit()
        
        # Close connection properly
        cursor.close()
        conn.close()
        
        # Small delay to ensure changes take effect
        time.sleep(0.5)
        
        return True
    except Exception as e:
        print(f"Error fixing database locks: {e}")
        return False

# Run database maintenance on import
fix_database_locks()

def get_db():
    """Get database connection with proper settings"""
    try:
        conn = sqlite3.connect(DATABASE, timeout=10)
        conn.row_factory = sqlite3.Row
        
        # Configure connection for better performance and fewer locks
        conn.execute("PRAGMA busy_timeout = 5000")  # 5 second timeout
        conn.execute("PRAGMA journal_mode = WAL")   # Write-Ahead Logging
        
        return conn
    except Exception as e:
        print(f"Error connecting to database: {e}")
        raise

def init_db():
    """Inisialisasi database dan buat tabel jika belum ada"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Buat tabel movies jika belum ada
    cursor.execute('''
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
    
    # Buat tabel users jika belum ada
    cursor.execute('''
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
    
    # Buat tabel bookings untuk menyimpan data pemesanan dan kursi
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            booking_id TEXT UNIQUE NOT NULL,
            movie_title TEXT NOT NULL,
            cinema TEXT NOT NULL,
            theater TEXT NOT NULL,
            studio_type TEXT NOT NULL,
            show_date TEXT NOT NULL,
            show_time TEXT NOT NULL,
            seats TEXT NOT NULL,
            username TEXT NOT NULL,
            is_presale INTEGER NOT NULL,
            timestamp TEXT NOT NULL,
            UNIQUE(movie_title, cinema, theater, show_date, show_time, seats)
        )
    ''')
    
    conn.commit()
    conn.close()

class MovieModel:
    @staticmethod
    def initialize_movies():
        """Inisialisasi data film jika tabel kosong"""
        try:
            conn = get_db()
            cursor = conn.cursor()
            
            # Cek apakah tabel sudah ada data
            cursor.execute("SELECT COUNT(*) FROM movies")
            count = cursor.fetchone()[0]
            
            if count == 0:
                # Masukkan data dummy ke database
                dummy_movies = MovieModel.get_dummy_movies()
                for movie in dummy_movies:
                    cursor.execute("""
                        INSERT INTO movies (title, genre, duration, price, synopsis, director, cast, schedule, imdb_rating)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        movie['title'],
                        movie['genre'],
                        movie['duration'],
                        movie['price'],
                        movie['synopsis'],
                        movie['director'],
                        movie['cast'],
                        movie['schedule'],
                        movie['imdb_rating']
                    ))
                
                conn.commit()
                print("Data film berhasil diinisialisasi")
            
            conn.close()
            
        except Exception as e:
            print(f"Error initializing movies: {str(e)}")
    
    @staticmethod
    def get_all_movies():
        """Mendapatkan semua data film"""
        try:
            conn = get_db()
            cursor = conn.cursor()
            
            cursor.execute("SELECT * FROM movies")
            movies = cursor.fetchall()
            
            conn.close()
            
            if movies:
                return [dict(movie) for movie in movies]
            else:
                # Jika tidak ada data, inisialisasi dan ambil lagi
                MovieModel.initialize_movies()
                return MovieModel.get_all_movies()
                
        except sqlite3.OperationalError as e:
            if "no such table" in str(e):
                # Jika tabel belum ada, buat tabel dan inisialisasi
                init_db()
                MovieModel.initialize_movies()
                return MovieModel.get_all_movies()
            else:
                print(f"Database error: {str(e)}")
                return MovieModel.get_dummy_movies()
        except Exception as e:
            print(f"Error: {str(e)}")
            return MovieModel.get_dummy_movies()
    
    @staticmethod
    def get_dummy_movies():
        """Data film dummy jika database belum ada"""
        return [
            {
                "id": 1,
                "title": "Avengers: Endgame",
                "genre": "Action",
                "duration": 181,
                "price": 45000,
                "synopsis": "Adrift in space with no food or water, Tony Stark sends a message to Pepper Potts as his oxygen supply starts to dwindle. Meanwhile, the remaining Avengers -- Thor, Black Widow, Captain America and Bruce Banner -- must figure out a way to bring back their vanquished allies for an epic showdown with Thanos.",
                "director": "Anthony Russo, Joe Russo",
                "cast": "Robert Downey Jr., Chris Evans, Mark Ruffalo",
                "schedule": "10:00, 13:00, 16:00, 19:00",
                "imdb_rating": "8.4",
                "age_rating": "13",
                "release_date": "2019"
            },
            {
                "id": 2,
                "title": "Joker",
                "genre": "Crime, Drama",
                "duration": 122,
                "price": 40000,
                "synopsis": "Forever alone in a crowd, failed comedian Arthur Fleck seeks connection as he walks the streets of Gotham City. Arthur wears two masks -- the one he paints for his day job as a clown, and the guise he projects in a futile attempt to feel like he's part of the world around him.",
                "director": "Todd Phillips",
                "cast": "Joaquin Phoenix, Robert De Niro, Zazie Beetz",
                "schedule": "11:00, 14:00, 17:00, 20:00",
                "imdb_rating": "8.4",
                "age_rating": "17",
                "release_date": "2019"
            },
            {
                "id": 3,
                "title": "The Lion King",
                "genre": "Animation, Adventure",
                "duration": 118,
                "price": 35000,
                "synopsis": "Simba idolizes his father, King Mufasa, and takes to heart his own royal destiny on the plains of Africa. But not everyone in the kingdom celebrates the new cub's arrival. Scar, Mufasa's brother -- and former heir to the throne -- has plans of his own.",
                "director": "Jon Favreau",
                "cast": "Donald Glover, Beyoncé, Seth Rogen",
                "schedule": "09:00, 12:00, 15:00, 18:00",
                "imdb_rating": "6.9",
                "age_rating": "7",
                "release_date": "2019"
            },
            {
                "id": 4,
                "title": "Spider-Man: Far From Home",
                "genre": "Action, Adventure",
                "duration": 129,
                "price": 40000,
                "synopsis": "Following the events of Avengers: Endgame, Spider-Man must step up to take on new threats in a world that has changed forever.",
                "director": "Jon Watts",
                "cast": "Tom Holland, Zendaya, Jake Gyllenhaal",
                "schedule": "10:30, 13:30, 16:30, 19:30",
                "imdb_rating": "7.5",
                "age_rating": "13",
                "release_date": "2019"
            },
            {
                "id": 5,
                "title": "Aladdin",
                "genre": "Adventure, Family",
                "duration": 128,
                "price": 35000,
                "synopsis": "A kind-hearted street urchin and a power-hungry Grand Vizier vie for a magic lamp that has the power to make their deepest wishes come true.",
                "director": "Guy Ritchie",
                "cast": "Will Smith, Mena Massoud, Naomi Scott",
                "schedule": "09:30, 12:30, 15:30, 18:30",
                "imdb_rating": "7.0",
                "age_rating": "7",
                "release_date": "2019"
            },
            {
                "id": 6,
                "title": "Toy Story 4",
                "genre": "Animation, Adventure",
                "duration": 100,
                "price": 35000,
                "synopsis": "Woody, Buzz Lightyear and the rest of the gang embark on a road trip with Bonnie and a new toy named Forky. The adventurous journey turns into an unexpected reunion as Woody's slight detour leads him to his long-lost friend Bo Peep.",
                "director": "Josh Cooley",
                "cast": "Tom Hanks, Tim Allen, Annie Potts",
                "schedule": "10:00, 13:00, 16:00, 19:00",
                "imdb_rating": "7.8",
                "age_rating": "7",
                "release_date": "2019"
            },
            {
                "id": 7,
                "title": "John Wick: Chapter 3",
                "genre": "Action, Crime",
                "duration": 131,
                "price": 40000,
                "synopsis": "After gunning down a member of the High Table -- the shadowy international assassin's guild -- legendary hit man John Wick finds himself stripped of the organization's protective services. Now stuck with a $14 million bounty on his head, Wick must fight his way through the streets of New York as he becomes the target of the world's most ruthless killers.",
                "director": "Chad Stahelski",
                "cast": "Keanu Reeves, Halle Berry, Ian McShane",
                "schedule": "11:30, 14:30, 17:30, 20:30",
                "imdb_rating": "7.4",
                "age_rating": "17",
                "release_date": "2019"
            },
            {
                "id": 8,
                "title": "Captain Marvel",
                "genre": "Action, Adventure",
                "duration": 123,
                "price": 40000,
                "synopsis": "Captain Marvel is an extraterrestrial Kree warrior who finds herself caught in the middle of an intergalactic battle between her people and the Skrulls. Living on Earth in 1995, she keeps having recurring memories of another life as U.S. Air Force pilot Carol Danvers. With help from Nick Fury, Captain Marvel tries to uncover the secrets of her past while harnessing her special superpowers to end the war with the evil Skrulls.",
                "director": "Anna Boden, Ryan Fleck",
                "cast": "Brie Larson, Samuel L. Jackson, Ben Mendelsohn",
                "schedule": "09:00, 12:00, 15:00, 18:00",
                "imdb_rating": "6.8",
                "age_rating": "13",
                "release_date": "2019"
            }
        ]
    
    @staticmethod
    def get_movie_by_id(movie_id):
        """Mendapatkan data film berdasarkan id"""
        try:
            conn = get_db()
            cursor = conn.cursor()
            
            cursor.execute("SELECT * FROM movies WHERE id = ?", (movie_id,))
            movie = cursor.fetchone()
            
            conn.close()
            
            if movie:
                return dict(movie)
            else:
                return None
                
        except Exception as e:
            print(f"Error: {str(e)}")
            return None

class UserModel:
    @staticmethod
    def get_db():
        """Mendapatkan koneksi database"""
        conn = sqlite3.connect(DATABASE)
        conn.row_factory = sqlite3.Row
        return conn
    
    @staticmethod
    def init_db():
        """Inisialisasi database khusus untuk UserModel"""
        conn = UserModel.get_db()
        cursor = conn.cursor()
        
        # Buat tabel users jika belum ada
        cursor.execute('''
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
        
        conn.commit()
        conn.close()
    
    @staticmethod
    def login_user(username, password, bcrypt):
        """Verifikasi login pengguna"""
        try:
            conn = UserModel.get_db()
            cursor = conn.cursor()
            
            # Cari pengguna dengan username yang diberikan
            cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
            user = cursor.fetchone()
            
            conn.close()
            
            if user is None:
                return False, "Username tidak ditemukan", None
            
            # Verifikasi password
            stored_password = user["password"]
            if bcrypt.check_password_hash(stored_password, password):
                return True, "Login berhasil", dict(user)
            else:
                return False, "Password salah", None
                
        except Exception as e:
            return False, f"Error: {str(e)}", None
    
    @staticmethod
    def register_user(nama, username, password, usia, genre_favorit, bcrypt):
        """Mendaftarkan pengguna baru"""
        try:
            # Inisialisasi database jika belum ada
            try:
                UserModel.init_db()  # Pastikan tabel users tersedia
            except Exception as db_error:
                print(f"Inisialisasi database error: {str(db_error)}")
                
            # Validasi panjang username
            if len(username) > 8:
                return False, "Username tidak boleh lebih dari 8 karakter"
                
            conn = UserModel.get_db()
            cursor = conn.cursor()
            
            # Cek apakah username sudah ada
            cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
            if cursor.fetchone() is not None:
                conn.close()
                return False, "Username sudah digunakan"
            
            # Hash password
            hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
            
            # Pastikan tabel users ada kolom yang benar
            cursor.execute("PRAGMA table_info(users)")
            columns = cursor.fetchall()
            column_names = [column[1] for column in columns]
            expected_columns = ['id', 'nama', 'username', 'password', 'usia', 'genre_favorit', 'saldo']
            missing_columns = [col for col in expected_columns if col not in column_names]
            
            if missing_columns:
                print(f"Database missing columns: {missing_columns}")
                return False, f"Database error: missing columns {', '.join(missing_columns)}"
            
            # Insert pengguna baru
            cursor.execute(
                "INSERT INTO users (nama, username, password, usia, genre_favorit, saldo) VALUES (?, ?, ?, ?, ?, ?)",
                (nama, username, hashed_password, usia, genre_favorit, 0)
            )
            conn.commit()
            conn.close()
            return True, "Registrasi berhasil"
            
        except Exception as e:
            print(f"Registration error: {str(e)}")
            return False, f"Error: {str(e)}"
    
    @staticmethod
    def get_user(username):
        """Mendapatkan data pengguna"""
        try:
            conn = UserModel.get_db()
            cursor = conn.cursor()
            
            cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
            user = cursor.fetchone()
            
            conn.close()
            
            if user:
                return dict(user)
            else:
                return None
                
        except Exception as e:
            print(f"Error: {str(e)}")
            return None
    
    @staticmethod
    def get_saldo(username):
        """Mendapatkan saldo pengguna"""
        try:
            conn = UserModel.get_db()
            cursor = conn.cursor()
            
            cursor.execute("SELECT saldo FROM users WHERE username = ?", (username,))
            result = cursor.fetchone()
            
            conn.close()
            
            if result:
                return result["saldo"]
            else:
                return 0
                
        except Exception as e:
            print(f"Error: {str(e)}")
            return 0
    
    @staticmethod
    def update_saldo(username, amount):
        """Update saldo pengguna"""
        try:
            conn = UserModel.get_db()
            cursor = conn.cursor()
            
            # Ambil saldo saat ini
            cursor.execute("SELECT saldo FROM users WHERE username = ?", (username,))
            result = cursor.fetchone()
            
            if not result:
                conn.close()
                return False, "Pengguna tidak ditemukan", 0
            
            current_saldo = result["saldo"]
            new_saldo = current_saldo + amount
            
            # Pastikan saldo tidak negatif saat pengurangan
            if amount < 0 and new_saldo < 0:
                conn.close()
                return False, "Saldo tidak mencukupi", current_saldo
            
            # Update saldo
            cursor.execute(
                "UPDATE users SET saldo = ? WHERE username = ?",
                (new_saldo, username)
            )
            conn.commit()
            conn.close()
            
            return True, "Saldo berhasil diperbarui", new_saldo
            
        except Exception as e:
            return False, f"Error: {str(e)}", 0 

class BookingModel:
    """Model untuk manajemen pemesanan dan ketersediaan kursi"""
    
    @staticmethod
    def get_db():
        """Mendapatkan koneksi database"""
        conn = sqlite3.connect(DATABASE)
        conn.row_factory = sqlite3.Row
        return conn
    
    @staticmethod
    def init_db():
        """Inisialisasi database khusus untuk BookingModel"""
        conn = None
        try:
            conn = BookingModel.get_db()
            cursor = conn.cursor()
            
            # Check if table exists
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='bookings'")
            if cursor.fetchone():
                # Drop the old table - we need to reconstruct it completely
                # First backup any existing data
                cursor.execute("CREATE TABLE IF NOT EXISTS bookings_backup AS SELECT * FROM bookings")
                cursor.execute("DROP TABLE bookings")
            
            # Create a new table with a better uniqueness approach
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS bookings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    booking_id TEXT UNIQUE NOT NULL,
                    movie_title TEXT NOT NULL,
                    cinema TEXT NOT NULL,
                    theater TEXT NOT NULL,
                    studio_type TEXT NOT NULL,
                    show_date TEXT NOT NULL,
                    show_time TEXT NOT NULL,
                    seats TEXT NOT NULL,
                    username TEXT NOT NULL,
                    is_presale INTEGER NOT NULL,
                    timestamp TEXT NOT NULL
                )
            ''')
            
            # Create index for typical search patterns 
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_bookings_search 
                ON bookings(movie_title, cinema, theater, show_date, show_time)
            ''')
            
            # Try to restore any backed up data
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='bookings_backup'")
            if cursor.fetchone():
                cursor.execute("INSERT OR IGNORE INTO bookings SELECT * FROM bookings_backup")
                cursor.execute("DROP TABLE bookings_backup")
            
            conn.commit()
        except Exception as e:
            print(f"Error initializing booking database: {str(e)}")
            if conn:
                conn.rollback()
        finally:
            if conn:
                conn.close()
    
    @staticmethod
    def save_booking(booking_data):
        """Menyimpan data booking ke database"""
        conn = None
        try:
            # Pastikan tabel bookings ada
            BookingModel.init_db()
            
            # Extract booking details
            movie_title = booking_data['movie_title']
            cinema = booking_data['cinema']
            theater = booking_data['theater']
            show_date = booking_data['show_date']
            show_time = booking_data['show_time']
            seats = booking_data['seats']
            is_presale = booking_data.get('is_presale', False)
            
            print(f"Attempting to save booking for: {movie_title}, {cinema}, {theater}, {show_date}, {show_time}")
            print(f"Is pre-sale: {is_presale}, Seats: {seats}")
            
            # Check if seats are already booked for this specific showing
            booked_seats = BookingModel.check_seat_availability(
                movie_title, cinema, theater, show_date, show_time
            )
            
            print(f"Currently booked seats: {booked_seats}")
            
            # Check for conflicts
            seat_conflicts = []
            for seat in seats:
                if seat in booked_seats:
                    seat_conflicts.append(seat)
            
            if seat_conflicts:
                print(f"Seat conflicts found: {seat_conflicts}")
                return False, f"Kursi {', '.join(seat_conflicts)} sudah dipesan untuk film ini pada tanggal dan waktu yang sama"
            
            conn = BookingModel.get_db()
            cursor = conn.cursor()
            
            # Convert seats list to JSON string
            seats_json = json.dumps(booking_data['seats'])
            
            # Prepare data
            booking_values = (
                booking_data['booking_id'],
                booking_data['movie_title'],
                booking_data['cinema'],
                booking_data['theater'],
                booking_data['studio_type'],
                booking_data['show_date'],
                booking_data['show_time'],
                seats_json,
                booking_data['username'],
                1 if booking_data.get('is_presale', False) else 0,
                booking_data['timestamp']
            )
            
            # Set timeout to prevent database locks
            conn.execute("PRAGMA busy_timeout = 10000")  # 10 second timeout
            conn.execute("PRAGMA journal_mode = WAL")    # Write-Ahead Logging for better concurrency
            
            # Run a specific check for pre-sale tickets with the same date
            if is_presale:
                # Check if any seats for this specific date already exist
                cursor.execute('''
                    SELECT seats, show_date, show_time FROM bookings 
                    WHERE movie_title = ? AND cinema = ? AND theater = ? AND show_date = ?
                ''', (movie_title, cinema, theater, show_date))
                existing_bookings = cursor.fetchall()
                
                if existing_bookings:
                    print(f"Found existing bookings for {show_date}: {existing_bookings}")
                    
                    # Process each booking to check for conflicts
                    for booking in existing_bookings:
                        try:
                            existing_seats = json.loads(booking['seats'])
                            existing_date = booking['show_date']
                            existing_time = booking['show_time']
                            print(f"Checking existing booking: date={existing_date}, time={existing_time}, seats={existing_seats}")
                            
                            # Check if any of our seats conflict with existing seats AND the times are same
                            if existing_time == show_time:  # Only check if times match
                                conflicts = [seat for seat in seats if seat in existing_seats]
                                if conflicts:
                                    print(f"Conflicts found: {conflicts}, date={existing_date}, time={existing_time}")
                                    return False, f"Kursi {', '.join(conflicts)} sudah dipesan untuk tanggal dan waktu yang sama"
                        except json.JSONDecodeError:
                            print(f"Error decoding existing seats: {booking['seats']}")
                            continue
            
            # Insert booking record
            cursor.execute('''
                INSERT INTO bookings 
                (booking_id, movie_title, cinema, theater, studio_type, show_date, show_time, seats, username, is_presale, timestamp) 
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', booking_values)
            
            conn.commit()
            print("Booking saved successfully")
            return True, "Booking berhasil disimpan"
            
        except sqlite3.IntegrityError as e:
            if conn:
                conn.rollback()
            print(f"Database integrity error: {str(e)}")
            if "UNIQUE constraint failed: bookings.booking_id" in str(e):
                return False, "ID pemesanan sudah digunakan, silakan coba lagi"
            return False, f"Kesalahan database: {str(e)}"
        except Exception as e:
            if conn:
                conn.rollback()
            print(f"Error saving booking: {str(e)}")
            import traceback
            traceback.print_exc()
            return False, f"Error: {str(e)}"
        finally:
            if conn:
                conn.close()
    
    @staticmethod
    def check_seat_availability(movie_title, cinema, theater, show_date, show_time):
        """Memeriksa kursi yang sudah terpesan"""
        conn = None
        try:
            conn = BookingModel.get_db()
            cursor = conn.cursor()
            
            # Set timeout to prevent locking issues
            conn.execute("PRAGMA busy_timeout = 5000")  # 5 second timeout
            
            # Get all booked seats for this movie, cinema, theater, date and time
            cursor.execute('''
                SELECT seats FROM bookings 
                WHERE movie_title = ? AND cinema = ? AND theater = ? AND show_date = ? AND show_time = ?
            ''', (movie_title, cinema, theater, show_date, show_time))
            
            rows = cursor.fetchall()
            
            # Collect all booked seats
            booked_seats = []
            for row in rows:
                # Parse JSON string to list
                try:
                    seats = json.loads(row['seats'])
                    if isinstance(seats, list):
                        booked_seats.extend(seats)
                    else:
                        # If the seats field is not a proper list
                        print(f"Warning: Invalid seats format in database: {row['seats']}")
                except json.JSONDecodeError:
                    print(f"Warning: Could not decode seats JSON: {row['seats']}")
            
            return booked_seats
        except Exception as e:
            print(f"Error checking seat availability: {str(e)}")
            return []
        finally:
            if conn:
                conn.close()
    
    @staticmethod
    def is_seat_booked(movie_title, cinema, theater, show_date, show_time, seat):
        """Memeriksa apakah kursi tertentu sudah dipesan"""
        booked_seats = BookingModel.check_seat_availability(
            movie_title, cinema, theater, show_date, show_time
        )
        return seat in booked_seats
    
    @staticmethod
    def get_all_bookings_for_user(username):
        """Mendapatkan semua booking untuk user tertentu"""
        conn = None
        try:
            conn = BookingModel.get_db()
            cursor = conn.cursor()
            
            # Set timeout to prevent locking issues
            conn.execute("PRAGMA busy_timeout = 5000")  # 5 second timeout
            
            cursor.execute('''
                SELECT * FROM bookings WHERE username = ? ORDER BY timestamp DESC
            ''', (username,))
            
            rows = cursor.fetchall()
            
            bookings = []
            for row in rows:
                booking = dict(row)
                # Convert JSON seats string back to list
                try:
                    booking['seats'] = json.loads(booking['seats'])
                except json.JSONDecodeError:
                    booking['seats'] = []
                bookings.append(booking)
            
            return bookings
        except Exception as e:
            print(f"Error getting user bookings: {str(e)}")
            return []
        finally:
            if conn:
                conn.close()
    
    @staticmethod
    def cancel_booking(booking_id, username):
        """Batalkan pemesanan tiket dan kembalikan dana ke saldo user"""
        conn = None
        try:
            conn = BookingModel.get_db()
            cursor = conn.cursor()
            
            # Set timeout to prevent locking issues
            conn.execute("PRAGMA busy_timeout = 5000")  # 5 second timeout
            
            # Cek apakah booking ada dan dimiliki oleh username yang benar
            cursor.execute('''
                SELECT * FROM bookings 
                WHERE booking_id = ? AND username = ?
            ''', (booking_id, username))
            
            booking = cursor.fetchone()
            
            if not booking:
                return False, "Booking tidak ditemukan atau Anda tidak memiliki akses", None
            
            # Calculate refund amount based on policy
            # For this implementation, we'll do a full refund
            # In a real application, this might be different based on cancellation time
            movie_title = booking['movie_title']
            cinema = booking['cinema']
            show_date = booking['show_date']
            show_time = booking['show_time']
            is_presale = booking['is_presale']
            
            # Get movie price from the database
            cursor.execute('''
                SELECT price FROM movies WHERE title = ?
            ''', (movie_title,))
            
            movie_price_row = cursor.fetchone()
            
            if not movie_price_row:
                return False, "Informasi harga tiket tidak ditemukan", None
            
            # Calculate total price based on number of seats
            seats = json.loads(booking['seats'])
            base_price = movie_price_row['price']
            is_vip = booking['studio_type'] == 'VIP'
            vip_additional = 50000 if is_vip else 0
            total_price = (base_price + vip_additional) * len(seats)
            
            # Delete the booking
            cursor.execute('''
                DELETE FROM bookings WHERE booking_id = ?
            ''', (booking_id,))
            
            conn.commit()
            
            # Update user saldo (refund)
            success, message, new_saldo = UserModel.update_saldo(username, total_price)
            
            if not success:
                # If we couldn't update the saldo, roll back the booking deletion
                conn.rollback()
                return False, f"Error saat memperbarui saldo: {message}", None
            
            return True, "Booking berhasil dibatalkan dan dana telah dikembalikan", new_saldo
            
        except Exception as e:
            if conn:
                conn.rollback()
            print(f"Error cancelling booking: {str(e)}")
            return False, f"Error: {str(e)}", None
        finally:
            if conn:
                conn.close() 
