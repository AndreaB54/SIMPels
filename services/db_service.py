# File: services/db_service.py

import sqlite3
import functools
import datetime
from typing import List, Dict, Any

from .database import get_db_connection
from . import db_updater

# ==============================================================================
# 1. DECORATORS (Connection & Error Handling)
# ==============================================================================

def db_query(func):
    """Decorator untuk operasi Read (SELECT). Otomatis close koneksi."""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        conn = None
        try:
            conn = get_db_connection()
            if conn is None: raise sqlite3.Error("Failed to get DB connection")
            return func(conn, *args, **kwargs)
        except sqlite3.Error as e:
            print(f"[DB Query Error] {func.__name__}: {e}")
            return [] 
        finally:
            if conn: conn.close()
    return wrapper

def db_transaction(func):
    """Decorator untuk operasi Write (INSERT/UPDATE/DELETE). Otomatis Commit/Rollback."""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        conn = None
        try:
            conn = get_db_connection()
            if conn is None: raise sqlite3.Error("Failed to get DB connection")
            result = func(conn, *args, **kwargs)
            conn.commit()
            return result
        except sqlite3.Error as e:
            print(f"[DB Transaction Error] {func.__name__}: {e}")
            if conn: conn.rollback() 
            return None 
        finally:
            if conn: conn.close()
    return wrapper

# ==============================================================================
# 2. INTERNAL HELPER FUNCTIONS (Private)
# ==============================================================================

def _get_wib_now():
    return datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')

def _insert_child_petugas(conn, laporan_id: int, petugas_list: List[Dict]):
    """Helper untuk menyimpan relasi petugas."""
    if not petugas_list: return
    # Hapus duplikasi berdasarkan ID jika ada
    unique_petugas = {p['petugas_id']: p for p in petugas_list}.values()
    data = [(laporan_id, p['petugas_id'], i) for i, p in enumerate(unique_petugas)]
    conn.executemany("INSERT INTO laporan_petugas (laporan_id, petugas_id, urutan) VALUES (?, ?, ?)", data)

def _insert_child_checklist(conn, laporan_id: int, checklist: Dict):
    """Helper untuk menyimpan checklist kondisi."""
    if not checklist: return
    data = []
    for key, item in checklist.items():
        data.append((
            laporan_id, 
            key, 
            item.get('kondisi_sebelum'), 
            item.get('foto_sebelum_path'), 
            item.get('kondisi_sesudah'), 
            item.get('foto_sesudah_path')
        ))
    conn.executemany("""
        INSERT INTO checklist_kondisi 
        (laporan_id, item_key, kondisi_sebelum, foto_sebelum_path, kondisi_sesudah, foto_sesudah_path) 
        VALUES (?, ?, ?, ?, ?, ?)
    """, data)

