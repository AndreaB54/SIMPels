# File: services/database.py

import sqlite3
import os

# Import script Data Seeding
from .initial_data import seed_master_stasiun, seed_master_lokasi

# --- Konfigurasi Database ---
# Kita gunakan path relatif sederhana agar database muncul di sebelah file exe/script
DB_FILENAME = "pemeliharaan.db"

def get_db_path():
    """Mengembalikan path absolut database."""
    return os.path.abspath(DB_FILENAME)

def get_db_connection():
    """Factory function untuk membuat koneksi database."""
    try:
        conn = sqlite3.connect(get_db_path())
        # Aktifkan Foreign Keys (Penting untuk integritas relasi)
        conn.execute("PRAGMA foreign_keys = ON")
        # Return rows sebagai dictionary-like object
        conn.row_factory = sqlite3.Row
        return conn
    except sqlite3.Error as e:
        print(f"[Database Error] Gagal connect ke {DB_FILENAME}: {e}")
        return None

# --- Skema Database v5.0 ---
SCHEMA = """
-- =================================================================
-- Skema Database v5.0 (Optimized)
-- =================================================================

-- 1. Master Data
CREATE TABLE IF NOT EXISTS petugas (
    petugas_id INTEGER PRIMARY KEY AUTOINCREMENT,
    nama TEXT NOT NULL,
    nip TEXT,
    is_active INTEGER DEFAULT 1,
    UNIQUE(nama, nip)
);

CREATE TABLE IF NOT EXISTS kontak (
    kontak_id INTEGER PRIMARY KEY AUTOINCREMENT,
    nama_kontak TEXT NOT NULL,
    no_hp TEXT,
    is_active INTEGER DEFAULT 1,
    UNIQUE(nama_kontak, no_hp)
);

CREATE TABLE IF NOT EXISTS stasiun (
    stasiun_id INTEGER PRIMARY KEY AUTOINCREMENT,
    nama_upt TEXT,
    nama_stasiun TEXT NOT NULL,
    kode_stasiun TEXT UNIQUE NOT NULL,
    koordinat TEXT,
    alamat TEXT,
    kontak_id INTEGER, 
    tgl_instalasi TEXT, 
    status_stasiun TEXT,
    is_active INTEGER DEFAULT 1,
    FOREIGN KEY (kontak_id) REFERENCES kontak(kontak_id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS lokasi (
    lokasi_id INTEGER PRIMARY KEY AUTOINCREMENT,
    nama_lokasi TEXT UNIQUE NOT NULL,
    is_active INTEGER DEFAULT 1
);

CREATE TABLE IF NOT EXISTS suku_cadang (
    suku_cadang_id INTEGER PRIMARY KEY AUTOINCREMENT,
    nama_alat TEXT NOT NULL UNIQUE,
    satuan TEXT,
    is_active INTEGER DEFAULT 1
);

-- 2. Laporan Utama (Header)
CREATE TABLE IF NOT EXISTS laporan (
    laporan_id INTEGER PRIMARY KEY AUTOINCREMENT,
    jenis_laporan TEXT NOT NULL, 
    file_surat_tugas_path TEXT,
    file_checklist_path TEXT,
    file_pdf_path TEXT,
    created_at TEXT DEFAULT (datetime('now', 'localtime')),
    updated_at TEXT DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS laporan_petugas (
    laporan_petugas_id INTEGER PRIMARY KEY AUTOINCREMENT,
    laporan_id INTEGER NOT NULL,
    petugas_id INTEGER NOT NULL,
    urutan INTEGER,
    FOREIGN KEY (laporan_id) REFERENCES laporan(laporan_id) ON DELETE CASCADE,
    FOREIGN KEY (petugas_id) REFERENCES petugas(petugas_id) ON DELETE RESTRICT,
    UNIQUE(laporan_id, petugas_id)
);

CREATE TABLE IF NOT EXISTS laporan_penggantian (
    penggantian_id INTEGER PRIMARY KEY AUTOINCREMENT,
    laporan_id INTEGER NOT NULL, 
    suku_cadang_id INTEGER,
    nama_alat TEXT,
    merk_type TEXT, 
    jumlah INTEGER NOT NULL DEFAULT 1,
    sn_baru TEXT,
    sn_lama TEXT,
    keterangan TEXT,
    FOREIGN KEY (laporan_id) REFERENCES laporan(laporan_id) ON DELETE CASCADE,
    FOREIGN KEY (suku_cadang_id) REFERENCES suku_cadang(suku_cadang_id) ON DELETE SET NULL
);

-- 3. Detail Laporan (Child Tables)
CREATE TABLE IF NOT EXISTS seismograph_detail (
    detail_id INTEGER PRIMARY KEY AUTOINCREMENT,
    laporan_id INTEGER UNIQUE NOT NULL, 
    stasiun_id INTEGER,
    no_spt_seismo TEXT,
    tgl_pemeliharaan TEXT, 
    clean_rumput TEXT,
    clean_laba TEXT,
    clean_parabola TEXT,
    clean_regulator TEXT,
    clean_baterai TEXT,
    tegangan_pln TEXT,
    token_pln TEXT,
    foto_digitizer_path TEXT,
    centering_bb TEXT,
    leveling_bb TEXT,
    leveling_acc TEXT,
    kabel TEXT,
    rekomendasi TEXT,
    catatan TEXT,
    FOREIGN KEY (laporan_id) REFERENCES laporan(laporan_id) ON DELETE CASCADE,
    FOREIGN KEY (stasiun_id) REFERENCES stasiun(stasiun_id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS seismograph_regulator (
    regulator_id INTEGER PRIMARY KEY AUTOINCREMENT,
    laporan_id INTEGER NOT NULL, 
    urutan INTEGER,
    panel TEXT, foto_panel_path TEXT,
    baterai TEXT, foto_baterai_path TEXT,
    beban TEXT, foto_beban_path TEXT,
    FOREIGN KEY (laporan_id) REFERENCES laporan(laporan_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS seismograph_baterai (
    baterai_id INTEGER PRIMARY KEY AUTOINCREMENT,
    laporan_id INTEGER NOT NULL, 
    urutan INTEGER,
    volt TEXT,
    foto_volt_path TEXT,
    FOREIGN KEY (laporan_id) REFERENCES laporan(laporan_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS preventif_detail (
    detail_id INTEGER PRIMARY KEY AUTOINCREMENT,
    laporan_id INTEGER UNIQUE NOT NULL, 
    no_spt TEXT, tanggal_spt TEXT, 
    kode_site TEXT, nama_site TEXT, status TEXT,
    kerusakan TEXT, rekomendasi TEXT,
    clean_env TEXT, clean_eq TEXT,
    token TEXT, volt_sumber TEXT, volt_stab TEXT, volt_ups TEXT, volt_baterai_avg TEXT,
    baterai_detail TEXT, ketahanan_ups TEXT,
    ping_modem TEXT, ping_digitizer TEXT, ping_display TEXT, ping_server TEXT,
    leveling TEXT, slmon TEXT,
    FOREIGN KEY (laporan_id) REFERENCES laporan(laporan_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS laporan_umum_detail (
    detail_id INTEGER PRIMARY KEY AUTOINCREMENT,
    laporan_id INTEGER UNIQUE NOT NULL, 
    nomor_surat TEXT,
    kegiatan_utama TEXT,
    tempat TEXT,
    waktu TEXT, 
    raw_date TEXT,
    FOREIGN KEY (laporan_id) REFERENCES laporan(laporan_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS laporan_umum_kegiatan (
    kegiatan_id INTEGER PRIMARY KEY AUTOINCREMENT,
    laporan_id INTEGER NOT NULL, 
    urutan INTEGER,
    title TEXT NOT NULL,
    description TEXT,
    FOREIGN KEY (laporan_id) REFERENCES laporan(laporan_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS checklist_kondisi (
    checklist_id INTEGER PRIMARY KEY AUTOINCREMENT,
    laporan_id INTEGER NOT NULL,
    item_key TEXT NOT NULL,
    foto_sebelum_path TEXT, foto_sesudah_path TEXT,
    kondisi_sebelum TEXT, kondisi_sesudah TEXT,
    FOREIGN KEY (laporan_id) REFERENCES laporan(laporan_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS dokumentasi (
    dokumentasi_id INTEGER PRIMARY KEY AUTOINCREMENT,
    laporan_id INTEGER NOT NULL,
    kategori TEXT NOT NULL, 
    judul TEXT,
    file_path TEXT NOT NULL,
    urutan INTEGER,
    FOREIGN KEY (laporan_id) REFERENCES laporan(laporan_id) ON DELETE CASCADE
);

-- Indexing untuk Performa
CREATE INDEX IF NOT EXISTS idx_laporan_jenis ON laporan(jenis_laporan);
CREATE INDEX IF NOT EXISTS idx_laporan_updated ON laporan(updated_at);
CREATE INDEX IF NOT EXISTS idx_stasiun_kode ON stasiun(kode_stasiun);
"""

def init_db():
    print(f"Initializing database at: {get_db_path()}")
    conn = None
    try:
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            cursor.executescript(SCHEMA)
            seed_master_stasiun(conn)
            seed_master_lokasi(conn)
            conn.commit()
            print("✅ Database initialized successfully.")
    except sqlite3.Error as e:
        print(f"❌ Database initialization failed: {e}")
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    init_db()