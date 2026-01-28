# File: services/initial_data.py

import sqlite3
from typing import List, Tuple, Dict, Any

# ==============================================================================
# 1. DATA STASIUN DUMMY (DATA FIKTIF / GENERIK)
# ==============================================================================

STASIUN_LENGKAP = [
    {
        "kode": "ALPHA1", 
        "nama": "Pos Pemantauan Utama", 
        "upt": "Stasiun Geofisika Pusat Simulasi",
        "koordinat": "-6.1234, 106.5555, 100.0", 
        "alamat": "Jl. Protokol Percobaan No. 1\nKecamatan: Teknologi\nKota: Cyber City\nProvinsi: Virtual Land",
        "kontak": "Admin Satu", 
        "hp": "0811-0000-1111",
        "instalasi": "2022-01-01"
    },
    {
        "kode": "BETA02", 
        "nama": "Sensor Pantai Selatan (Simulasi)", 
        "upt": "Stasiun Geofisika Pusat Simulasi",
        "koordinat": "-7.9999, 110.8888, 15.0", 
        "alamat": "Jl. Pasir Putih Fiktif\nKecamatan: Pesisir\nKabupaten: Lautan Data\nProvinsi: Virtual Land",
        "kontak": "Admin Dua", 
        "hp": "0812-2222-3333", 
        "instalasi": "2022-06-15"
    },
    {
        "kode": "WKND", 
        "nama": "Pos Vibranium", 
        "upt": "Stasiun Geofisika Wakanda",
        "koordinat": "0.0000, 100.0000, 500.0", 
        "alamat": "Jl. Black Panther No. 99\nDistrik: Birnin Zana\nNegara: Wakanda",
        "kontak": "T'Challa (Simulasi)", 
        "hp": "0899-9999-9999", 
        "instalasi": "2023-01-01"
    },
    {
        "kode": "GTHM", 
        "nama": "Batcave Seismograph", 
        "upt": "Stasiun Geofisika Gotham",
        "koordinat": "10.1010, 20.2020, 50.0", 
        "alamat": "Wayne Manor Basement\nKota: Gotham City",
        "kontak": "Bruce W.", 
        "hp": "0877-7777-7777", 
        "instalasi": "2021-12-12"
    },
    {
        "kode": "KNH01", 
        "nama": "Kantor Hokage", 
        "upt": "Stasiun Geofisika Konoha",
        "koordinat": "35.6895, 139.6917, 120.0", 
        "alamat": "Gedung Utama Desa Daun\nNegara Api",
        "kontak": "Naruto U.", 
        "hp": "0855-5555-5555", 
        "instalasi": "2020-10-10"
    }
]

# ==============================================================================
# 2. DATA BASIC / LEGACY (Hanya Kode & Nama)
# ==============================================================================

MASTER_STASIUN_BASIC: List[Tuple[str, str]] = [
    # SEISMOGRAPH Generic
    ('SIM01', 'Seismograph Test Unit A'), 
    ('SIM02', 'Seismograph Test Unit B'),
    ('SIM03', 'Seismograph Cadangan 1'),

    # ACCELERO Generic
    ('ACCT1', 'Sensor Gedung A'), 
    ('ACCT2', 'Sensor Gedung B'), 
    ('ACCT3', 'Sensor Jembatan Merah'),
    ('ACCT4', 'Sensor Bendungan'),

    # INTENSITY Generic
    ('INT01', 'Titik Pantau Pasar'), 
    ('INT02', 'Titik Pantau Sekolah'),
    ('INT03', 'Titik Pantau Rumah Sakit'), 
    ('INT04', 'Titik Pantau Terminal'),
    ('INT05', 'Titik Pantau Bandara Fiktif')
]

# ==============================================================================
# 3. DATA LOKASI (Untuk Laporan WRSNG)
# ==============================================================================

MASTER_LOKASI_DATA: List[str] = [
    'Ruang Server Utama',
    'Pos Satpam Depan',
    'Lobby Gedung A',
    'Rooftop Gedung B',
    'Basement Parkir',
    'Ruang Kontrol Command Center',
    'Gudang Logistik',
    'Area Publik Taman Kota',
    'Laboratorium Komputer',
    'Ruang Rapat Lantai 2'
]

# ==============================================================================
# 4. FUNGSI SEEDING 
# ==============================================================================

def seed_master_stasiun(conn: sqlite3.Connection):
    """
    Memasukkan data master stasiun (Lengkap & Basic) ke tabel stasiun.
    """
    cursor = conn.cursor()
    print("INFO: Memulai seeding data stasiun (FICTIONAL DUMMY)...")

    # A. Insert Data Lengkap (Priority)
    count_lengkap = 0
    for s in STASIUN_LENGKAP:
        # 1. Cek/Insert Kontak dulu
        kontak_id = None
        if s["kontak"]:
            cursor.execute("INSERT OR IGNORE INTO kontak (nama_kontak, no_hp) VALUES (?, ?)", (s["kontak"], s["hp"]))
            cursor.execute("SELECT kontak_id FROM kontak WHERE nama_kontak = ?", (s["kontak"],))
            res = cursor.fetchone()
            if res: kontak_id = res[0]

        # 2. Insert Stasiun (Ignore jika kode sudah ada)
        cursor.execute("""
            INSERT OR IGNORE INTO stasiun 
            (kode_stasiun, nama_stasiun, nama_upt, koordinat, alamat, tgl_instalasi, status_stasiun, kontak_id, is_active)
            VALUES (?, ?, ?, ?, ?, ?, 'Aktif', ?, 1)
        """, (s["kode"], s["nama"], s["upt"], s["koordinat"], s["alamat"], s["instalasi"], kontak_id))
        
        # 3. Update (Paksa update detailnya jika kode sudah ada)
        cursor.execute("""
            UPDATE stasiun SET 
                nama_stasiun=?, nama_upt=?, koordinat=?, alamat=?, tgl_instalasi=?, kontak_id=?
            WHERE kode_stasiun=?
        """, (s["nama"], s["upt"], s["koordinat"], s["alamat"], s["instalasi"], kontak_id, s["kode"]))
        
        count_lengkap += 1

    # B. Insert Data Basic (Hanya Kode & Nama)
    data_basic = [(kode, nama, 1) for kode, nama in MASTER_STASIUN_BASIC]
    cursor.executemany("""
        INSERT OR IGNORE INTO stasiun (kode_stasiun, nama_stasiun, is_active) 
        VALUES (?, ?, ?)
    """, data_basic)
    
    conn.commit()
    print(f"✅ Berhasil seeding: {count_lengkap} data lengkap & {len(data_basic)} data basic.")

def seed_master_lokasi(conn: sqlite3.Connection):
    """Memasukkan data master lokasi (WRS NG) ke tabel lokasi."""
    cursor = conn.cursor()
    
    # Format data menjadi tuple (nama_lokasi,)
    data_to_insert = [(nama,) for nama in MASTER_LOKASI_DATA]

    cursor.executemany("""
        INSERT OR IGNORE INTO lokasi (nama_lokasi) 
        VALUES (?)
    """, data_to_insert)
    
    conn.commit()
    print(f"✅ Berhasil seeding: {len(data_to_insert)} lokasi master.")