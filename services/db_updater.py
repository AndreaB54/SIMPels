# File: services/db_updater.py

import sqlite3
import datetime
from typing import Dict, Any, List

# ==============================================================================
# 1. INTERNAL HELPERS (Private)
# ==============================================================================

def _get_current_timestamp():
    """Mengembalikan waktu saat ini (Local Time)."""
    return datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')

def _clear_child_data(conn, laporan_id: int):
    """
    Menghapus data relasi (anak) sebelum insert ulang.
    Strategi: Delete All -> Insert New (Mencegah duplikasi/orphan data).
    """
    tables = [
        "laporan_petugas", 
        "checklist_kondisi", 
        "laporan_penggantian",
    ]
    for table in tables:
        conn.execute(f"DELETE FROM {table} WHERE laporan_id = ?", (laporan_id,))

def _insert_petugas(conn, laporan_id: int, petugas_list: List[Dict]):
    if not petugas_list: return
    # Hapus duplikasi di list input (jika ada)
    unique_ids = set()
    clean_data = []
    for i, p in enumerate(petugas_list):
        pid = p['petugas_id']
        if pid not in unique_ids:
            clean_data.append((laporan_id, pid, i))
            unique_ids.add(pid)
            
    conn.executemany("INSERT INTO laporan_petugas (laporan_id, petugas_id, urutan) VALUES (?, ?, ?)", clean_data)

def _insert_checklist(conn, laporan_id: int, checklist: Dict):
    if not checklist: return
    data = []
    for key, item in checklist.items():
        data.append((
            laporan_id, key, 
            item.get('kondisi_sebelum'), item.get('foto_sebelum_path'), 
            item.get('kondisi_sesudah'), item.get('foto_sesudah_path')
        ))
    conn.executemany("INSERT INTO checklist_kondisi (laporan_id, item_key, kondisi_sebelum, foto_sebelum_path, kondisi_sesudah, foto_sesudah_path) VALUES (?, ?, ?, ?, ?, ?)", data)

