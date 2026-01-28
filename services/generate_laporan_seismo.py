# File: services/generate_laporan_seismo.py

import os
import tempfile
from tkinter import messagebox
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY, TA_RIGHT
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.pagesizes import A4
from datetime import datetime
import locale

# --- Refactor: Import dari Utils ---
from services.utils import get_resource_path

# Path Kop Surat menggunakan utility terpusat
KOP_SURAT_PATH = get_resource_path(os.path.join('assets', 'kop_bmkg.jpg'))


class GenerateLaporanSeismo:
    """
    Kelas ini mengambil data laporan (dictionary) dan mengubahnya menjadi PDF
    menggunakan ReportLab, lengkap dengan styling, tabel, dan header/footer.
    """
    
    def __init__(self, file_path, data):
        """Inisialisasi generator laporan."""
        self.file_path = file_path # Path output PDF
        self.data = data           # Data (dict) dari controller
        self.story = []            # List elemen (flowables) yang akan dirender ReportLab
        self.styles = getSampleStyleSheet()
        
        # Pengaturan margin dokumen
        self.left_margin = 2 * cm
        self.right_margin = 2 * cm
        self.top_margin = 4.5 * cm  # Margin atas besar untuk ruang kop surat
        self.bottom_margin = 2 * cm
        # Lebar area konten yang dapat digunakan (A4_width - margins)
        self.doc_width = A4[0] - self.left_margin - self.right_margin
        
        # Digunakan untuk sistem 'Page X of Y' (dihitung di pass pertama)
        self.total_pages = 0
        
        self._setup_locale()   # Set locale Indonesia untuk tanggal
        self._setup_styles()   # Definisikan style paragraf kustom

    def _setup_locale(self):
        """Mengatur locale Python ke Indonesia (id_ID) untuk format tanggal."""
        try:
            locale.setlocale(locale.LC_TIME, 'id_ID.UTF-8') # Linux/macOS
        except locale.Error:
            try: 
                locale.setlocale(locale.LC_TIME, 'Indonesian_Indonesia') # Fallback Windows
            except locale.Error: 
                print("Peringatan: Locale Indonesia tidak ditemukan. Menggunakan locale default.")

    def _format_tanggal(self, date_str):
        """
        Helper untuk memformat tanggal.
        Menerima format 'YYYY-MM-DD' atau 'DD-MM-YYYY'.
        Mengembalikan 'Hari, dd Bulan YYYY'.
        """
        if not date_str:
            return "-"
            
        date_obj = None
        try:
            # Coba format YYYY-MM-DD (dari database)
            date_obj = datetime.strptime(date_str, "%Y-m-%d")
        except ValueError:
            try:
                # Coba format DD-MM-YYYY (dari datepicker UI)
                date_obj = datetime.strptime(date_str, "%d-%m-%Y")
            except ValueError:
                return date_str # Gagal parse, kembalikan string asli
        
        # Format ke 'Selasa, 11 November 2025'
        return date_obj.strftime("%A, %d %B %Y").title()

    def _setup_styles(self):
        """Mendefinisikan dan mendaftarkan style Paragraph kustom."""
        
        # 1. Styles Judul
        self.styles.add(ParagraphStyle(
            name='Title1', parent=self.styles['h1'], fontName='Times-Bold',
            fontSize=14, alignment=TA_CENTER, spaceAfter=6, spaceBefore=10
        ))
        self.styles.add(ParagraphStyle(
            name='Title2', parent=self.styles['h1'], fontName='Times-Bold',
            fontSize=13, alignment=TA_CENTER, spaceAfter=20
        ))
        self.styles.add(ParagraphStyle(
            name='SectionTitle', parent=self.styles['h2'], fontName='Times-Bold',
            fontSize=11, alignment=TA_LEFT, spaceAfter=12, spaceBefore=8
        ))

        # 2. Definisikan 'Body' (sebagai parent style)
        body_style = ParagraphStyle(
            name='Body', parent=self.styles['Normal'], fontName='Times-Roman',
            fontSize=10, leading=14, alignment=TA_LEFT
        )
        self.styles.add(body_style)

        # 3. Definisikan style anak dari 'Body'
        self.styles.add(ParagraphStyle(
            name='BodyJustify', parent=body_style, alignment=TA_JUSTIFY
        ))
        self.styles.add(ParagraphStyle(
            name='TableHeader', parent=body_style, alignment=TA_CENTER,
            fontName='Times-Bold', fontSize=10
        ))
        self.styles.add(ParagraphStyle(
            name='ImageTitleCenter', parent=body_style, alignment=TA_CENTER,
            fontName='Times-Roman', fontSize=10
        ))
        self.styles.add(ParagraphStyle(
            name='ImageTitle', parent=body_style, alignment=TA_CENTER,
            fontName='Times-Roman', fontSize=10, spaceBefore=6, spaceAfter=2
        ))

        # 4. Definisikan 'TableCell' (sebagai parent style)
        table_cell_style = ParagraphStyle(
            name='TableCell', parent=body_style, fontSize=9, leading=12
        )
        self.styles.add(table_cell_style)

        # 5. Definisikan style anak dari 'TableCell'
        table_cell_bold_style = ParagraphStyle(
            name='TableCellBold', parent=table_cell_style, fontName='Times-Bold'
        )
        self.styles.add(table_cell_bold_style)
        
        self.styles.add(ParagraphStyle(
            name='TableCellSmall', parent=table_cell_style, fontSize=8, leading=10
        ))
        self.styles.add(ParagraphStyle(
            name='BatteryValueCenter', parent=table_cell_style, alignment=TA_CENTER, fontSize=10
        ))

        # 6. Definisikan style anak dari 'TableCellBold'
        self.styles.add(ParagraphStyle(
            name='ImageTitleBoldCenter', 
            parent=table_cell_bold_style, 
            alignment=TA_CENTER, 
            fontSize=10
        ))

    def _add_header_footer(self, canvas, doc):
        """Callback ReportLab untuk menggambar header (kop), footer (nomor halaman), dan watermark."""
        canvas.saveState()
        
        # --- Gambar Header (Kop Surat) ---
        if os.path.exists(KOP_SURAT_PATH):
            # Jika file gambar kop ada, gunakan gambar
            img = Image(KOP_SURAT_PATH, width=A4[0], height=3.5 * cm)
            img.drawOn(canvas, 0, A4[1] - (3.5 * cm))
        else:
            # Fallback: Jika gambar tidak ada, tulis teks manual
            canvas.setFont('Times-Bold', 12)
            canvas.drawCentredString(A4[0]/2, A4[1] - 1.5*cm, "BADAN METEOROLOGI, KLIMATOLOGI, DAN GEOFISIKA")
            canvas.setFont('Times-Bold', 11)
            canvas.drawCentredString(A4[0]/2, A4[1] - 2.1*cm, "STASIUN GEOFISIKA SLEMAN")
            canvas.line(self.left_margin, A4[1] - 3.2*cm, A4[0] - self.right_margin, A4[1] - 3.2*cm)

        # -------------------------------------------------------------
        # --- PREPARASI DATA WATERMARK ---
        # -------------------------------------------------------------
        tgl_pelihara_str = self.data.get('info_tugas', {}).get('tgl_pemeliharaan', 'N/A')
        # Gunakan _format_tanggal yang sudah menangani format YYYY-MM-DD atau DD-MM-YYYY
        tanggal_laporan = self._format_tanggal(tgl_pelihara_str) 
        waktu_unduh_dt = datetime.now()
        
        audit_lines = [
            f"Dilaporkan pada {tanggal_laporan}",
            f"Diunduh pada {waktu_unduh_dt.strftime('%Y-%m-%d %H:%M:%S')}",
            "Dibuat otomatis oleh SIMPels"
        ]
        
        # === BAGIAN FOOTER: WATERMARK / INFORMASI AUDIT (KIRI BAWAH) ===
        footer_font_size = 8
        line_spacing = 0.4 * cm 
        
        # Posisi GARIS BATAS ReportLab (y_garis akan TEPAT di self.bottom_margin = 2 cm)
        y_batas_konten = self.bottom_margin # 2 cm
        
        # Y awal (paling bawah dari baris teks) dihitung dari batas atas footer (y_batas_konten)
        # Kami ingin ada sedikit jarak 0.1 cm antara garis batas dan baris teks paling atas
        jarak_teks_dari_garis = 0.1 * cm
        y_start = y_batas_konten - jarak_teks_dari_garis - (len(audit_lines) * line_spacing)
        
        x_pos = self.left_margin
        
        canvas.setFont('Times-Roman', footer_font_size)
        canvas.setFillColor(colors.black) 
        
        # Gambar teks watermark (dihitung ke atas dari y_start)
        num_lines = len(audit_lines)
        for i, line in enumerate(audit_lines):
            y_pos = y_start + (i * line_spacing)
            canvas.drawString(x_pos, y_pos, line)
            
        # Garis horizontal tipis di atas footer, TEPAT di batas bottomMargin (2 cm)
        y_garis = self.bottom_margin
        canvas.setStrokeColor(colors.lightgrey)
        canvas.setLineWidth(0.5)
        canvas.line(self.left_margin, y_garis, A4[0] - self.right_margin, y_garis)

        
        # --- Gambar Footer (Nomor Halaman) ---
        # Diletakkan di 1.5 cm (berada di antara watermark dan dasar halaman)
        page_num_y_pos = 1.5 * cm
        page_num_text = f"Halaman {canvas.getPageNumber()} dari {self.total_pages}"
        
        canvas.setFont('Times-Roman', 9)
        # Set kembali warna ke hitam (tanpa RGB) untuk nomor halaman
        canvas.setFillColor(colors.black) 
        canvas.drawRightString(A4[0] - self.right_margin, page_num_y_pos, page_num_text)
        
        canvas.restoreState()

    def _get_image(self, path, width):
        """Helper untuk memuat gambar dengan aman. Mengembalikan Image atau Paragraph error."""
        if path and os.path.exists(path):
            try:
                img_height = width * 0.75 # Asumsi rasio 4:3
                return Image(path, width=width, height=img_height, kind='proportional')
            except Exception as e:
                # Jika file rusak atau bukan gambar
                return Paragraph(f"Error: {os.path.basename(path)}", self.styles['TableCell'])
        else:
            # Jika path kosong atau file tidak ada
            return Paragraph("", self.styles['ImageTitleBoldCenter']) # Konten kosong

    def _parse_rich_text(self, rich_text_data, style=None):
        """Mengubah data dari RichTextEditor (list/str) menjadi list objek Paragraph ReportLab."""
        if style is None: style = self.styles['BodyJustify']
        
        paragraphs = []
        
        # Kasus 1: Data adalah list (dari RichTextEditor)
        if isinstance(rich_text_data, list) and rich_text_data:
            for item in rich_text_data:
                # Parsing berbagai format data dari RichTextEditor
                text, tags = "", []
                if isinstance(item, tuple):
                    if len(item) >= 2: text, tags = str(item[0]).strip(), item[1] if isinstance(item[1], list) else []
                    elif len(item) == 1: text = str(item[0]).strip()
                elif isinstance(item, dict): text, tags = item.get('text', '').strip(), item.get('tags', [])
                elif isinstance(item, str): text = item.strip()
                
                if not text: continue
                
                # Terapkan tag HTML sederhana
                if 'bold' in tags: text = f"<b>{text}</b>"
                if 'italic' in tags: text = f"<i>{text}</i>"
                if 'underline' in tags: text = f"<u>{text}</u>"
                
                text = text.replace('\n', '<br/>') # Ganti newline
                paragraphs.append(Paragraph(text, style))
        
        # Kasus 2: Data adalah string biasa (dari entry atau data lama)
        elif isinstance(rich_text_data, str):
            text = rich_text_data.strip().replace('\n', '<br/>')
            if not text: 
                paragraphs.append(Paragraph('-', style)) # Default jika string kosong
            else: 
                paragraphs.append(Paragraph(text, style))
        
        # Fallback jika tidak ada data sama sekali
        if not paragraphs: 
            paragraphs.append(Paragraph('-', style))
            
        return paragraphs

    def _build_story(self):
        """Fungsi "Director" utama. Membangun 'self.story' (list flowables)."""
        info_s = self.data.get('info_stasiun', {})
        info_t = self.data.get('info_tugas', {})
        
        # --- Header Judul ---
        self.story.append(Paragraph("LAPORAN PREVENTIF MAINTENANCE", self.styles['Title1']))
        self.story.append(Paragraph(f"STASIUN SEISMIK {info_s.get('nama_stasiun', '').upper()}", self.styles['Title2']))
        
        # --- Bab A. Data Site ---
        self._build_data_site_table(info_s, prefix="A")
        
        self.story.append(Spacer(1, 0.5*cm)) # Jarak antar tabel
        
        # --- Bab B. Data Preventif Maintenance ---
        self._build_data_preventif_table(info_t, prefix="B")
        
        # --- Bab C. Sebelum Preventif Maintenance ---
        self.story.append(PageBreak())
        self._build_checklist_kondisi_table(self.data.get('checklist_kondisi', {}), prefix="C", mode="sebelum")
        
        # --- Bab D. Kegiatan Preventif Maintenance (GABUNGAN) ---
        self.story.append(PageBreak())
        self._build_kegiatan_table(self.data.get('kegiatan', {}), prefix="D")
        
        # --- Bab E. Sesudah Preventif Maintenance ---
        self.story.append(PageBreak())
        self._build_checklist_kondisi_table(self.data.get('checklist_kondisi', {}), prefix="E", mode="sesudah")
        
        # --- LOGIKA DINAMIS UNTUK BAB F & G ---
        penggantian_list = self.data.get('penggantian_alat', [])
        
        if penggantian_list:
            # KONDISI 1: ADA Penggantian Alat
            # Bab F: Penggantian Alat
            self.story.append(PageBreak())
            self._build_penggantian_alat_section(prefix="F")
            
            # Bab G: Rekomendasi (Geser jadi G)
            self.story.append(PageBreak())
            self._build_rekomendasi_table(self.data.get('rekomendasi', {}), prefix="G")
        else:
            # KONDISI 2: TIDAK ADA Penggantian Alat
            # Bab F: Rekomendasi (Naik jadi F)
            self.story.append(PageBreak())
            self._build_rekomendasi_table(self.data.get('rekomendasi', {}), prefix="F")

    # ======================================================
    # HELPER PEMBUAT TABEL (KEY-VALUE)
    # ======================================================
    
    def _build_key_value_table(self, title_text, data_list, col_widths):
        """Helper DRY: Membuat tabel 2-kolom (Key-Value) standar."""
        self.story.append(Paragraph(title_text, self.styles['SectionTitle']))
            
        table_data = []
        for row in data_list:
            # Kolom 0 (Kunci) selalu Paragraf
            col_0 = Paragraph(row[0], self.styles['TableCell'])
            
            # Kolom 1 (Value) bisa berupa string atau list flowables (dari _parse_rich_text)
            col_1_raw = row[1]
            if isinstance(col_1_raw, list):
                col_1 = col_1_raw # Langsung gunakan list (misal: untuk alamat)
            else:
                col_1 = Paragraph(str(col_1_raw), self.styles['TableCell']) # Bungkus string
            
            table_data.append([col_0, col_1])

        table = Table(table_data, colWidths=col_widths)
        table.setStyle(TableStyle([
            ('GRID', (0,0), (-1,-1), 0.5, colors.black),
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('LEFTPADDING', (0,0), (-1,-1), 6), 
            ('RIGHTPADDING', (0,0), (-1,-1), 6),
            ('TOPPADDING', (0,0), (-1,-1), 4), 
            ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ]))
        self.story.append(table)

    def _build_data_site_table(self, info_s, prefix=""):
        """Membangun Bab A. DATA SITE (menggunakan helper key-value)."""
        title = f"{prefix}. DATA SITE"
        
        # Parse alamat (dari RichText) menjadi list Paragraph
        alamat_flowables = self._parse_rich_text(info_s.get('alamat', '-'), self.styles['TableCell'])
        # Format tanggal instalasi
        tgl_instalasi_formatted = self._format_tanggal(info_s.get('tgl_instalasi', '-'))
            
        # Siapkan data untuk tabel key-value
        data = [
            ["Nama UPT Penanggung Jawab", info_s.get('nama_upt', '-')],
            ["Nama Stasiun Seismik", info_s.get('nama_stasiun', '-')],
            ["Kode Stasiun Seismik", info_s.get('kode_stasiun', '-')],
            ["Koordinat Stasiun Seismik<br/><i>(Lintang • Bujur • Elevasi)</i>", info_s.get('koordinat', '-')],
            ["Alamat Lengkap Stasiun Seismik<br/><i>(Remote Site)</i>", alamat_flowables], # Kirim list flowable
            ["Nama Kontak Person", info_s.get('kontak_person', '-')],
            ["No. HP Kontak Person", info_s.get('kontak_hp', '-')],
            ["Tahun Instalasi", tgl_instalasi_formatted],
            ["Status Stasiun Seismik", info_s.get('status_stasiun', '-')],
        ]
        
        # Panggil helper pembuat tabel
        self._build_key_value_table(title, data, col_widths=[7*cm, self.doc_width - 7*cm])

    def _build_data_preventif_table(self, info_t, prefix=""):
        """Membangun Bab B. DATA PREVENTIF (menggunakan helper key-value)."""
        title = f"{prefix}. DATA PREVENTIF MAINTENANCE"
        
        # Ambil list petugas, format vertikal
        petugas_list = info_t.get('petugas', [])
        petugas_flowables = []
        if petugas_list:
            for i, p in enumerate(petugas_list, start=1):
                nama = p.get('nama', '').strip()
                if nama:
                    petugas_flowables.append(Paragraph(f"{i}. {nama}", self.styles['TableCell']))
        else:
            petugas_flowables = [Paragraph("-", self.styles['TableCell'])]
            
        tgl_pelihara_formatted = self._format_tanggal(info_t.get('tgl_pemeliharaan', '-'))
            
        data = [
            ["Nomor Surat Tugas", info_t.get('no_spt', '-')],
            ["Tanggal Pemeliharaan", tgl_pelihara_formatted],
            ["Tim Pemeliharaan", petugas_flowables], # Kirim list flowable
        ]
        
        self._build_key_value_table(title, data, col_widths=[7*cm, self.doc_width - 7*cm])
        
    def _build_checklist_kondisi_table(self, checklist_data, prefix="", mode="sebelum"):
        """Membangun tabel checklist (Bab C atau E)."""
        if mode == "sebelum":
            title = f"{prefix}. SEBELUM PREVENTIF MAINTENANCE"
            foto_key = "foto_sebelum_path"
        else:
            title = f"{prefix}. SESUDAH PREVENTIF MAINTENANCE"
            foto_key = "foto_sesudah_path"
        
        self.story.append(Paragraph(title, self.styles['SectionTitle']))
        
        # Header tabel
        table_data = [
            [
                Paragraph('<b>DESKRIPSI</b>', self.styles['TableHeader']),
                Paragraph('<b>DOKUMENTASI</b>', self.styles['TableHeader'])
            ]
        ]
        # Style tabel dasar
        table_style = [
            ('GRID', (0,0), (-1,-1), 0.5, colors.black),
            ('BACKGROUND', (0,0), (-1,0), colors.lightgrey),
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('ALIGN', (1,1), (1,-1), 'CENTER'), # Ratakan tengah kolom dokumentasi
        ]
        
        # Definisi item checklist (Label, Kunci Data, Sub-Label Foto)
        items = [
            ("Kondisi Shelter 4 Sisi", "shelter_1", "Sisi 1 (Depan)"),
            ("", "shelter_2", "Sisi 2 (Tampak sebelah kanan)"),
            ("", "shelter_3", "Sisi 3 (Tampak sebelah belakang)"),
            ("", "shelter_4", "Sisi 4 (Tampak sebelah kiri)"),
            ("Kondisi Solar Cell", "solar_cell", "Kondisi Solar Cell"),
            ("Kondisi Antenna Parabola", "antenna", "Kondisi Antenna Parabola"),
            ("Sistem Power", "power_accu", "Accu"), 
            ("", "power_regulator", "Solar Regulator"), 
            ("Listrik PLN", "power_pln", "Listrik PLN (Jika ada)"),
            ("Peralatan Seismik", "seismograf", "Seismograf"),
            ("", "accelerometer", "Accelerometer"),
            ("", "modem", "Modem Komunikasi"),
        ]
        
        img_width = 9.5 * cm 
        data_sumber = checklist_data # Data dari controller
        
        # Loop untuk membangun baris tabel
        for main_label, key, sub_label in items:
            desc_cell = Paragraph(main_label, self.styles['TableCellBold'])
            
            data_item = data_sumber.get(key, {}) # Ambil data untuk key ini
            foto_path = data_item.get(foto_key)  # Ambil path foto (sebelum/sesudah)
            label_text = sub_label if sub_label else main_label # Tentukan label untuk foto
            
            label_p = Paragraph(label_text, self.styles['ImageTitleBoldCenter'])
            image = self._get_image(foto_path, img_width) # Ambil objek Image
            doc_cell = [label_p, Spacer(1, 0.2*cm), image] # Konten sel adalah list flowable

            table_data.append([desc_cell, doc_cell])

        # Buat objek Tabel
        table = Table(table_data, colWidths=[6*cm, self.doc_width - 6*cm])
        
        # Tambahkan style SPAN (merge cell) untuk grup item
        table_style.append(('SPAN', (0, 1), (0, 4))) # Shelter
        table_style.append(('VALIGN', (0, 1), (0, 4), 'TOP'))
        table_style.append(('SPAN', (0, 7), (0, 8))) # Sistem Power
        table_style.append(('VALIGN', (0, 7), (0, 8), 'TOP'))
        table_style.append(('SPAN', (0, 10), (0, 12))) # Peralatan Seismik
        table_style.append(('VALIGN', (0, 10), (0, 12), 'TOP'))

        table.setStyle(TableStyle(table_style))
        self.story.append(table)
    
    # ======================================================
    # HELPER PEMBUAT TABEL (KEGIATAN)
    # ======================================================
    def _add_subheader_row(self, table_data, table_style, title):
        """Helper untuk menambahkan baris subheader abu-abu (SPAN 2 kolom) ke tabel."""
        row_idx = len(table_data)
        table_data.append([Paragraph(f"<b>{title}</b>", self.styles['TableCell']), ""]) # Tambah baris
        table_style.append(('SPAN', (0, row_idx), (1, row_idx))) # Merge sel
        table_style.append(('BACKGROUND', (0, row_idx), (1, row_idx), colors.lightgrey)) # Warna BG

    def _build_kegiatan_table(self, kegiatan, prefix=""):
        """Membangun Bab D. KEGIATAN PREVENTIF MAINTENANCE (Tabel gabungan)."""
        title = f"{prefix}. KEGIATAN PREVENTIF MAINTENANCE"
        self.story.append(Paragraph(title, self.styles['SectionTitle']))
        
        # Header tabel
        table_data = [
            [Paragraph('<b>DESKRIPSI</b>', self.styles['TableHeader']),
             Paragraph('<b>KETERANGAN</b>', self.styles['TableHeader'])]
        ]
        # Style dasar tabel
        table_style = [
            ('GRID', (0,0), (-1,-1), 0.5, colors.black),
            ('BACKGROUND', (0,0), (-1,0), colors.lightgrey),
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('LEFTPADDING', (0,0), (-1,-1), 6), 
            ('RIGHTPADDING', (0,0), (-1,-1), 6),
            ('TOPPADDING', (0,0), (-1,-1), 4), 
            ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ]
        
        # --- 1. Pembersihan ---
        self._add_subheader_row(table_data, table_style, "Pembersihan Lingkungan Shelter")
        table_data.append([Paragraph("Pembersihan Rumput dan Dahan Pohon", self.styles['TableCell']), 
                          Paragraph(kegiatan.get('clean_rumput', '-'), self.styles['TableCell'])])
        table_data.append([Paragraph("Pembersihan sarang Laba-laba", self.styles['TableCell']), 
                          Paragraph(kegiatan.get('clean_laba', '-'), self.styles['TableCell'])])
        
        self._add_subheader_row(table_data, table_style, "Pembersihan Seluruh Peralatan")
        table_data.append([Paragraph("Pembersihan Parabola dan Solar Cell", self.styles['TableCell']), 
                          Paragraph(kegiatan.get('clean_parabola', '-'), self.styles['TableCell'])])
        table_data.append([Paragraph("Pembersihan Solar Regulator", self.styles['TableCell']), 
                          Paragraph(kegiatan.get('clean_regulator', '-'), self.styles['TableCell'])])
        table_data.append([Paragraph("Pembersihan Battery", self.styles['TableCell']), 
                          Paragraph(kegiatan.get('clean_baterai', '-'), self.styles['TableCell'])])
                
        # --- 2. Pengecekan Digitizer ---
        self._add_subheader_row(table_data, table_style, "Pengecekan Digitizer")
        digitizer_img = self._get_image(kegiatan.get('foto_digitizer'), 7*cm)
        digitizer_content = [
            Paragraph("Dokumentasi Digitizer", self.styles['ImageTitleBoldCenter']),
            Spacer(1, 0.2*cm),
            digitizer_img
        ]
        table_data.append([Paragraph("Dokumentasi", self.styles['TableCell']), digitizer_content])
        table_style.append(('ALIGN', (1, len(table_data)-1), (1, len(table_data)-1), 'CENTER'))
        
        # --- 3. Centering, Leveling, Kabel ---
        self._add_subheader_row(table_data, table_style, "Centering")
        table_data.append([Paragraph("Centering Broadband", self.styles['TableCell']), 
                          Paragraph(kegiatan.get('centering_bb', '-'), self.styles['TableCell'])])
        
        self._add_subheader_row(table_data, table_style, "Leveling")
        table_data.append([Paragraph("Leveling Sensor Broadband", self.styles['TableCell']), 
                          Paragraph(kegiatan.get('leveling_bb', '-'), self.styles['TableCell'])])
        table_data.append([Paragraph("Leveling Sensor Accelerometer", self.styles['TableCell']), 
                          Paragraph(kegiatan.get('leveling_acc', '-'), self.styles['TableCell'])])
        
        self._add_subheader_row(table_data, table_style, "Kabel")
        table_data.append([Paragraph("Kondisi Kabel-Kabel", self.styles['TableCell']), 
                          Paragraph(kegiatan.get('kabel', '-'), self.styles['TableCell'])])

        # --- 4. Regulator ---
        img_width_reg = 7 * cm 
        self._add_subheader_row(table_data, table_style, "Pengukuran Power Solar Regulator")
        
        data_reg = kegiatan.get('data_regulator', [])
        if data_reg:
            for i, reg in enumerate(data_reg, 1):
                row_start = len(table_data)
                table_data.append([
                    Paragraph(f"<b>Regulator {i}</b>", self.styles['TableCellBold']),
                    [Paragraph(f"Input Solar Panel: {reg.get('panel', 'None')} V", self.styles['ImageTitleCenter']),
                     Spacer(1, 0.2*cm), self._get_image(reg.get('foto_panel'), img_width_reg)] 
                ])
                table_data.append([
                    Paragraph("", self.styles['TableCell']),
                    [Paragraph(f"Input Baterai: {reg.get('baterai', 'None')} V", self.styles['ImageTitleCenter']),
                     Spacer(1, 0.2*cm), self._get_image(reg.get('foto_baterai'), img_width_reg)] 
                ])
                table_data.append([
                    Paragraph("", self.styles['TableCell']),
                    [Paragraph(f"Output Beban: {reg.get('beban', 'None')} V", self.styles['ImageTitleCenter']),
                     Spacer(1, 0.2*cm), self._get_image(reg.get('foto_beban'), img_width_reg)] 
                ])
                row_end = len(table_data) - 1
                table_style.append(('SPAN', (0, row_start), (0, row_end)))
                table_style.append(('VALIGN', (0, row_start), (0, row_end), 'TOP'))
                table_style.append(('ALIGN', (1, row_start), (1, row_end), 'CENTER'))
        else:
            table_data.append([Paragraph("Detail Pengukuran Regulator", self.styles['TableCell']), Paragraph("-", self.styles['TableCell'])])
        
        # --- 5. Baterai ---
        self._add_subheader_row(table_data, table_style, "Pengukuran Power Baterai")
        data_bat = kegiatan.get('data_baterai', [])
        img_width_bat = 7 * cm 
        if data_bat:
            for i, bat in enumerate(data_bat, 1):
                col_desc = Paragraph(f"<b>Baterai {i}</b>", self.styles['TableCellBold'])
                col_keterangan = [
                    Paragraph(f"Tegangan: {bat.get('volt', 'None')} V", self.styles['ImageTitleCenter']),
                    Spacer(1, 0.2*cm), self._get_image(bat.get('foto', ''), img_width_bat)
                ]
                table_data.append([col_desc, col_keterangan])
                table_style.append(('ALIGN', (1, len(table_data)-1), (1, len(table_data)-1), 'CENTER'))
                table_style.append(('VALIGN', (0, len(table_data)-1), (-1, len(table_data)-1), 'MIDDLE'))
        else:
             table_data.append([Paragraph("Detail Pengukuran Baterai", self.styles['TableCell']), Paragraph("-", self.styles['TableCell'])])

        # --- 6. Listrik PLN & Token (UPDATED KONSISTEN) --- 
        self._add_subheader_row(table_data, table_style, "Pengukuran Listrik PLN")
        
        # [REVISI] Tegangan PLN (Menggunakan logika yang sama dengan Token)
        volt_val = kegiatan.get('tegangan_pln', '-')
        # Cek apakah ada nilainya, tidak kosong, dan bukan sekedar strip '-' dari database
        if volt_val and str(volt_val).strip() and str(volt_val).strip() != '-':
             volt_text = f"{volt_val} Volt"
        else:
             volt_text = "-"

        table_data.append([Paragraph("Tegangan PLN", self.styles['TableCell']), 
                           Paragraph(volt_text, self.styles['TableCell'])])
        
        # [BARU] Sisa Token
        token_val = kegiatan.get('token_pln', '-')
        if token_val and str(token_val).strip() and str(token_val).strip() != '-':
             token_text = f"{token_val} kWh"
        else:
             token_text = "-"
             
        table_data.append([Paragraph("Sisa Token", self.styles['TableCell']), 
                           Paragraph(token_text, self.styles['TableCell'])])

        # --- Finalisasi ---
        final_table_data = []
        for row in table_data:
            col0 = row[0] if isinstance(row[0], Paragraph) else Paragraph(str(row[0]), self.styles['TableCell'])
            col1 = row[1]
            if not isinstance(col1, (list, Image, Table, Paragraph)):
                col1 = Paragraph(str(col1), self.styles['TableCell']) if col1 != "" else ""
            final_table_data.append([col0, col1])

        table = Table(final_table_data, colWidths=[5*cm, self.doc_width - 5*cm])
        table.setStyle(TableStyle(table_style))
        self.story.append(table)

    def _build_penggantian_alat_section(self, prefix=""):
        """Membangun Bab Penggantian Alat (Suku Cadang)."""
        penggantian_list = self.data.get('penggantian_alat', [])
        
        # Jika kosong, return
        if not penggantian_list:
            return

        title = f"{prefix}. CATATAN PENGGANTIAN ALAT (SUKU CADANG)"
        self.story.append(Paragraph(title, self.styles['SectionTitle']))
        self.story.append(Spacer(1, 0.3*cm))

        # Headers
        headers = ["No", "Nama Alat", "Merk/Type", "Jml", "S/N Baru", "S/N Lama", "Keterangan"]
        header_row = [Paragraph(h, self.styles['TableHeader']) for h in headers]
        table_data = [header_row]

        # Rows
        for i, item in enumerate(penggantian_list, start=1):
            row = [
                Paragraph(str(i), self.styles['TableCell']),
                Paragraph(item.get('nama_alat', ''), self.styles['TableCell']),
                Paragraph(item.get('merk_type', '-'), self.styles['TableCell']),
                Paragraph(str(item.get('jumlah', '')), self.styles['TableCell']),
                Paragraph(item.get('sn_baru', ''), self.styles['TableCell']),
                Paragraph(item.get('sn_lama', ''), self.styles['TableCell']),
                Paragraph(item.get('keterangan', ''), self.styles['TableCell']),
            ]
            table_data.append(row)

        # Widths (Total ~16.9cm to fit 17cm space)
        col_widths = [1.0*cm, 4.0*cm, 2.5*cm, 1.2*cm, 2.6*cm, 2.6*cm, 3.0*cm]
        
        table = Table(table_data, colWidths=col_widths)
        # Styling (Grid, Padding, Alignments)
        table.setStyle(TableStyle([
            ('GRID', (0,0), (-1,-1), 0.5, colors.black),
            ('BACKGROUND', (0,0), (-1,0), colors.lightgrey),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('ALIGN', (1,1), (2,-1), 'LEFT'), # Nama & Merk left
            ('ALIGN', (6,1), (6,-1), 'LEFT'), # Ket left
            ('LEFTPADDING', (0,0), (-1,-1), 4),
            ('RIGHTPADDING', (0,0), (-1,-1), 4),
            ('TOPPADDING', (0,0), (-1,-1), 4),
            ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ]))
        self.story.append(table)

    def _build_rekomendasi_table(self, reko_data, prefix=""):
        """Membangun Bab F (atau G). REKOMENDASI dan CATATAN."""
        title = f"{prefix}. REKOMENDASI"
        self.story.append(Paragraph(title, self.styles['SectionTitle']))
        
        # Parse RichText untuk Rekomendasi
        reko_flowables = self._parse_rich_text(reko_data.get('rekomendasi', '-'), self.styles['TableCell'])
        
        data = [
            [reko_flowables], # Sel berisi list flowable
        ]
        
        # Buat tabel 1x1 untuk Rekomendasi (agar ada border)
        table = Table(data, colWidths=[self.doc_width])
        table.setStyle(TableStyle([
            ('GRID', (0,0), (-1,-1), 0.5, colors.black),
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('LEFTPADDING', (0,0), (-1,-1), 6), 
            ('RIGHTPADDING', (0,0), (-1,-1), 6),
            ('TOPPADDING', (0,0), (-1,-1), 4), 
            ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ]))
        self.story.append(table)
        self.story.append(Spacer(1, 0.5*cm))
        
        # Tampilkan Catatan sebagai paragraf biasa
        catatan_flowables = self._parse_rich_text(reko_data.get('catatan', '-'), self.styles['Body'])
        self.story.append(Paragraph("<b>Catatan:</b>", self.styles['Body']))
        for p in catatan_flowables:
            self.story.append(p) # Tambahkan setiap paragraf dari catatan
        
    def generate(self):
        """Mulai proses pembuatan PDF (pass ganda untuk nomor halaman)."""
        try:
            # === PASS 1: Generate PDF temporer HANYA untuk menghitung halaman ===
            self.story = []
            self._build_story() # Bangun 'story'
            
            # Buat file temp
            temp_file_path = tempfile.mktemp(suffix=".pdf")
            doc_temp = SimpleDocTemplate(
                temp_file_path, pagesize=A4, topMargin=self.top_margin,
                bottomMargin=self.bottom_margin, leftMargin=self.left_margin,
                rightMargin=self.right_margin
            )
            doc_temp.build(self.story) # Render PDF temp
            
            # Ambil total jumlah halaman dari PDF temp
            self.total_pages = doc_temp.page 
            
            # Hapus file temp
            try:
                if os.path.exists(temp_file_path): os.remove(temp_file_path)
            except Exception: pass

            # === PASS 2: Generate PDF final dengan nomor halaman yang benar ===
            
            self.story = [] # Kosongkan story
            self._build_story() # Bangun ulang story
            
            doc_final = SimpleDocTemplate(
                self.file_path, pagesize=A4, topMargin=self.top_margin,
                bottomMargin=self.bottom_margin, leftMargin=self.left_margin,
                rightMargin=self.right_margin
            )
            
            # Render PDF final, gunakan callback _add_header_footer
            # (Callback ini sekarang akan memiliki akses ke self.total_pages)
            doc_final.build(
                self.story,
                onFirstPage=self._add_header_footer,
                onLaterPages=self._add_header_footer
            )
            return True # Sukses
            
        except Exception as e:
            messagebox.showerror("Error Pembuatan PDF", f"Gagal membuat laporan Seismograph:\n{str(e)}")
            import traceback
            traceback.print_exc()
            return False # Gagal