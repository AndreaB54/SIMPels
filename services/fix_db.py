import sqlite3
import os

# Path absolut sesuai log error Anda
DB_PATH = "..."

def fix_database_absolute():
    if not os.path.exists(DB_PATH):
        print(f"❌ ERROR: File database tidak ditemukan di path:\n{DB_PATH}")
        print("Pastikan path file sudah benar.")
        return

    print(f"🔧 Sedang memperbaiki database di:\n{DB_PATH}")
    
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        # --- PERBAIKAN 1: Tambah kolom raw_date di laporan_umum_detail ---
        print("1. Memeriksa tabel 'laporan_umum_detail'...")
        try:
            cursor.execute("SELECT raw_date FROM laporan_umum_detail LIMIT 1")
            print("   ✅ Kolom 'raw_date' sudah ada. Tidak perlu perubahan.")
        except sqlite3.OperationalError:
            print("   ⚠️ Kolom 'raw_date' TIDAK ADA. Menambahkan kolom...")
            cursor.execute("ALTER TABLE laporan_umum_detail ADD COLUMN raw_date TEXT")
            # Isi data kosong dengan tanggal hari ini
            cursor.execute("UPDATE laporan_umum_detail SET raw_date = DATE('now') WHERE raw_date IS NULL")
            print("   ✅ Kolom 'raw_date' berhasil ditambahkan.")

        # --- PERBAIKAN 2: Pastikan tabel seismograph_detail lengkap ---
        print("2. Memeriksa tabel 'seismograph_detail'...")
        try:
            cursor.execute("SELECT foto_digitizer_path FROM seismograph_detail LIMIT 1")
            print("   ✅ Tabel Seismograph aman.")
        except sqlite3.OperationalError:
             # Jika error, kita skip dulu karena fokus ke raw_date
             print("   ℹ️ Tabel Seismograph mungkin format lama, tapi kita fokus ke raw_date dulu.")

        conn.commit()
        print("\n✅ SUKSES! Database telah diperbaiki.")
        print("Silakan jalankan 'python main.py' sekarang.")
        
    except Exception as e:
        print(f"\n❌ Terjadi kesalahan FATAL: {e}")
        if conn:
            conn.rollback()
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    fix_database_absolute()