def _insert_penggantian_alat(conn, laporan_id: int, data_list: List[Dict]):
    if not data_list: return
    data = [(
        laporan_id, 
        p.get('suku_cadang_id'), 
        p.get('nama_alat'), 
        p.get('merk_type', '-'),  # Kolom Baru v5.0
        p.get('jumlah', 1), 
        p.get('sn_baru'), 
        p.get('sn_lama'), 
        p.get('keterangan')
    ) for p in data_list]
    
    conn.executemany("""
        INSERT INTO laporan_penggantian 
        (laporan_id, suku_cadang_id, nama_alat, merk_type, jumlah, sn_baru, sn_lama, keterangan) 
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, data)

def _insert_dokumentasi(conn, laporan_id: int, data_list: List[Dict], kategori: str):
    if not data_list: return
    data = [(laporan_id, kategori, d.get('title', d.get('judul')), d.get('path', d.get('file_path')), i) for i, d in enumerate(data_list)]
    conn.executemany("INSERT INTO dokumentasi (laporan_id, kategori, judul, file_path, urutan) VALUES (?, ?, ?, ?, ?)", data)

def _update_stasiun_metadata_updater(conn, stasiun_id, info_stasiun):
    """
    [CRITICAL] Mengupdate master data stasiun jika ada perubahan detail (Alamat/Koordinat)
    saat user mengedit laporan Seismograph.
    """
    if not stasiun_id or not info_stasiun: return

    # Cek/Update Kontak
    kontak_id = None
    nama_kontak = info_stasiun.get('kontak_person', '').strip()
    no_hp = info_stasiun.get('kontak_hp', '').strip()
    
    if nama_kontak:
        c = conn.execute("SELECT kontak_id FROM kontak WHERE nama_kontak = ?", (nama_kontak,))
        row = c.fetchone()
        if row:
            kontak_id = row[0]
            if no_hp: # Update nomor HP jika ada perubahan
                conn.execute("UPDATE kontak SET no_hp = ? WHERE kontak_id = ?", (no_hp, kontak_id))
        else:
            c.execute("INSERT INTO kontak (nama_kontak, no_hp) VALUES (?, ?)", (nama_kontak, no_hp))
            kontak_id = c.lastrowid

    # Update Stasiun Master
    query = """
        UPDATE stasiun SET 
            nama_upt = ?, nama_stasiun = ?, koordinat = ?, 
            alamat = ?, tgl_instalasi = ?, status_stasiun = ?,
            kontak_id = ?, is_active = 1
        WHERE stasiun_id = ?
    """
    conn.execute(query, (
        info_stasiun.get('nama_upt'),
        info_stasiun.get('nama_stasiun'),
        info_stasiun.get('koordinat'),
        info_stasiun.get('alamat'),
        info_stasiun.get('tgl_instalasi'),
        info_stasiun.get('status_stasiun'),
        kontak_id,
        stasiun_id
    ))

# ==============================================================================
# 2. UPDATE FUNCTIONS (Public - Called by db_service)
# ==============================================================================

def update_laporan_umum(conn, laporan_id: int, data: Dict[str, Any]):
    """Update data Laporan WRSNG."""
    # 1. Bersihkan Data Lama (Child)
    _clear_child_data(conn, laporan_id)
    conn.execute("DELETE FROM laporan_umum_kegiatan WHERE laporan_id = ?", (laporan_id,))
    conn.execute("DELETE FROM dokumentasi WHERE laporan_id = ?", (laporan_id,))

    # 2. Insert Ulang Data Anak
    _insert_petugas(conn, laporan_id, data.get('petugas'))
    _insert_penggantian_alat(conn, laporan_id, data.get('penggantian_alat'))
    _insert_dokumentasi(conn, laporan_id, data.get('dokumentasi_peralatan'), 'peralatan')
    _insert_dokumentasi(conn, laporan_id, data.get('dokumentasi_kegiatan'), 'kegiatan')

    if data.get('kegiatan_pemeliharaan'):
        k_data = [(laporan_id, i, k['title'], k['description']) for i, k in enumerate(data['kegiatan_pemeliharaan'])]
        conn.executemany("INSERT INTO laporan_umum_kegiatan (laporan_id, urutan, title, description) VALUES (?, ?, ?, ?)", k_data)

    # 3. Update Tabel Utama & Detail
    conn.execute("""
        UPDATE laporan_umum_detail 
        SET nomor_surat=?, kegiatan_utama=?, tempat=?, waktu=?, raw_date=? 
        WHERE laporan_id=?
    """, (data['nomor_surat'], data['kegiatan_utama'], data['tempat'], data['waktu'], data['raw_date'], laporan_id))

    ts = _get_current_timestamp()
    conn.execute("""
        UPDATE laporan 
        SET file_surat_tugas_path=?, file_checklist_path=?, updated_at=? 
        WHERE laporan_id=?
    """, (data['file_surat_tugas'], data['file_checklist_kunjungan'], ts, laporan_id))
    
    return True, laporan_id


def update_laporan_preventif(conn, laporan_id: int, data: Dict[str, Any]):
    """Update data Laporan Preventif (Site/Warning Receiver)."""
    info = data['info_umum']
    act = data['pelaksanaan']

    # 1. Bersihkan Data Lama
    _clear_child_data(conn, laporan_id)

    # 2. Insert Ulang Data Anak
    _insert_petugas(conn, laporan_id, data.get('petugas'))
    _insert_checklist(conn, laporan_id, data.get('checklist_kondisi'))
    _insert_penggantian_alat(conn, laporan_id, data.get('penggantian_alat'))

    # 3. Update Detail
    query_detail = """
        UPDATE preventif_detail SET 
            no_spt=?, tanggal_spt=?, kode_site=?, nama_site=?, status=?, kerusakan=?, rekomendasi=?,
            clean_env=?, clean_eq=?, token=?, volt_sumber=?, volt_stab=?, volt_ups=?, volt_baterai_avg=?, baterai_detail=?, 
            ketahanan_ups=?, ping_modem=?, ping_digitizer=?, ping_display=?, ping_server=?, leveling=?, slmon=? 
        WHERE laporan_id = ?
    """
    conn.execute(query_detail, (
        info['no_spt'], info['tanggal_spt'], info['kode_site'], info['nama_site'], info['status'], info['kerusakan'], info['rekomendasi'],
        act['clean_env'], act['clean_eq'], act['token'], act['volt_sumber'], act['volt_stab'], act['volt_ups'],
        act['volt_baterai_avg'], act['baterai_detail'], act['ketahanan_ups'], act['ping_modem'], act['ping_digitizer'], 
        act['ping_display'], act['ping_server'], act['leveling'], act['slmon'], laporan_id
    ))

    # 4. Update Timestamp
    ts = _get_current_timestamp()
    conn.execute("UPDATE laporan SET updated_at=? WHERE laporan_id=?", (ts, laporan_id))
    
    return True, laporan_id


def update_laporan_seismo(conn, laporan_id: int, data: Dict[str, Any], stasiun_id: int):
    """Update data Laporan Seismograph."""
    info_tugas = data['info_tugas']
    act = data['kegiatan']
    rek = data['rekomendasi']

    # 1. Update Metadata Stasiun Master (Penting!)
    _update_stasiun_metadata_updater(conn, stasiun_id, data.get('info_stasiun'))

    # 2. Bersihkan Data Lama (General + Specific)
    _clear_child_data(conn, laporan_id)
    conn.execute("DELETE FROM seismograph_regulator WHERE laporan_id = ?", (laporan_id,))
    conn.execute("DELETE FROM seismograph_baterai WHERE laporan_id = ?", (laporan_id,))

    # 3. Insert Ulang Data Anak Common
    _insert_petugas(conn, laporan_id, info_tugas.get('petugas')) 
    _insert_checklist(conn, laporan_id, data.get('checklist_kondisi'))
    _insert_penggantian_alat(conn, laporan_id, data.get('penggantian_alat'))

    # 4. Insert Ulang Data Anak Specific
    if act.get('data_regulator'):
        reg_data = [(laporan_id, i, r['panel'], r['foto_panel'], r['baterai'], r['foto_baterai'], r['beban'], r['foto_beban']) for i, r in enumerate(act['data_regulator'])]
        conn.executemany("INSERT INTO seismograph_regulator (laporan_id, urutan, panel, foto_panel_path, baterai, foto_baterai_path, beban, foto_beban_path) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", reg_data)
    
    if act.get('data_baterai'):
        bat_data = [(laporan_id, i, b['volt'], b['foto_volt']) for i, b in enumerate(act['data_baterai'])]
        conn.executemany("INSERT INTO seismograph_baterai (laporan_id, urutan, volt, foto_volt_path) VALUES (?, ?, ?, ?)", bat_data)

    # 5. Update Detail Utama
    query_detail = """
        UPDATE seismograph_detail SET 
            stasiun_id=?, no_spt_seismo=?, tgl_pemeliharaan=?, 
            clean_rumput=?, clean_laba=?, clean_parabola=?, clean_regulator=?, clean_baterai=?,
            tegangan_pln=?, token_pln=?, -- <--- ADD THIS
            foto_digitizer_path=?, centering_bb=?, leveling_bb=?, leveling_acc=?, kabel=?, 
            rekomendasi=?, catatan=? 
        WHERE laporan_id = ?
    """
    conn.execute(query_detail, (
        stasiun_id, info_tugas['no_spt'], info_tugas['tgl_pemeliharaan'], 
        act['clean_rumput'], act['clean_laba'], act['clean_parabola'], act['clean_regulator'], act['clean_baterai'],
        act['tegangan_pln'], act['token_pln'], # <--- ADD THIS
        act['foto_digitizer'], act['centering_bb'], act['leveling_bb'], act['leveling_acc'], act['kabel'], 
        rek['rekomendasi'], rek['catatan'], laporan_id
    ))
    
    # 6. Update Timestamp
    ts = _get_current_timestamp()
    conn.execute("UPDATE laporan SET updated_at=? WHERE laporan_id=?", (ts, laporan_id))
    
    return True, laporan_id