def _insert_child_penggantian(conn, laporan_id: int, data_list: List[Dict]):
    """Helper untuk menyimpan data penggantian alat."""
    if not data_list: return
    data = [
        (
            laporan_id, 
            p.get('suku_cadang_id'), 
            p['nama_alat'], 
            p.get('merk_type', '-'), 
            p.get('jumlah', 1), 
            p.get('sn_baru'), 
            p.get('sn_lama'), 
            p.get('keterangan')
        )
        for p in data_list
    ]
    conn.executemany("""
        INSERT INTO laporan_penggantian 
        (laporan_id, suku_cadang_id, nama_alat, merk_type, jumlah, sn_baru, sn_lama, keterangan) 
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, data)

def _insert_child_dokumentasi(conn, laporan_id: int, data_list: List[Dict], kategori: str):
    """Helper untuk menyimpan dokumentasi umum."""
    if not data_list: return
    data = [(laporan_id, kategori, d['title'], d['path'], i) for i, d in enumerate(data_list)]
    conn.executemany("INSERT INTO dokumentasi (laporan_id, kategori, judul, file_path, urutan) VALUES (?, ?, ?, ?, ?)", data)

def _get_petugas_by_laporan(conn, laporan_id):
    c = conn.cursor()
    c.execute("SELECT p.petugas_id, p.nama, p.nip FROM laporan_petugas lp JOIN petugas p ON lp.petugas_id = p.petugas_id WHERE lp.laporan_id = ? ORDER BY lp.urutan", (laporan_id,))
    return [dict(row) for row in c.fetchall()]

def _get_checklist_by_laporan(conn, laporan_id):
    c = conn.cursor()
    c.execute("SELECT * FROM checklist_kondisi WHERE laporan_id = ?", (laporan_id,))
    return {row['item_key']: dict(row) for row in c.fetchall()}

def _get_penggantian_by_laporan(conn, laporan_id):
    c = conn.cursor()
    c.execute("SELECT * FROM laporan_penggantian WHERE laporan_id = ?", (laporan_id,))
    return [dict(row) for row in c.fetchall()]

# ==============================================================================
# 3. MASTER DATA OPERATIONS
# ==============================================================================

@db_query
def get_all_petugas(conn):
    return [dict(row) for row in conn.execute("SELECT petugas_id, nama, nip FROM petugas WHERE is_active = 1 ORDER BY nama").fetchall()]

@db_transaction
def add_petugas(conn, nama, nip):
    c = conn.cursor()
    c.execute("SELECT * FROM petugas WHERE nama = ? AND (nip = ? OR (nip IS NULL AND ? IS NULL))", (nama, nip, nip))
    existing = c.fetchone()
    
    if existing:
        petugas_id = existing['petugas_id']
        if not existing['is_active']:
            c.execute("UPDATE petugas SET is_active = 1 WHERE petugas_id = ?", (petugas_id,))
    else:
        c.execute("INSERT INTO petugas (nama, nip) VALUES (?, ?)", (nama, nip))
        petugas_id = c.lastrowid
    return {"petugas_id": petugas_id, "nama": nama, "nip": nip}

@db_query
def get_all_stasiun(conn):
    return [dict(row) for row in conn.execute("SELECT s.*, k.nama_kontak, k.no_hp FROM stasiun s LEFT JOIN kontak k ON s.kontak_id = k.kontak_id WHERE s.is_active = 1 ORDER BY s.kode_stasiun").fetchall()]

@db_transaction
def add_stasiun_if_not_exist(conn, kode_site, nama_site):
    kode_site = kode_site.strip()
    nama_site = nama_site.strip()
    if not kode_site: return False, None
    
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO stasiun (kode_stasiun, nama_stasiun, is_active) VALUES (?, ?, 1)", (kode_site, nama_site if nama_site else kode_site))
    
    c.execute("SELECT stasiun_id, kode_stasiun, nama_stasiun FROM stasiun WHERE kode_stasiun = ?", (kode_site,))
    row = c.fetchone()
    return True, dict(row) if row else None

@db_query
def get_all_suku_cadang(conn):
    return [dict(row) for row in conn.execute("SELECT suku_cadang_id, nama_alat, satuan FROM suku_cadang WHERE is_active = 1 ORDER BY nama_alat").fetchall()]

@db_transaction
def add_suku_cadang(conn, nama_alat, satuan):
    nama_alat_clean = nama_alat.strip()
    if not nama_alat_clean: return None
    c = conn.cursor()
    c.execute("SELECT * FROM suku_cadang WHERE nama_alat = ?", (nama_alat_clean,))
    existing = c.fetchone()
    if existing:
        if not existing['is_active']:
            c.execute("UPDATE suku_cadang SET is_active = 1 WHERE suku_cadang_id = ?", (existing['suku_cadang_id'],))
            return dict(existing)
        return None
    else:
        c.execute("INSERT INTO suku_cadang (nama_alat, satuan) VALUES (?, ?)", (nama_alat_clean, satuan))
        return {"suku_cadang_id": c.lastrowid, "nama_alat": nama_alat_clean, "satuan": satuan}

@db_query
def get_all_kontak(conn):
    return [dict(row) for row in conn.execute("SELECT kontak_id, nama_kontak, no_hp FROM kontak WHERE is_active = 1 ORDER BY nama_kontak").fetchall()]

# --- [RESTORED] LOKASI OPERATIONS ---
@db_query
def get_all_lokasi(conn):
    return [dict(row) for row in conn.execute("SELECT lokasi_id, nama_lokasi FROM lokasi WHERE is_active = 1 ORDER BY nama_lokasi").fetchall()]

@db_transaction
def add_lokasi(conn, nama_lokasi):
    nama_lokasi_clean = nama_lokasi.strip()
    if not nama_lokasi_clean: return None 
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO lokasi (nama_lokasi) VALUES (?)", (nama_lokasi_clean,))
    c.execute("SELECT * FROM lokasi WHERE nama_lokasi = ?", (nama_lokasi_clean,))
    row = c.fetchone()
    return dict(row) if row else None

# ==============================================================================
# 4. REPORT SAVING OPERATIONS (Transactional)
# ==============================================================================

@db_transaction
def save_laporan_seismo(conn, data, stasiun_id):
    ts = _get_wib_now()
    c = conn.execute("INSERT INTO laporan (jenis_laporan, created_at, updated_at) VALUES (?, ?, ?)", ('Seismograph', ts, ts))
    laporan_id = c.lastrowid
    
    info = data['info_tugas']
    act = data['kegiatan']
    rek = data['rekomendasi']

    conn.execute("""
        INSERT INTO seismograph_detail (
            laporan_id, stasiun_id, no_spt_seismo, tgl_pemeliharaan,
            clean_rumput, clean_laba, clean_parabola, clean_regulator, clean_baterai, tegangan_pln, foto_digitizer_path, 
            centering_bb, leveling_bb, leveling_acc, kabel, rekomendasi, catatan
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (laporan_id, stasiun_id, info['no_spt'], info['tgl_pemeliharaan'],
        act['clean_rumput'], act['clean_laba'], act['clean_parabola'], act['clean_regulator'], act['clean_baterai'],
        act['tegangan_pln'], act['foto_digitizer'], act['centering_bb'], act['leveling_bb'], act['leveling_acc'],
        act['kabel'], rek['rekomendasi'], rek['catatan']))

    _insert_child_petugas(conn, laporan_id, info.get('petugas'))
    _insert_child_checklist(conn, laporan_id, data.get('checklist_kondisi'))
    _insert_child_penggantian(conn, laporan_id, data.get('penggantian_alat'))

    if act.get('data_regulator'):
        reg_data = [(laporan_id, i, r['panel'], r['foto_panel'], r['baterai'], r['foto_baterai'], r['beban'], r['foto_beban']) for i, r in enumerate(act['data_regulator'])]
        conn.executemany("INSERT INTO seismograph_regulator (laporan_id, urutan, panel, foto_panel_path, baterai, foto_baterai_path, beban, foto_beban_path) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", reg_data)
    
    if act.get('data_baterai'):
        # Ganti menjadi ini:
        bat_data = [(laporan_id, i, b['volt'], b['foto_volt']) for i, b in enumerate(act['data_baterai'])]
        conn.executemany("INSERT INTO seismograph_baterai (laporan_id, urutan, volt, foto_volt_path) VALUES (?, ?, ?, ?)", bat_data)
        
    return True, laporan_id 

@db_transaction
def save_laporan_preventif(conn, data):
    ts = _get_wib_now()
    c = conn.execute("INSERT INTO laporan (jenis_laporan, created_at, updated_at) VALUES (?, ?, ?)", (data['metadata']['tipe_laporan'], ts, ts))
    laporan_id = c.lastrowid
    
    info = data['info_umum']
    act = data['pelaksanaan']
    
    conn.execute("""
        INSERT INTO preventif_detail (
            laporan_id, no_spt, tanggal_spt, kode_site, nama_site, status, kerusakan, rekomendasi,
            clean_env, clean_eq, token, volt_sumber, volt_stab, volt_ups, volt_baterai_avg, baterai_detail, 
            ketahanan_ups, ping_modem, ping_digitizer, ping_display, ping_server, leveling, slmon
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (laporan_id, info['no_spt'], info['tanggal_spt'], info['kode_site'], info['nama_site'], info['status'], 
        info['kerusakan'], info['rekomendasi'], act['clean_env'], act['clean_eq'], act['token'],
        act['volt_sumber'], act['volt_stab'], act['volt_ups'], act['volt_baterai_avg'], act['baterai_detail'], 
        act['ketahanan_ups'], act['ping_modem'], act['ping_digitizer'], act['ping_display'], 
        act['ping_server'], act['leveling'], act['slmon']))
    
    _insert_child_petugas(conn, laporan_id, data.get('petugas'))
    _insert_child_checklist(conn, laporan_id, data.get('checklist_kondisi'))
    _insert_child_penggantian(conn, laporan_id, data.get('penggantian_alat'))
    return True, laporan_id 

@db_transaction
def save_laporan_umum(conn, data):
    ts = _get_wib_now()
    c = conn.execute("INSERT INTO laporan (jenis_laporan, file_surat_tugas_path, file_checklist_path, created_at, updated_at) VALUES (?, ?, ?, ?, ?)", ('WRSNG', data['file_surat_tugas'], data['file_checklist_kunjungan'], ts, ts))
    laporan_id = c.lastrowid
    
    conn.execute("INSERT INTO laporan_umum_detail (laporan_id, nomor_surat, kegiatan_utama, tempat, waktu, raw_date) VALUES (?, ?, ?, ?, ?, ?)", 
                 (laporan_id, data['nomor_surat'], data['kegiatan_utama'], data['tempat'], data['waktu'], data['raw_date']))
    
    _insert_child_petugas(conn, laporan_id, data.get('petugas'))
    _insert_child_penggantian(conn, laporan_id, data.get('penggantian_alat'))
    _insert_child_dokumentasi(conn, laporan_id, data.get('dokumentasi_peralatan'), 'peralatan')
    _insert_child_dokumentasi(conn, laporan_id, data.get('dokumentasi_kegiatan'), 'kegiatan')
    
    if data.get('kegiatan_pemeliharaan'):
        k_data = [(laporan_id, i, k['title'], k['description']) for i, k in enumerate(data['kegiatan_pemeliharaan'])]
        conn.executemany("INSERT INTO laporan_umum_kegiatan (laporan_id, urutan, title, description) VALUES (?, ?, ?, ?)", k_data)
    return True, laporan_id

@db_transaction
def update_laporan_pdf_path(conn, laporan_id, pdf_path):
    ts = _get_wib_now()
    conn.execute("UPDATE laporan SET file_pdf_path = ?, updated_at = ? WHERE laporan_id = ?", (pdf_path, ts, laporan_id))
    return True

@db_transaction
def delete_laporan_by_id(conn, laporan_id):
    c = conn.execute("DELETE FROM laporan WHERE laporan_id = ?", (laporan_id,))
    return c.rowcount > 0

# ==============================================================================
# 5. DATA RETRIEVAL (Read Operations)
# ==============================================================================

@db_query
def get_all_laporan_history(conn):
    query = """
        SELECT 
            l.laporan_id, l.jenis_laporan, l.created_at, l.updated_at, l.file_pdf_path,
            COALESCE(lud.nomor_surat, pd.kode_site, s.kode_stasiun, 'Laporan #' || l.laporan_id) AS display_name,
            COALESCE(lud.tempat, pd.nama_site, s.nama_stasiun, 'Lokasi Tidak Diketahui') AS lokasi
        FROM laporan l
        LEFT JOIN laporan_umum_detail lud ON l.laporan_id = lud.laporan_id
        LEFT JOIN preventif_detail pd ON l.laporan_id = pd.laporan_id
        LEFT JOIN seismograph_detail sd ON l.laporan_id = sd.laporan_id
        LEFT JOIN stasiun s ON sd.stasiun_id = s.stasiun_id
        ORDER BY l.updated_at DESC;
    """
    return [dict(row) for row in conn.execute(query).fetchall()]

# --- [RESTORED] RIWAYAT PENGGANTIAN ---
@db_query
def get_all_riwayat_penggantian(conn):
    query = """
        SELECT 
            lp.penggantian_id, lp.nama_alat, lp.merk_type, lp.jumlah,
            lp.sn_baru, lp.sn_lama, l.created_at as tanggal, l.jenis_laporan,
            COALESCE(s.nama_stasiun, pd.nama_site, lud.tempat, 'Lokasi Tidak Diketahui') AS lokasi
        FROM laporan_penggantian lp
        JOIN laporan l ON lp.laporan_id = l.laporan_id
        LEFT JOIN seismograph_detail sd ON l.laporan_id = sd.laporan_id
        LEFT JOIN stasiun s ON sd.stasiun_id = s.stasiun_id
        LEFT JOIN preventif_detail pd ON l.laporan_id = pd.laporan_id
        LEFT JOIN laporan_umum_detail lud ON l.laporan_id = lud.laporan_id
        ORDER BY l.created_at DESC;
    """
    return [dict(row) for row in conn.execute(query).fetchall()]

@db_query
def get_all_photos(conn):
    # Map Laporan ID -> Nama Lokasi
    map_query = """
        SELECT l.laporan_id,
            COALESCE(lud.tempat, pd.nama_site, s.nama_stasiun, 'Lokasi Tidak Diketahui') as nama_lokasi
        FROM laporan l
        LEFT JOIN laporan_umum_detail lud ON l.laporan_id = lud.laporan_id
        LEFT JOIN preventif_detail pd ON l.laporan_id = pd.laporan_id
        LEFT JOIN seismograph_detail sd ON l.laporan_id = sd.laporan_id
        LEFT JOIN stasiun s ON sd.stasiun_id = s.stasiun_id
    """
    lokasi_map = {row['laporan_id']: row['nama_lokasi'] for row in conn.execute(map_query).fetchall()}

    photos = []
    photo_sources = [
        "SELECT c.foto_sebelum_path as file_path, l.jenis_laporan, 'sebelum' as kategori, c.item_key as keterangan, l.laporan_id, l.created_at FROM checklist_kondisi c JOIN laporan l ON c.laporan_id = l.laporan_id WHERE c.foto_sebelum_path IS NOT NULL AND c.foto_sebelum_path != ''",
        "SELECT c.foto_sesudah_path as file_path, l.jenis_laporan, 'sesudah' as kategori, c.item_key as keterangan, l.laporan_id, l.created_at FROM checklist_kondisi c JOIN laporan l ON c.laporan_id = l.laporan_id WHERE c.foto_sesudah_path IS NOT NULL AND c.foto_sesudah_path != ''",
        "SELECT d.file_path, l.jenis_laporan, 'dokumentasi' as kategori, d.judul as keterangan, l.laporan_id, l.created_at FROM dokumentasi d JOIN laporan l ON d.laporan_id = l.laporan_id WHERE d.file_path IS NOT NULL AND d.file_path != ''",
        "SELECT sd.foto_digitizer_path as file_path, 'Seismograph' as jenis_laporan, 'digitizer' as kategori, 'Foto Digitizer' as keterangan, l.laporan_id, l.created_at FROM seismograph_detail sd JOIN laporan l ON sd.laporan_id = l.laporan_id WHERE sd.foto_digitizer_path IS NOT NULL AND sd.foto_digitizer_path != ''",
    ]
    
    extra_seismo_queries = [
        ("seismograph_regulator", "foto_panel_path", "panel", "Foto Panel"),
        ("seismograph_regulator", "foto_baterai_path", "baterai", "Foto Baterai"),
        ("seismograph_regulator", "foto_beban_path", "baterai", "Foto Beban"),
        ("seismograph_baterai", "foto_volt_path", "volt", "Foto Volt"),
    ]
    
    for tbl, col, cat, ket in extra_seismo_queries:
        q = f"SELECT t.{col} as file_path, 'Seismograph' as jenis_laporan, '{cat}' as kategori, '{ket}' as keterangan, l.laporan_id, l.created_at FROM {tbl} t JOIN laporan l ON t.laporan_id = l.laporan_id WHERE t.{col} IS NOT NULL AND t.{col} != ''"
        photo_sources.append(q)

    for q in photo_sources:
        for row in conn.execute(q):
            photos.append({
                'file_path': row['file_path'],
                'jenis_laporan': row['jenis_laporan'],
                'kategori': row['kategori'],
                'keterangan': row['keterangan'],
                'lokasi': lokasi_map.get(row['laporan_id'], '-'),
                'tanggal': row['created_at'],
                'laporan_id': row['laporan_id']
            })
    photos.sort(key=lambda x: x['tanggal'] if x['tanggal'] else '', reverse=True)
    return photos

@db_query
def get_laporan_seismo_for_edit(conn, laporan_id):
    c = conn.cursor()
    c.execute("""SELECT l.*, sd.*, s.nama_upt, s.nama_stasiun, s.kode_stasiun, s.koordinat, s.alamat, s.tgl_instalasi, s.status_stasiun, k.nama_kontak, k.no_hp 
                 FROM laporan l JOIN seismograph_detail sd ON l.laporan_id = sd.laporan_id 
                 LEFT JOIN stasiun s ON sd.stasiun_id = s.stasiun_id 
                 LEFT JOIN kontak k ON s.kontak_id = k.kontak_id 
                 WHERE l.laporan_id = ?""", (laporan_id,))
    row = c.fetchone()
    if not row: return None
    data = dict(row)
    data['petugas'] = _get_petugas_by_laporan(conn, laporan_id)
    data['checklist_kondisi'] = _get_checklist_by_laporan(conn, laporan_id)
    data['penggantian_alat'] = _get_penggantian_by_laporan(conn, laporan_id)
    
    data['data_regulator'] = [dict(r) for r in conn.execute("SELECT * FROM seismograph_regulator WHERE laporan_id = ? ORDER BY urutan", (laporan_id,))]
    data['data_baterai'] = [dict(r) for r in conn.execute("SELECT * FROM seismograph_baterai WHERE laporan_id = ? ORDER BY urutan", (laporan_id,))]
    return data

@db_query
def get_laporan_preventif_for_edit(conn, laporan_id):
    row = conn.execute("SELECT * FROM laporan l JOIN preventif_detail pd ON l.laporan_id = pd.laporan_id WHERE l.laporan_id = ?", (laporan_id,)).fetchone()
    if not row: return None
    data = dict(row)
    data['petugas'] = _get_petugas_by_laporan(conn, laporan_id)
    data['checklist_kondisi'] = _get_checklist_by_laporan(conn, laporan_id)
    data['penggantian_alat'] = _get_penggantian_by_laporan(conn, laporan_id)
    return data

@db_query
def get_laporan_umum_for_edit(conn, laporan_id):
    row = conn.execute("SELECT * FROM laporan l JOIN laporan_umum_detail lud ON l.laporan_id = lud.laporan_id WHERE l.laporan_id = ?", (laporan_id,)).fetchone()
    if not row: return None
    data = dict(row)
    data['petugas'] = _get_petugas_by_laporan(conn, laporan_id)
    data['penggantian_alat'] = _get_penggantian_by_laporan(conn, laporan_id)
    data['kegiatan_pemeliharaan'] = [dict(r) for r in conn.execute("SELECT * FROM laporan_umum_kegiatan WHERE laporan_id = ? ORDER BY urutan", (laporan_id,))]
    
    docs = [dict(r) for r in conn.execute("SELECT * FROM dokumentasi WHERE laporan_id = ? ORDER BY urutan", (laporan_id,))]
    data['dokumentasi_peralatan'] = [d for d in docs if d['kategori'] == 'peralatan']
    data['dokumentasi_kegiatan'] = [d for d in docs if d['kategori'] == 'kegiatan']
    return data

# ==============================================================================
# 6. WRAPPERS (To maintain compatibility with db_updater)
# ==============================================================================
@db_transaction
def update_laporan_umum(conn, laporan_id, data):
    return db_updater.update_laporan_umum(conn, laporan_id, data)

@db_transaction
def update_laporan_preventif(conn, laporan_id, data):
    return db_updater.update_laporan_preventif(conn, laporan_id, data)

@db_transaction
def update_laporan_seismo(conn, laporan_id, data, stasiun_id):
    return db_updater.update_laporan_seismo(conn, laporan_id, data, stasiun_id)# File: services/db_service.py

import sqlite3
import functools
import datetime
from typing import List, Dict

# Import dari database.py untuk menghindari duplikasi logika koneksi
from .database import get_db_connection
# Import db_updater untuk operasi update yang kompleks
from . import db_updater

# ==============================================================================
# 1. DECORATORS (Connection & Error Handling)
# ==============================================================================

def db_query(func):
    """Decorator untuk operasi Read (SELECT). Otomatis close koneksi."""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        conn = None
        try:
            conn = get_db_connection() # Menggunakan factory pusat
            if conn is None: raise sqlite3.Error("Failed to get DB connection")
            return func(conn, *args, **kwargs)
        except sqlite3.Error as e:
            print(f"[DB Query Error] {func.__name__}: {e}")
            return [] 
        finally:
            if conn: conn.close()
    return wrapper

def db_transaction(func):
    """Decorator untuk operasi Write (INSERT/UPDATE/DELETE). Otomatis Commit/Rollback."""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        conn = None
        try:
            conn = get_db_connection()
            if conn is None: raise sqlite3.Error("Failed to get DB connection")
            result = func(conn, *args, **kwargs)
            conn.commit()
            return result
        except sqlite3.Error as e:
            print(f"[DB Transaction Error] {func.__name__}: {e}")
            if conn: conn.rollback() 
            return None 
        finally:
            if conn: conn.close()
    return wrapper

# ==============================================================================
# 2. INTERNAL HELPER FUNCTIONS
# ==============================================================================

def _get_wib_now():
    return datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')

def _insert_child_petugas(conn, laporan_id: int, petugas_list: List[Dict]):
    if not petugas_list: return
    # Hapus duplikasi berdasarkan ID
    unique_petugas = {p['petugas_id']: p for p in petugas_list}.values()
    data = [(laporan_id, p['petugas_id'], i) for i, p in enumerate(unique_petugas)]
    conn.executemany("INSERT INTO laporan_petugas (laporan_id, petugas_id, urutan) VALUES (?, ?, ?)", data)

def _insert_child_checklist(conn, laporan_id: int, checklist: Dict):
    if not checklist: return
    data = []
    for key, item in checklist.items():
        data.append((
            laporan_id, key, 
            item.get('kondisi_sebelum'), item.get('foto_sebelum_path'), 
            item.get('kondisi_sesudah'), item.get('foto_sesudah_path')
        ))
    conn.executemany("INSERT INTO checklist_kondisi (laporan_id, item_key, kondisi_sebelum, foto_sebelum_path, kondisi_sesudah, foto_sesudah_path) VALUES (?, ?, ?, ?, ?, ?)", data)

def _insert_child_penggantian(conn, laporan_id: int, data_list: List[Dict]):
    if not data_list: return
    data = [(
        laporan_id, p.get('suku_cadang_id'), p['nama_alat'], p.get('merk_type', '-'), 
        p.get('jumlah', 1), p.get('sn_baru'), p.get('sn_lama'), p.get('keterangan')
    ) for p in data_list]
    conn.executemany("INSERT INTO laporan_penggantian (laporan_id, suku_cadang_id, nama_alat, merk_type, jumlah, sn_baru, sn_lama, keterangan) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", data)

def _insert_child_dokumentasi(conn, laporan_id: int, data_list: List[Dict], kategori: str):
    if not data_list: return
    data = [(laporan_id, kategori, d.get('title', d.get('judul')), d.get('path', d.get('file_path')), i) for i, d in enumerate(data_list)]
    conn.executemany("INSERT INTO dokumentasi (laporan_id, kategori, judul, file_path, urutan) VALUES (?, ?, ?, ?, ?)", data)

# ==============================================================================
# 3. MASTER DATA OPERATIONS
# ==============================================================================

@db_query
def get_all_petugas(conn):
    return [dict(row) for row in conn.execute("SELECT petugas_id, nama, nip FROM petugas WHERE is_active = 1 ORDER BY nama").fetchall()]

@db_transaction
def add_petugas(conn, nama, nip):
    c = conn.cursor()
    c.execute("SELECT * FROM petugas WHERE nama = ? AND (nip = ? OR (nip IS NULL AND ? IS NULL))", (nama, nip, nip))
    existing = c.fetchone()
    if existing:
        if not existing['is_active']:
            c.execute("UPDATE petugas SET is_active = 1 WHERE petugas_id = ?", (existing['petugas_id'],))
        return dict(existing)
    else:
        c.execute("INSERT INTO petugas (nama, nip) VALUES (?, ?)", (nama, nip))
        return {"petugas_id": c.lastrowid, "nama": nama, "nip": nip}

@db_query
def get_all_stasiun(conn):
    return [dict(row) for row in conn.execute("SELECT s.*, k.nama_kontak, k.no_hp FROM stasiun s LEFT JOIN kontak k ON s.kontak_id = k.kontak_id WHERE s.is_active = 1 ORDER BY s.kode_stasiun").fetchall()]

@db_transaction
def add_stasiun_if_not_exist(conn, kode_site, nama_site):
    kode_site = kode_site.strip()
    if not kode_site: return False, None
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO stasiun (kode_stasiun, nama_stasiun, is_active) VALUES (?, ?, 1)", (kode_site, nama_site))
    c.execute("SELECT stasiun_id, kode_stasiun, nama_stasiun FROM stasiun WHERE kode_stasiun = ?", (kode_site,))
    row = c.fetchone()
    return True, dict(row) if row else None

@db_query
def get_all_suku_cadang(conn):
    return [dict(row) for row in conn.execute("SELECT suku_cadang_id, nama_alat, satuan FROM suku_cadang WHERE is_active = 1 ORDER BY nama_alat").fetchall()]

@db_query
def get_all_kontak(conn):
    return [dict(row) for row in conn.execute("SELECT kontak_id, nama_kontak, no_hp FROM kontak WHERE is_active = 1 ORDER BY nama_kontak").fetchall()]

@db_query
def get_all_lokasi(conn):
    return [dict(row) for row in conn.execute("SELECT lokasi_id, nama_lokasi FROM lokasi WHERE is_active = 1 ORDER BY nama_lokasi").fetchall()]

@db_transaction
def add_lokasi(conn, nama_lokasi):
    nama_clean = nama_lokasi.strip()
    if not nama_clean: return None 
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO lokasi (nama_lokasi) VALUES (?)", (nama_clean,))
    c.execute("SELECT * FROM lokasi WHERE nama_lokasi = ?", (nama_clean,))
    row = c.fetchone()
    return dict(row) if row else None

# ==============================================================================
# 4. REPORT SAVING (WRITE)
# ==============================================================================

@db_transaction
def save_laporan_seismo(conn, data, stasiun_id):
    ts = _get_wib_now()
    c = conn.execute("INSERT INTO laporan (jenis_laporan, created_at, updated_at) VALUES (?, ?, ?)", ('Seismograph', ts, ts))
    laporan_id = c.lastrowid
    
    info, act, rek = data['info_tugas'], data['kegiatan'], data['rekomendasi']
    
    conn.execute("""
        INSERT INTO seismograph_detail (
            laporan_id, stasiun_id, no_spt_seismo, tgl_pemeliharaan,
            clean_rumput, clean_laba, clean_parabola, clean_regulator, clean_baterai, 
            tegangan_pln, token_pln, -- <--- ADD THIS
            foto_digitizer_path, centering_bb, leveling_bb, leveling_acc, kabel, rekomendasi, catatan
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (laporan_id, stasiun_id, info['no_spt'], info['tgl_pemeliharaan'],
        act['clean_rumput'], act['clean_laba'], act['clean_parabola'], act['clean_regulator'], act['clean_baterai'],
        act['tegangan_pln'], act['token_pln'], # <--- ADD THIS
        act['foto_digitizer'], act['centering_bb'], act['leveling_bb'], act['leveling_acc'],
        act['kabel'], rek['rekomendasi'], rek['catatan']))

    _insert_child_petugas(conn, laporan_id, info.get('petugas'))
    _insert_child_checklist(conn, laporan_id, data.get('checklist_kondisi'))
    _insert_child_penggantian(conn, laporan_id, data.get('penggantian_alat'))

    if act.get('data_regulator'):
        reg_data = [(laporan_id, i, r['panel'], r['foto_panel'], r['baterai'], r['foto_baterai'], r['beban'], r['foto_beban']) for i, r in enumerate(act['data_regulator'])]
        conn.executemany("INSERT INTO seismograph_regulator (laporan_id, urutan, panel, foto_panel_path, baterai, foto_baterai_path, beban, foto_beban_path) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", reg_data)
    
    if act.get('data_baterai'):
        bat_data = [(laporan_id, i, b['volt'], b['foto_volt']) for i, b in enumerate(act['data_baterai'])]
        conn.executemany("INSERT INTO seismograph_baterai (laporan_id, urutan, volt, foto_volt_path) VALUES (?, ?, ?, ?)", bat_data)
        
    return True, laporan_id 

@db_transaction
def save_laporan_preventif(conn, data):
    ts = _get_wib_now()
    c = conn.execute("INSERT INTO laporan (jenis_laporan, created_at, updated_at) VALUES (?, ?, ?)", (data['metadata']['tipe_laporan'], ts, ts))
    laporan_id = c.lastrowid
    
    info, act = data['info_umum'], data['pelaksanaan']
    
    conn.execute("""INSERT INTO preventif_detail 
        (laporan_id, no_spt, tanggal_spt, kode_site, nama_site, status, kerusakan, rekomendasi, clean_env, clean_eq, token, volt_sumber, volt_stab, volt_ups, volt_baterai_avg, baterai_detail, ketahanan_ups, ping_modem, ping_digitizer, ping_display, ping_server, leveling, slmon) 
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (laporan_id, info['no_spt'], info['tanggal_spt'], info['kode_site'], info['nama_site'], info['status'], 
        info['kerusakan'], info['rekomendasi'], act['clean_env'], act['clean_eq'], act['token'],
        act['volt_sumber'], act['volt_stab'], act['volt_ups'], act['volt_baterai_avg'], act['baterai_detail'], 
        act['ketahanan_ups'], act['ping_modem'], act['ping_digitizer'], act['ping_display'], 
        act['ping_server'], act['leveling'], act['slmon']))
    
    _insert_child_petugas(conn, laporan_id, data.get('petugas'))
    _insert_child_checklist(conn, laporan_id, data.get('checklist_kondisi'))
    _insert_child_penggantian(conn, laporan_id, data.get('penggantian_alat'))
    return True, laporan_id 

@db_transaction
def save_laporan_umum(conn, data):
    ts = _get_wib_now()
    c = conn.execute("INSERT INTO laporan (jenis_laporan, file_surat_tugas_path, file_checklist_path, created_at, updated_at) VALUES (?, ?, ?, ?, ?)", ('WRSNG', data['file_surat_tugas'], data['file_checklist_kunjungan'], ts, ts))
    laporan_id = c.lastrowid
    
    conn.execute("INSERT INTO laporan_umum_detail (laporan_id, nomor_surat, kegiatan_utama, tempat, waktu, raw_date) VALUES (?, ?, ?, ?, ?, ?)", 
                 (laporan_id, data['nomor_surat'], data['kegiatan_utama'], data['tempat'], data['waktu'], data['raw_date']))
    
    _insert_child_petugas(conn, laporan_id, data.get('petugas'))
    _insert_child_penggantian(conn, laporan_id, data.get('penggantian_alat'))
    _insert_child_dokumentasi(conn, laporan_id, data.get('dokumentasi_peralatan'), 'peralatan')
    _insert_child_dokumentasi(conn, laporan_id, data.get('dokumentasi_kegiatan'), 'kegiatan')
    
    if data.get('kegiatan_pemeliharaan'):
        k_data = [(laporan_id, i, k['title'], k['description']) for i, k in enumerate(data['kegiatan_pemeliharaan'])]
        conn.executemany("INSERT INTO laporan_umum_kegiatan (laporan_id, urutan, title, description) VALUES (?, ?, ?, ?)", k_data)
    return True, laporan_id

@db_transaction
def update_laporan_pdf_path(conn, laporan_id, pdf_path):
    ts = _get_wib_now()
    conn.execute("UPDATE laporan SET file_pdf_path = ?, updated_at = ? WHERE laporan_id = ?", (pdf_path, ts, laporan_id))
    return True

@db_transaction
def delete_laporan_by_id(conn, laporan_id):
    c = conn.execute("DELETE FROM laporan WHERE laporan_id = ?", (laporan_id,))
    return c.rowcount > 0

# ==============================================================================
# 5. DATA RETRIEVAL (READ)
# ==============================================================================

@db_query
def get_all_laporan_history(conn):
    query = """
        SELECT l.laporan_id, l.jenis_laporan, l.created_at, l.updated_at, l.file_pdf_path,
            COALESCE(lud.nomor_surat, pd.kode_site, s.kode_stasiun, 'Laporan #' || l.laporan_id) AS display_name,
            COALESCE(lud.tempat, pd.nama_site, s.nama_stasiun, 'Lokasi Tidak Diketahui') AS lokasi,
            COALESCE(lud.raw_date, pd.tanggal_spt, sd.tgl_pemeliharaan, l.created_at) AS tanggal_pemeliharaan
        FROM laporan l
        LEFT JOIN laporan_umum_detail lud ON l.laporan_id = lud.laporan_id
        LEFT JOIN preventif_detail pd ON l.laporan_id = pd.laporan_id
        LEFT JOIN seismograph_detail sd ON l.laporan_id = sd.laporan_id
        LEFT JOIN stasiun s ON sd.stasiun_id = s.stasiun_id
        ORDER BY l.updated_at DESC;
    """
    return [dict(row) for row in conn.execute(query).fetchall()]

@db_query
def get_all_riwayat_penggantian(conn):
    query = """
        SELECT lp.penggantian_id, lp.nama_alat, lp.merk_type, lp.jumlah, lp.sn_baru, lp.sn_lama,
            l.created_at as tanggal, l.jenis_laporan, l.laporan_id, l.file_pdf_path,
            COALESCE(s.nama_stasiun, pd.nama_site, lud.tempat, 'Lokasi Tidak Diketahui') AS lokasi
        FROM laporan_penggantian lp
        JOIN laporan l ON lp.laporan_id = l.laporan_id
        LEFT JOIN seismograph_detail sd ON l.laporan_id = sd.laporan_id
        LEFT JOIN stasiun s ON sd.stasiun_id = s.stasiun_id
        LEFT JOIN preventif_detail pd ON l.laporan_id = pd.laporan_id
        LEFT JOIN laporan_umum_detail lud ON l.laporan_id = lud.laporan_id
        ORDER BY l.created_at DESC;
    """
    return [dict(row) for row in conn.execute(query).fetchall()]

@db_query
def get_all_photos(conn):
    # Kompleks query untuk galeri (tetap sama, hanya formatting)
    map_query = """
        SELECT l.laporan_id, COALESCE(lud.tempat, pd.nama_site, s.nama_stasiun, 'Lokasi Tidak Diketahui') as nama_lokasi
        FROM laporan l
        LEFT JOIN laporan_umum_detail lud ON l.laporan_id = lud.laporan_id
        LEFT JOIN preventif_detail pd ON l.laporan_id = pd.laporan_id
        LEFT JOIN seismograph_detail sd ON l.laporan_id = sd.laporan_id
        LEFT JOIN stasiun s ON sd.stasiun_id = s.stasiun_id
    """
    lokasi_map = {row['laporan_id']: row['nama_lokasi'] for row in conn.execute(map_query).fetchall()}

    photos = []
    # Kumpulan query union-like untuk mengambil semua path foto
    photo_sources = [
        "SELECT c.foto_sebelum_path as file_path, l.jenis_laporan, 'sebelum' as kategori, c.item_key as keterangan, l.laporan_id, l.created_at FROM checklist_kondisi c JOIN laporan l ON c.laporan_id = l.laporan_id WHERE c.foto_sebelum_path IS NOT NULL AND c.foto_sebelum_path != ''",
        "SELECT c.foto_sesudah_path as file_path, l.jenis_laporan, 'sesudah' as kategori, c.item_key as keterangan, l.laporan_id, l.created_at FROM checklist_kondisi c JOIN laporan l ON c.laporan_id = l.laporan_id WHERE c.foto_sesudah_path IS NOT NULL AND c.foto_sesudah_path != ''",
        "SELECT d.file_path, l.jenis_laporan, 'dokumentasi' as kategori, d.judul as keterangan, l.laporan_id, l.created_at FROM dokumentasi d JOIN laporan l ON d.laporan_id = l.laporan_id WHERE d.file_path IS NOT NULL AND d.file_path != ''",
        "SELECT sd.foto_digitizer_path as file_path, 'Seismograph' as jenis_laporan, 'digitizer' as kategori, 'Foto Digitizer' as keterangan, l.laporan_id, l.created_at FROM seismograph_detail sd JOIN laporan l ON sd.laporan_id = l.laporan_id WHERE sd.foto_digitizer_path IS NOT NULL AND sd.foto_digitizer_path != ''",
    ]
    extra_seismo_queries = [
        ("seismograph_regulator", "foto_panel_path", "panel", "Foto Panel"),
        ("seismograph_regulator", "foto_baterai_path", "baterai", "Foto Baterai"),
        ("seismograph_regulator", "foto_beban_path", "baterai", "Foto Beban"),
        ("seismograph_baterai", "foto_volt_path", "volt", "Foto Volt"),
    ]
    for tbl, col, cat, ket in extra_seismo_queries:
        q = f"SELECT t.{col} as file_path, 'Seismograph' as jenis_laporan, '{cat}' as kategori, '{ket}' as keterangan, l.laporan_id, l.created_at FROM {tbl} t JOIN laporan l ON t.laporan_id = l.laporan_id WHERE t.{col} IS NOT NULL AND t.{col} != ''"
        photo_sources.append(q)

    for q in photo_sources:
        for row in conn.execute(q):
            photos.append({
                'file_path': row['file_path'], 'jenis_laporan': row['jenis_laporan'],
                'kategori': row['kategori'], 'keterangan': row['keterangan'],
                'lokasi': lokasi_map.get(row['laporan_id'], '-'), 'tanggal': row['created_at'],
                'laporan_id': row['laporan_id']
            })
    photos.sort(key=lambda x: x['tanggal'] if x['tanggal'] else '', reverse=True)
    return photos

# --- EDIT GETTERS (Wrappers) ---
@db_query
def get_laporan_seismo_for_edit(conn, laporan_id):
    c = conn.cursor()
    c.execute("""SELECT l.*, sd.*, s.nama_upt, s.nama_stasiun, s.kode_stasiun, s.koordinat, s.alamat, s.tgl_instalasi, s.status_stasiun, k.nama_kontak, k.no_hp 
                 FROM laporan l JOIN seismograph_detail sd ON l.laporan_id = sd.laporan_id 
                 LEFT JOIN stasiun s ON sd.stasiun_id = s.stasiun_id 
                 LEFT JOIN kontak k ON s.kontak_id = k.kontak_id 
                 WHERE l.laporan_id = ?""", (laporan_id,))
    row = c.fetchone()
    if not row: return None
    data = dict(row)
    data['petugas'] = [dict(r) for r in c.execute("SELECT p.petugas_id, p.nama, p.nip FROM laporan_petugas lp JOIN petugas p ON lp.petugas_id = p.petugas_id WHERE lp.laporan_id = ? ORDER BY lp.urutan", (laporan_id,)).fetchall()]
    data['checklist_kondisi'] = {r['item_key']: dict(r) for r in c.execute("SELECT * FROM checklist_kondisi WHERE laporan_id = ?", (laporan_id,)).fetchall()}
    data['penggantian_alat'] = [dict(r) for r in c.execute("SELECT * FROM laporan_penggantian WHERE laporan_id = ?", (laporan_id,)).fetchall()]
    data['data_regulator'] = [dict(r) for r in c.execute("SELECT * FROM seismograph_regulator WHERE laporan_id = ? ORDER BY urutan", (laporan_id,)).fetchall()]
    data['data_baterai'] = [dict(r) for r in c.execute("SELECT * FROM seismograph_baterai WHERE laporan_id = ? ORDER BY urutan", (laporan_id,)).fetchall()]
    return data

@db_query
def get_laporan_preventif_for_edit(conn, laporan_id):
    row = conn.execute("SELECT * FROM laporan l JOIN preventif_detail pd ON l.laporan_id = pd.laporan_id WHERE l.laporan_id = ?", (laporan_id,)).fetchone()
    if not row: return None
    data = dict(row)
    c = conn.cursor()
    data['petugas'] = [dict(r) for r in c.execute("SELECT p.petugas_id, p.nama, p.nip FROM laporan_petugas lp JOIN petugas p ON lp.petugas_id = p.petugas_id WHERE lp.laporan_id = ? ORDER BY lp.urutan", (laporan_id,)).fetchall()]
    data['checklist_kondisi'] = {r['item_key']: dict(r) for r in c.execute("SELECT * FROM checklist_kondisi WHERE laporan_id = ?", (laporan_id,)).fetchall()}
    data['penggantian_alat'] = [dict(r) for r in c.execute("SELECT * FROM laporan_penggantian WHERE laporan_id = ?", (laporan_id,)).fetchall()]
    return data

@db_query
def get_laporan_umum_for_edit(conn, laporan_id):
    row = conn.execute("SELECT * FROM laporan l JOIN laporan_umum_detail lud ON l.laporan_id = lud.laporan_id WHERE l.laporan_id = ?", (laporan_id,)).fetchone()
    if not row: return None
    data = dict(row)
    c = conn.cursor()
    data['petugas'] = [dict(r) for r in c.execute("SELECT p.petugas_id, p.nama, p.nip FROM laporan_petugas lp JOIN petugas p ON lp.petugas_id = p.petugas_id WHERE lp.laporan_id = ? ORDER BY lp.urutan", (laporan_id,)).fetchall()]
    data['penggantian_alat'] = [dict(r) for r in c.execute("SELECT * FROM laporan_penggantian WHERE laporan_id = ?", (laporan_id,)).fetchall()]
    data['kegiatan_pemeliharaan'] = [dict(r) for r in c.execute("SELECT * FROM laporan_umum_kegiatan WHERE laporan_id = ? ORDER BY urutan", (laporan_id,)).fetchall()]
    docs = [dict(r) for r in c.execute("SELECT * FROM dokumentasi WHERE laporan_id = ? ORDER BY urutan", (laporan_id,)).fetchall()]
    data['dokumentasi_peralatan'] = [d for d in docs if d['kategori'] == 'peralatan']
    data['dokumentasi_kegiatan'] = [d for d in docs if d['kategori'] == 'kegiatan']
    return data

# ==============================================================================
# 6. WRAPPERS (To maintain compatibility)
# ==============================================================================
@db_transaction
def update_laporan_umum(conn, laporan_id, data):
    return db_updater.update_laporan_umum(conn, laporan_id, data)

@db_transaction
def update_laporan_preventif(conn, laporan_id, data):
    return db_updater.update_laporan_preventif(conn, laporan_id, data)

@db_transaction
def update_laporan_seismo(conn, laporan_id, data, stasiun_id):
    return db_updater.update_laporan_seismo(conn, laporan_id, data, stasiun_id)