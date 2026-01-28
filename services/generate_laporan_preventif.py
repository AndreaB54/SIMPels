# File: services/generate_laporan_preventif.py

import os
import tempfile
from tkinter import messagebox
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.pagesizes import A4
from datetime import datetime

# --- Refactor: Import dari Utils (DRY Principle) ---
from services.utils import get_resource_path

# Path Kop Surat menggunakan utility terpusat
KOP_SURAT_PATH = get_resource_path(os.path.join('assets', 'kop_bmkg.jpg'))

class GenerateLaporanPreventif:
    """
    Kelas untuk menghasilkan file PDF laporan preventive maintenance
    untuk Accelerograph dan Intensitymeter.
    """
    
    def __init__(self, file_path, data):
        """Inisialisasi generator laporan."""
        self.file_path = file_path
        self.data = data
        self.story = []
        self.styles = getSampleStyleSheet()
        
        self.left_margin = 2 * cm
        self.right_margin = 2 * cm
        self.top_margin = 4.5 * cm 
        self.bottom_margin = 2 * cm
        self.doc_width = A4[0] - self.left_margin - self.right_margin
        
        # Ambil tipe laporan HANYA untuk judul
        self.tipe_laporan = self.data.get('metadata', {}).get('tipe_laporan', 'Unknown')
        
        self.total_pages = 0
        
        self._setup_styles()
        self._setup_report_definitions() 


    def _setup_styles(self):
        """Menentukan gaya teks yang digunakan dalam laporan."""
        self.styles.add(ParagraphStyle(
            name='Title1', parent=self.styles['h1'], fontName='Times-Bold',
            fontSize=12, alignment=TA_CENTER, spaceAfter=2
        ))
        self.styles.add(ParagraphStyle(
            name='Title2', parent=self.styles['h1'], fontName='Times-Bold',
            fontSize=12, alignment=TA_CENTER, spaceAfter=2
        ))
        self.styles.add(ParagraphStyle(
            name='Title3', parent=self.styles['h1'], fontName='Times-Bold',
            fontSize=12, alignment=TA_CENTER, spaceAfter=18
        ))
        self.styles.add(ParagraphStyle(
            name='SectionTitle', parent=self.styles['h2'], fontName='Times-Bold',
            fontSize=12, alignment=TA_LEFT, spaceAfter=10, spaceBefore=5
        ))
        self.styles.add(ParagraphStyle(
            name='SubSectionTitle', parent=self.styles['h3'], fontName='Times-Bold',
            fontSize=11, alignment=TA_LEFT,
        ))
        self.styles.add(ParagraphStyle(
            name='Body', parent=self.styles['Normal'], fontName='Times-Roman',
            fontSize=11, leading=14, alignment=TA_LEFT
        ))
        self.styles.add(ParagraphStyle(
            name='BodyJustify', parent=self.styles['Normal'], fontName='Times-Roman',
            fontSize=11, leading=14, alignment=TA_JUSTIFY
        ))
        self.styles.add(ParagraphStyle(
            name='TableHeader', parent=self.styles['Body'], alignment=TA_CENTER,
            fontName='Times-Bold', fontSize=10
        ))
        self.styles.add(ParagraphStyle(
            name='TableCell', parent=self.styles['Body'],
            fontSize=10, leading=12, alignment=TA_LEFT
        ))
        self.styles.add(ParagraphStyle(
            name='TableCellSmall', parent=self.styles['Body'],
            fontSize=9, leading=11
        ))

    def _setup_report_definitions(self):
        """Pusat Konfigurasi (DRY)."""
        
        # === 1. Konfigurasi CHECKLIST ===
        self.categories = {
            'WRSNG': ['shelter', 'sekitar_peralatan'],
            'Sistem Kelistrikan': ['stabilizer', 'ups', 'baterai', 'terminal_arrester',
                                   'lan_arrester', 'solar_panel', 'regulator', 'inverter'],
            'Sistem Komunikasi': ['modem_gsm', 'antenna_yagi', 'modem_vsat', 'antenna_vsat'],
            'Peralatan Seismik': ['sensor', 'digitizer', 'gps']
        }
        
        # Label master 
        self.labels = {
            'shelter': 'Shelter', 'sekitar_peralatan': 'Sekitar Peralatan',
            'stabilizer': 'Stabilizer', 'ups': 'UPS', 'baterai': 'Baterai',
            'terminal_arrester': 'Terminal Arrester', 'lan_arrester': 'LAN Arrester',
            'solar_panel': 'Solar Panel', 'regulator': 'Regulator', 'inverter': 'Inverter',
            'modem_gsm': 'Modem GSM', 'antenna_yagi': 'Antenna Yagi',
            'modem_vsat': 'Modem VSAT', 'antenna_vsat': 'Antenna VSAT',
            'sensor': 'Sensor Accelerometer', 'digitizer': 'Digitizer', 'gps': 'GPS',
            'sensor_intensity': 'Sensor Intensitymeter', 'display_unit': 'Display Unit' 
        }
        
        # === 2. Konfigurasi PELAKSANAAN ===
        
        self.pelaksanaan_items_all = {
            'clean_env': ("Pembersihan Lingkungan", ""),
            'clean_eq': ("Pembersihan Peralatan", ""),
            'token': ("Sisa Token", "kWH"),
            'volt_sumber': ("Tegangan Sumber", "Volt"),
            'volt_stab': ("Tegangan Output Stabilizer", "Volt"),
            'volt_ups': ("Tegangan Output UPS", "Volt"),
            'volt_baterai_avg': ("Tegangan Baterai (Avg)", "Volt"),
            'baterai_detail': ("Jumlah Baterai", ""), 
            'ketahanan_ups': ("Ketahanan UPS", ""),
            'ping_modem': ("Ping IP Modem/Gateway", ""),
            'ping_digitizer': ("Ping IP Digitizer", ""),
            'ping_display': ("Ping PC Display", ""),
            'ping_server': ("Ping IP Server", ""),
            'leveling': ("Leveling Sensor", ""),
            'slmon': ("Pengecekan SLMON Simora", ""),
        }
        
        self.pelaksanaan_layout = [
            ('subheader', "Pembersihan"),
            ('datarow', 'clean_env'),
            ('datarow', 'clean_eq'),
            
            ('subheader', "Pengecekan Kelistrikan"),
            ('datarow', 'token'),
            ('datarow', 'volt_sumber'),
            ('datarow', 'volt_stab'),
            ('datarow', 'volt_ups'),
            ('datarow', 'volt_baterai_avg'),
            ('datarow_rich', 'baterai_detail'),
            ('datarow', 'ketahanan_ups'),
            
            ('subheader', "Pengecekan Sistem Komunikasi"),
            ('datarow', 'ping_modem'),
            ('datarow', 'ping_digitizer'),
            ('datarow', 'ping_display'),
            ('datarow', 'ping_server'),
            
            ('subheader', "Pengecekan Peralatan Seismik"),
            ('datarow', 'leveling'),
            ('datarow', 'slmon'),
        ]


    def _format_indonesian_date(self, date_str):
        """Mengubah format tanggal 'dd-mm-YYYY' menjadi 'Hari, dd Bulan YYYY'."""
        if not date_str or ',' in date_str: 
            return date_str
            
        dt_obj = None
        try:
            dt_obj = datetime.strptime(date_str, '%d-%m-%Y') 
        except ValueError:
            try:
                dt_obj = datetime.strptime(date_str, '%Y-%m-%d')
            except ValueError:
                return date_str 
        
        if dt_obj:
            return dt_obj.strftime('%A, %d %B %Y')
        else:
            return date_str

    def _add_header_footer(self, canvas, doc):
        """
        Menambahkan kop surat (Header) dan watermark (Footer) ke setiap halaman.
        """
        canvas.saveState()
        
        # === BAGIAN HEADER (KOP SURAT) ===
        if os.path.exists(KOP_SURAT_PATH):
            img = Image(KOP_SURAT_PATH, width=A4[0], height=3.5 * cm)
            img.drawOn(canvas, 0, A4[1] - (3.5 * cm))
        else:
            canvas.setFont('Times-Bold', 12)
            canvas.drawCentredString(A4[0]/2, A4[1] - 1.5*cm, "BADAN METEOROLOGI, KLIMATOLOGI, DAN GEOFISIKA")
            canvas.setLineWidth(2)
            canvas.line(self.left_margin, A4[1] - 3.2*cm, A4[0] - self.right_margin, A4[1] - 3.2*cm)
        
        # === BAGIAN FOOTER (WATERMARK & HALAMAN) ===

        # 1. Persiapan Data Watermark
        tgl_pelaksanaan_str = self.data.get('info_umum', {}).get('tanggal_spt', 'N/A')
        tanggal_laporan = self._format_indonesian_date(tgl_pelaksanaan_str)
        waktu_cetak = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        audit_lines = [
            f"Dilaporkan pada {tanggal_laporan}",
            f"Diunduh pada {waktu_cetak}",
            "Dibuat otomatis oleh SIMPels"
        ]

        # 2. Perhitungan Posisi Watermark (Konsisten dengan laporan lain)
        footer_font_size = 8
        line_spacing = 0.4 * cm

        # Batas bawah konten (bottomMargin dokumen = 2 cm)
        y_batas_konten = 2 * cm

        # Y awal (paling bawah dari baris teks) dihitung dari batas atas footer
        jarak_teks_dari_garis = 0.1 * cm
        y_start = y_batas_konten - jarak_teks_dari_garis - (len(audit_lines) * line_spacing)

        x_pos = self.left_margin

        canvas.setFont('Times-Roman', footer_font_size)
        canvas.setFillColor(colors.black)

        # 3. Gambar Watermark (Kiri Bawah)
        for i, line in enumerate(audit_lines):
            y_pos = y_start + (i * line_spacing)
            canvas.drawString(x_pos, y_pos, line)

        # 4. Gambar Nomor Halaman (Kanan Bawah)
        page_num_y_pos = 1.5 * cm
        page_num_text = f"Halaman {canvas.getPageNumber()} dari {self.total_pages}"
        canvas.setFont('Times-Roman', 9)
        canvas.drawRightString(A4[0] - self.right_margin, page_num_y_pos, page_num_text)
        
        # 4. Garis Pemisah Footer
        y_garis = 2.0 * cm  # Tepat di batas margin bawah
        canvas.setStrokeColor(colors.lightgrey)
        canvas.setLineWidth(0.5)
        canvas.line(self.left_margin, y_garis, A4[0] - self.right_margin, y_garis)
        
        canvas.restoreState()

    def _build_title_section(self):
        """Membuat bagian judul laporan."""
        self.story.append(Paragraph("LAPORAN", self.styles['Title1']))
        self.story.append(Paragraph("PREVENTIF MAINTENANCE", self.styles['Title2']))
        
        if self.tipe_laporan == "Accelerograph":
            judul_alat = "ACCELEROGRAPH"
        elif self.tipe_laporan == "Intensitymeter":
            judul_alat = "INTENSITYMETER"
        else:
            judul_alat = "PERALATAN SEISMIK"
            
        self.story.append(Paragraph(judul_alat, self.styles['Title3']))

    def _build_info_umum_section(self):
        """Membuat tabel informasi umum."""
        info_umum = self.data.get('info_umum', {})
        petugas_list = self.data.get('petugas', [])
        
        tanggal_formatted = self._format_indonesian_date(info_umum.get('tanggal_spt', ''))
        
        petugas_flowables = []
        if petugas_list:
            for i, p in enumerate(petugas_list, start=1):
                nama = p.get('nama', '-')
                petugas_text = f"{i}. {nama}"
                petugas_flowables.append(Paragraph(petugas_text, self.styles['Body']))
        else:
            petugas_flowables = [Paragraph("-", self.styles['Body'])]

        kerusakan_flowables = self._parse_rich_text(info_umum.get('kerusakan', '-'))
        rekomendasi_flowables = self._parse_rich_text(info_umum.get('rekomendasi', '-'))

        info_data = [
            [Paragraph('No SPT', self.styles['Body']), 
             Paragraph(':', self.styles['Body']), 
             Paragraph(info_umum.get('no_spt', '-'), self.styles['Body'])],
             
            [Paragraph('Tanggal Pelaksanaan', self.styles['Body']), 
             Paragraph(':', self.styles['Body']), 
             Paragraph(tanggal_formatted, self.styles['Body'])],
             
            [Paragraph('Kode Site', self.styles['Body']), 
             Paragraph(':', self.styles['Body']), 
             Paragraph(info_umum.get('kode_site', '-'), self.styles['Body'])],
             
            [Paragraph('Nama Site', self.styles['Body']), 
             Paragraph(':', self.styles['Body']), 
             Paragraph(info_umum.get('nama_site', '-'), self.styles['Body'])],
             
            [Paragraph('Tim Pemeliharaan', self.styles['Body']), 
             Paragraph(':', self.styles['Body']), 
             petugas_flowables], 
             
            [Paragraph('Kerusakan', self.styles['Body']), 
             Paragraph(':', self.styles['Body']), 
             kerusakan_flowables],
             
            [Paragraph('Rekomendasi', self.styles['Body']), 
             Paragraph(':', self.styles['Body']), 
             rekomendasi_flowables],
             
            [Paragraph('Status', self.styles['Body']), 
             Paragraph(':', self.styles['Body']), 
             Paragraph(info_umum.get('status', '-'), self.styles['Body'])],
        ]
        
        info_table = Table(info_data, colWidths=[4*cm, 0.4*cm, self.doc_width - 4.4*cm])
        info_table.setStyle(TableStyle([
            ('GRID', (0,0), (-1,-1), 0.5, colors.black), 
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('LEFTPADDING', (0,0), (-1,-1), 2),
            ('RIGHTPADDING', (0,0), (-1,-1), 2),
            ('TOPPADDING', (0,0), (-1,-1), 4),
            ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ]))
        
        self.story.append(info_table)

    def _parse_rich_text(self, rich_text_data):
        """Mengubah data dari RichTextEditor menjadi list Paragraphs."""
        paragraphs = []
        style = self.styles['BodyJustify']
        
        if isinstance(rich_text_data, list) and rich_text_data:
            for item in rich_text_data:
                text = ""
                tags = []
                
                if isinstance(item, tuple):
                    if len(item) >= 2:
                        text = str(item[0]).strip()
                        tags = item[1] if isinstance(item[1], list) else []
                    elif len(item) == 1:
                        text = str(item[0]).strip()
                elif isinstance(item, dict):
                    text = item.get('text', '').strip()
                    tags = item.get('tags', [])
                elif isinstance(item, str):
                    text = item.strip()
                
                if not text:
                    continue
                
                if 'bold' in tags: text = f"<b>{text}</b>"
                if 'italic' in tags: text = f"<i>{text}</i>"
                if 'underline' in tags: text = f"<u>{text}</u>"
                text = text.replace('\n', '<br/>')
                paragraphs.append(Paragraph(text, style))
        
        elif isinstance(rich_text_data, str):
            text = rich_text_data.strip().replace('\n', '<br/>')
            if not text:
                paragraphs.append(Paragraph('-', style))
            else:
                paragraphs.append(Paragraph(text, style))
        
        if not paragraphs:
            paragraphs.append(Paragraph('-', style))
            
        return paragraphs

    def _build_pelaksanaan_section(self, prefix=""):
        """Membuat bagian pelaksanaan (Bab B)."""
        base_title = "PREVENTIF MAINTENANCE"
        title = f"{prefix}. {base_title}" if prefix else base_title
        
        self.story.append(Paragraph(title, self.styles['SectionTitle']))
        self.story.append(Spacer(1, 0.3*cm))
        
        pelaksanaan = self.data.get('pelaksanaan', {})
        layout = self.pelaksanaan_layout
        
        table_data = []
        table_style = []
        
        table_data.append([
            Paragraph('<b>DESKRIPSI</b>', self.styles['TableHeader']),
            Paragraph('<b>KETERANGAN</b>', self.styles['TableHeader'])
        ])
        table_style.append(('GRID', (0,0), (-1,-1), 0.5, colors.black))
        table_style.append(('BACKGROUND', (0,0), (-1,0), colors.lightgrey))
        
        row_idx = 1
        
        for item_type, key_or_title in layout:
            if item_type == 'subheader':
                title = key_or_title
                table_data.append([Paragraph(f'<b>{title}</b>', self.styles['SubSectionTitle']), ""])
                table_style.append(('SPAN', (0, row_idx), (1, row_idx))) 
                table_style.append(('BACKGROUND', (0, row_idx), (1, row_idx), colors.lightgrey))
                row_idx += 1
            
            elif item_type == 'datarow' or item_type == 'datarow_rich':
                key = key_or_title
                label, unit = self.pelaksanaan_items_all.get(key, (key, ""))
                value = pelaksanaan.get(key, '-')
                
                val_content = None
                if item_type == 'datarow_rich':
                    val_content = self._parse_rich_text(value)
                else:
                    val_str = str(value).strip()
                    if val_str and val_str != '-':
                        val_str = f"{val_str} {unit}".strip()
                    val_content = Paragraph(val_str, self.styles['TableCell'])
                
                table_data.append([Paragraph(label, self.styles['TableCell']), val_content])
                row_idx += 1
        
        table = Table(table_data, colWidths=[8*cm, self.doc_width - 8*cm])
        table_style.extend([
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('LEFTPADDING', (0,0), (-1,-1), 6),
            ('RIGHTPADDING', (0,0), (-1,-1), 6),
            ('TOPPADDING', (0,0), (-1,-1), 4),
            ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ])
        table.setStyle(TableStyle(table_style))
        self.story.append(table)

    def _build_penggantian_alat_section(self):
        """Membuat tabel berisi catatan penggantian alat (Bab D)."""
        penggantian_list = self.data.get('penggantian_alat', [])
        
        if not penggantian_list:
             return

        # Judul Bab D
        self.story.append(Paragraph('D. CATATAN PENGGANTIAN ALAT (SUKU CADANG)', self.styles['SectionTitle']))
        self.story.append(Spacer(1, 0.3*cm))

        # Header tabel
        headers = ["No", "Nama Alat", "Merk/Type", "Jml", "S/N Baru", "S/N Lama", "Keterangan"]
        header_row = [Paragraph(h, self.styles['TableHeader']) for h in headers]
        table_data = [header_row]

        # Isi tabel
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
        
        # Rincian: No(1.0) + Nama(4.0) + Merk(2.5) + Jml(1.2) + SN_Baru(2.6) + SN_Lama(2.6) + Ket(3.0) = 16.9 cm
        col_widths = [1.0*cm, 4.0*cm, 2.5*cm, 1.2*cm, 2.6*cm, 2.6*cm, 3.0*cm]
        
        penggantian_table = Table(table_data, colWidths=col_widths)

        penggantian_table.setStyle(TableStyle([
            ('GRID', (0,0), (-1,-1), 0.5, colors.black), # Garis tipis 0.5 (standar reportlab)
            ('BACKGROUND', (0,0), (-1,0), colors.lightgrey),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),     # Default Center
            ('ALIGN', (1,1), (2,-1), 'LEFT'),        # Nama & Merk rata Kiri
            ('ALIGN', (6,1), (6,-1), 'LEFT'),        # Keterangan rata Kiri
            # Padding
            ('LEFTPADDING', (0,0), (-1,-1), 4),
            ('RIGHTPADDING', (0,0), (-1,-1), 4),
            ('TOPPADDING', (0,0), (-1,-1), 4),
            ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ]))
        self.story.append(penggantian_table)

    def _get_image(self, path, width):
        """Helper untuk memuat gambar dengan aman."""
        if path and os.path.exists(path):
            try:
                img_height = width * 0.75 
                return Image(path, width=width, height=img_height, kind='proportional')
            except Exception as e:
                print(f"Error loading image {path}: {e}")
                return Paragraph(f"Error: {os.path.basename(path)}", self.styles['TableCellSmall'])
        else:
            return Paragraph("", self.styles['TableCell'])

    def _build_checklist_section(self, section_type, prefix=""):
        """Membuat bagian checklist (Bab A: SEBELUM atau Bab C: SESUDAH)."""
        if section_type == "sebelum":
            base_title = "SEBELUM PREVENTIF MAINTENANCE"
            kondisi_key, foto_key = "kondisi_sebelum", "foto_sebelum_path"
        else:
            base_title = "SESUDAH PREVENTIF MAINTENANCE"
            kondisi_key, foto_key = "kondisi_sesudah", "foto_sesudah_path"
            
        title = f"{prefix}. {base_title}" if prefix else base_title
        self.story.append(Paragraph(title, self.styles['SectionTitle']))
        self.story.append(Spacer(1, 0.3*cm))
        
        checklist_data = self.data.get('checklist_kondisi', {})
        if not checklist_data:
            self.story.append(Paragraph('Tidak ada data checklist.', self.styles['Body']))
            return
            
        table_data, table_style = [], []
        
        col_deskripsi = 6 * cm    
        col_static_label = 4 * cm 
        col_value = self.doc_width - col_deskripsi - col_static_label
        img_width = col_value - (0.5 * cm)
        
        # --- Header 2-Kolom (DESKRIPSI | KETERANGAN) ---
        table_data.append([
            Paragraph('<b>DESKRIPSI</b>', self.styles['TableHeader']),
            Paragraph('<b>KETERANGAN</b>', self.styles['TableHeader']),
            ""  # Placeholder untuk SPAN
        ])
        
        table_style.append(('SPAN', (1, 0), (2, 0))) 
        table_style.append(('GRID', (0,0), (-1,0), 0.5, colors.black))
        table_style.append(('BACKGROUND', (0,0), (-1,0), colors.lightgrey))
        
        row_idx = 1 
        
        for category_name, items in self.categories.items():
            table_data.append([Paragraph(f'<b>{category_name}</b>', self.styles['SubSectionTitle']), "", ""])
            table_style.append(('SPAN', (0, row_idx), (-1, row_idx)))
            table_style.append(('BACKGROUND', (0, row_idx), (-1, row_idx), colors.lightgrey))
            row_idx += 1
            
            for item_key in items:
                item_data = checklist_data.get(item_key) 
                if not item_data:
                    continue
                
                label = self.labels.get(item_key, item_key.replace('_', ' ').title())
                
                kondisi = item_data.get(kondisi_key, 'N/A')
                foto_path = item_data.get(foto_key, '')
                
                img_flowable = self._get_image(foto_path, img_width)
                
                # Baris 1: Deskripsi, "Foto", Gambar
                table_data.append([
                    Paragraph(label, self.styles['TableCell']), 
                    Paragraph("Foto", self.styles['TableCell']), 
                    img_flowable
                ])
                # Baris 2: (span), "Kondisi", Value
                table_data.append([
                    "", 
                    Paragraph("Kondisi", self.styles['TableCell']), 
                    Paragraph(kondisi, self.styles['TableCell'])
                ])
                
                table_style.append(('SPAN', (0, row_idx), (0, row_idx + 1)))
                table_style.append(('VALIGN', (0, row_idx), (0, row_idx + 1), 'TOP'))
                table_style.append(('VALIGN', (1, row_idx), (2, row_idx + 1), 'MIDDLE'))
                
                row_idx += 2

        table = Table(table_data, colWidths=[col_deskripsi, col_static_label, col_value])
        
        table_style.extend([
            ('GRID', (0,1), (-1,-1), 0.5, colors.black),
            ('LEFTPADDING', (0,0), (-1,-1), 4), ('RIGHTPADDING', (0,0), (-1,-1), 4),
            ('TOPPADDING', (0,0), (-1,-1), 3), ('BOTTOMPADDING', (0,0), (-1,-1), 3),
        ])
        table.setStyle(TableStyle(table_style))
        self.story.append(table)

    def _build_story(self):
        """Membangun 'story' (alur PDF) secara terpisah."""
        # Halaman 1: Judul dan Info Umum
        self._build_title_section()
        self.story.append(Spacer(1, 1*cm)) 
        self._build_info_umum_section()
        
        # Halaman 2: Checklist SEBELUM (Bab A)
        self.story.append(PageBreak())
        self._build_checklist_section("sebelum", "A")
        
        # Halaman 3: Pelaksanaan Maintenance (Bab B)
        self.story.append(PageBreak())
        self._build_pelaksanaan_section("B")
        
        # Halaman 4: Checklist SESUDAH (Bab C)
        self.story.append(PageBreak())
        self._build_checklist_section("sesudah", "C")

        # Halaman 5: Penggantian Alat (Bab D)
        self.story.append(PageBreak())
        self._build_penggantian_alat_section()


    def generate(self):
        """Fungsi utama untuk membuat dan menyimpan file PDF laporan."""
        try:
            # === PASS 1: Hitung Total Halaman ===
            self.story = [] 
            self._build_story()
            
            temp_file_path = tempfile.mktemp(suffix=".pdf")
            doc_temp = SimpleDocTemplate(
                temp_file_path,
                pagesize=A4,
                topMargin=self.top_margin, bottomMargin=self.bottom_margin,
                leftMargin=self.left_margin, rightMargin=self.right_margin
            )
            doc_temp.build(self.story)
            self.total_pages = doc_temp.page 
            
            try:
                if os.path.exists(temp_file_path): os.remove(temp_file_path)
            except Exception: pass

            # === PASS 2: Buat PDF Asli ===
            self.story = [] 
            self._build_story() 
            
            doc_final = SimpleDocTemplate(
                self.file_path, 
                pagesize=A4,
                topMargin=self.top_margin, bottomMargin=self.bottom_margin,
                leftMargin=self.left_margin, rightMargin=self.right_margin
            )
            
            doc_final.build(
                self.story,
                onFirstPage=self._add_header_footer,
                onLaterPages=self._add_header_footer
            )
            return True
            
        except Exception as e:
            messagebox.showerror("Error Pembuatan PDF", f"Gagal membuat laporan: {e}")
            return False