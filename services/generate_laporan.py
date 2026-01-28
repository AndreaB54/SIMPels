# File: services/generate_laporan.py

import os
import sys
import tempfile
from tkinter import messagebox
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.pagesizes import A4
from datetime import datetime

# --- Import Utils ---
from services.utils import get_resource_path

try:
    from pypdf import PdfWriter
except ImportError:
    messagebox.showerror("Library Missing", "pypdf tidak ditemukan. Harap install dengan 'pip install pypdf'")
    PdfWriter = None

# Path Kop Surat
KOP_SURAT_PATH = get_resource_path(os.path.join('assets', 'kop_bmkg.jpg'))

class GenerateLaporan:
    """ Kelas untuk menghasilkan file PDF laporan pemeliharaan mandiri WRS NG. """
    
    def __init__(self, file_path, data):
        self.file_path = file_path
        self.data = data
        self.story = []
        self.styles = getSampleStyleSheet()
        
        self.left_margin = 2 * cm
        self.right_margin = 2 * cm
        self.doc_width = A4[0] - self.left_margin - self.right_margin
        
        self.surat_tugas_path = self.data.get('file_surat_tugas')
        self.checklist_path = self.data.get('file_checklist_kunjungan')
        
        self._setup_styles()

    def _setup_styles(self):
        self.styles.add(ParagraphStyle(
            name='MainTitle', parent=self.styles['h1'], fontName='Times-Bold',
            fontSize=12, alignment=TA_CENTER, spaceAfter=2
        ))
        self.styles.add(ParagraphStyle(
            name='SubTitle', parent=self.styles['h2'], fontName='Times-Bold',
            fontSize=12, alignment=TA_CENTER, spaceAfter=25
        ))
        self.styles.add(ParagraphStyle(
            name='Body', parent=self.styles['Normal'], fontName='Times-Roman',
            fontSize=11, leading=14, alignment=TA_LEFT
        ))
        self.styles.add(ParagraphStyle(
            name='SubListItem', parent=self.styles['Normal'], fontName='Times-Roman',
            fontSize=11, leftIndent=1.5 * cm, leading=14, alignment=TA_LEFT
        ))
        self.styles.add(ParagraphStyle(
            name='SectionTitle', parent=self.styles['h2'], fontName='Times-Bold',
            fontSize=11, alignment=TA_CENTER, spaceAfter=10, spaceBefore=10
        ))
        self.styles.add(ParagraphStyle(
            name='ImageTitle', parent=self.styles['Body'],
            alignment=TA_CENTER, spaceAfter=2, fontSize=9, fontName='Times-Bold'
        ))
        self.styles.add(ParagraphStyle(
            name='TableHeader', parent=self.styles['Body'], alignment=TA_CENTER, fontName='Times-Bold', fontSize=10
        ))
        self.styles.add(ParagraphStyle(
            name='TableCell', parent=self.styles['Body'], fontSize=10
        ))
        self.styles.add(ParagraphStyle(
            name='BodyIndent', parent=self.styles['Body'], leftIndent=1*cm  
        ))

    def _format_indonesian_date(self, date_str):
        if not date_str or ',' in date_str: return date_str
        try:
            dt_obj = datetime.strptime(date_str, '%d-%m-%Y')
            return dt_obj.strftime('%A, %d %B %Y')
        except:
            try:
                dt_obj = datetime.strptime(date_str, '%Y-%m-%d')
                return dt_obj.strftime('%A, %d %B %Y')
            except:
                return date_str
        
    def _add_header_footer(self, canvas, doc):
        """
        Callback ReportLab untuk menambahkan kop surat di bagian atas (header) 
        dan watermark/informasi audit di bagian bawah (footer) setiap halaman.
        """
        canvas.saveState()
        
        # --- BAGIAN 1: HEADER (Kop Surat) ---
        if os.path.exists(KOP_SURAT_PATH):
            img = Image(KOP_SURAT_PATH, width=A4[0], height=3.5 * cm)
            img.drawOn(canvas, 0, A4[1] - (3.5 * cm))
        else:
            # Fallback
            canvas.setFont('Times-Bold', 12)
            canvas.drawCentredString(A4[0]/2, A4[1] - 1.5*cm, "BADAN METEOROLOGI, KLIMATOLOGI, DAN GEOFISIKA")

        # -------------------------------------------------------------
        # --- [RESTORED] PREPARASI DATA WATERMARK ASLI ---
        # -------------------------------------------------------------
        tanggal_laporan = self._format_indonesian_date(self.data.get('waktu', 'N/A'))
        waktu_unduh_dt = datetime.now()
        
        audit_lines = [
            f"Dilaporkan pada {tanggal_laporan}",
            f"Diunduh pada {waktu_unduh_dt.strftime('%Y-%m-%d %H:%M:%S')}",
            "Dibuat otomatis oleh SIMPels"
        ]
        
        # === BAGIAN 2: FOOTER (Watermark/Informasi Audit) ===
        footer_font_size = 8
        line_spacing = 0.4 * cm 
        
        # Batas bawah konten (yaitu bottomMargin dokumen = 2 cm)
        y_batas_konten = 2 * cm 
        
        # Y awal (paling bawah dari baris teks) dihitung dari batas atas footer (y_batas_konten)
        jarak_teks_dari_garis = 0.1 * cm
        y_start = y_batas_konten - jarak_teks_dari_garis - (len(audit_lines) * line_spacing)
        
        x_pos = self.left_margin
        
        canvas.setFont('Times-Roman', footer_font_size)
        canvas.setFillColor(colors.black) 
        
        # Gambar teks watermark (dihitung ke atas dari y_start)
        for i, line in enumerate(audit_lines):
            y_pos = y_start + (i * line_spacing)
            canvas.drawString(x_pos, y_pos, line)

        # Garis horizontal tipis di atas footer, TEPAT di batas bottomMargin (2 cm)
        y_garis = y_batas_konten
        canvas.setStrokeColor(colors.lightgrey)
        canvas.setLineWidth(0.5)
        canvas.line(self.left_margin, y_garis, A4[0] - self.right_margin, y_garis)
        
        canvas.restoreState()

    def _build_main_info_block(self):
        formatted_waktu = self._format_indonesian_date(self.data.get('waktu', ''))

        # --- BAGIAN 1: INFO UTAMA (SURAT TUGAS, DLL) ---
        col_label = 3.0 * cm
        col_sep   = 0.5 * cm
        col_value = self.doc_width - col_label - col_sep
        
        data_info = [
            ['Surat Tugas', ':', Paragraph(self.data.get("nomor_surat", ""), self.styles['Body'])],
            ['Kegiatan',    ':', Paragraph(self.data.get("kegiatan_utama", ""), self.styles['Body'])],
            ['Tempat',      ':', Paragraph(self.data.get("tempat", ""), self.styles['Body'])],
            ['Waktu',       ':', Paragraph(formatted_waktu, self.styles['Body'])]
        ]

        t_info = Table(data_info, colWidths=[col_label, col_sep, col_value])
        t_info.hAlign = 'LEFT'  # Paksa tabel rata kiri
        t_info.setStyle(TableStyle([
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('FONTNAME', (0,0), (1,-1), 'Times-Roman'),
            ('FONTSIZE', (0,0), (-1,-1), 11),
            # Padding 0 agar teks benar-benar mulai dari garis margin kiri
            ('LEFTPADDING', (0,0), (-1,-1), 0), 
            ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ]))
        self.story.append(t_info)
        self.story.append(Spacer(1, 0.5*cm))

        # --- BAGIAN 2: PETUGAS PELAKSANA ---
        self.story.append(Paragraph('Petugas Pelaksana:', self.styles['Body']))
        self.story.append(Spacer(1, 0.2*cm)) 

        petugas_list = self.data.get('petugas', [])
        if petugas_list:
            petugas_data = []
            for i, p in enumerate(petugas_list, 1):
                nama = p.get('nama', '')
                nip = p.get('nip', '')
                nip_str = f"NIP. {nip}" if nip else ""
                
                petugas_data.append([
                    f"{i}.",
                    Paragraph(nama, self.styles['Body']),
                    Paragraph(nip_str, self.styles['Body'])
                ])

            # Lebar kolom diatur agar NIP dekat, dan No lurus dengan margin
            col_no = 0.8 * cm
            col_nama = 4.5 * cm  # <-- Dikecilkan lagi agar NIP makin dekat
            col_nip = self.doc_width - col_no - col_nama

            t_petugas = Table(petugas_data, colWidths=[col_no, col_nama, col_nip])
            t_petugas.hAlign = 'LEFT' # Paksa rata kiri
            t_petugas.setStyle(TableStyle([
                ('VALIGN', (0,0), (-1,-1), 'TOP'),
                ('ALIGN', (0,0), (-1,-1), 'LEFT'),
                # Padding 0 pada kolom pertama agar nomor '1.' lurus dengan huruf 'P' diatas
                ('LEFTPADDING', (0,0), (-1,-1), 0), 
                ('BOTTOMPADDING', (0,0), (-1,-1), 4),
            ]))
            self.story.append(t_petugas)
        
        self.story.append(Spacer(1, 0.8*cm)) # Jarak pemisah antar seksi

        # --- BAGIAN 3: RINCIAN KEGIATAN (FORMAT TABEL AGAR LURUS) ---
        self.story.append(Paragraph('Rincian Kegiatan:', self.styles['Body']))
        self.story.append(Spacer(1, 0.2*cm))

        kegiatan_list = self.data.get('kegiatan_pemeliharaan', [])
        if kegiatan_list:
            kegiatan_data = []
            for i, item in enumerate(kegiatan_list, 1):
                # Siapkan isi kolom uraian (Judul + Deskripsi)
                content = []
                content.append(Paragraph(item.get('title', ''), self.styles['Body']))
                
                desc = item.get('description', '').strip()
                if desc:
                    desc = desc.replace('\n', '<br/>')
                    # Gunakan style BodyIndent kecil atau simbol bullet manual agar rapi
                    # Disini kita pakai indent kecil manual via &nbsp; atau style khusus
                    # Agar simpel, kita pakai style Body biasa dengan sedikit indent kiri lewat style
                    sub_style = ParagraphStyle('SubDesc', parent=self.styles['Body'], leftIndent=0.3*cm)
                    content.append(Paragraph(desc, sub_style))
                
                kegiatan_data.append([f"{i}.", content])

            # Lebar kolom disamakan dengan petugas agar lurus
            col_no = 0.8 * cm
            col_desc = self.doc_width - col_no

            t_kegiatan = Table(kegiatan_data, colWidths=[col_no, col_desc])
            t_kegiatan.hAlign = 'LEFT' # Paksa rata kiri
            t_kegiatan.setStyle(TableStyle([
                ('VALIGN', (0,0), (-1,-1), 'TOP'),
                ('ALIGN', (0,0), (-1,-1), 'LEFT'),
                # Padding 0 agar nomor '1.' lurus margin kiri
                ('LEFTPADDING', (0,0), (-1,-1), 0),
                ('BOTTOMPADDING', (0,0), (-1,-1), 6), # Jarak antar item kegiatan
            ]))
            self.story.append(t_kegiatan)

        # Lanjut ke Penggantian Alat
        self._build_penggantian_alat_section()
    
    def _build_penggantian_alat_section(self):
        penggantian_list = self.data.get('penggantian_alat', [])
        if not penggantian_list: return

        self.story.append(Spacer(1, 0.5*cm))
        self.story.append(Paragraph('Catatan Penggantian Alat:', self.styles['Body']))
        self.story.append(Spacer(1, 0.2*cm))

        headers = ["No", "Nama Alat", "Merk/Type", "Jml", "S/N Baru", "S/N Lama", "Ket"]
        table_data = [[Paragraph(h, self.styles['TableHeader']) for h in headers]]

        for i, item in enumerate(penggantian_list, 1):
            row = [
                str(i),
                Paragraph(item.get('nama_alat', ''), self.styles['TableCell']),
                Paragraph(item.get('merk_type', '-'), self.styles['TableCell']),
                str(item.get('jumlah', '')),
                Paragraph(item.get('sn_baru', ''), self.styles['TableCell']),
                Paragraph(item.get('sn_lama', ''), self.styles['TableCell']),
                Paragraph(item.get('keterangan', ''), self.styles['TableCell']),
            ]
            table_data.append(row)
        
        # Lebar kolom proporsional
        w_no = 0.8 * cm
        col_widths = [w_no, 3.5*cm, 2.5*cm, 1.2*cm, 2.8*cm, 2.8*cm, None] 
        
        t_alat = Table(table_data, colWidths=col_widths, repeatRows=1)
        t_alat.hAlign = 'LEFT'  # Paksa tabel rata kiri
        t_alat.setStyle(TableStyle([
            ('GRID', (0,0), (-1,-1), 0.5, colors.black),
            ('BACKGROUND', (0,0), (-1,0), colors.lightgrey),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('ALIGN', (1,1), (2,-1), 'LEFT'),
            ('ALIGN', (6,1), (6,-1), 'LEFT'),
            
            # --- Perbaikan Indentasi ---
            # Kita beri padding kecil agar teks tidak nempel garis, 
            # Tapi karena ada border, mata akan melihat Border Tabel sebagai batas kiri.
            # Border tabel ini akan lurus dengan margin kiri.
            ('LEFTPADDING', (0,0), (-1,-1), 2), 
            ('RIGHTPADDING', (0,0), (-1,-1), 2),
            ('TOPPADDING', (0,0), (-1,-1), 3),
            ('BOTTOMPADDING', (0,0), (-1,-1), 3),
        ]))
        self.story.append(t_alat)

    def _build_image_documentation_section(self, title, data_key):
        """Menampilkan foto dengan layout Grid 2 Kolom (Ganjil di tengah)."""
        image_list = self.data.get(data_key, [])
        if not image_list: return

        self.story.append(Spacer(1, 0.5*cm))
        self.story.append(Paragraph(title, self.styles['SectionTitle']))
        self.story.append(Spacer(1, 0.2*cm))

        col_width = (self.doc_width / 2) - 0.2*cm
        
        # Siapkan semua cell content dulu
        all_cells = []
        for img_data in image_list:
            path = img_data.get('path') or img_data.get('file_path')
            caption_text = img_data.get('title') or img_data.get('judul') or os.path.basename(path)

            cell_content = None
            if path and os.path.exists(path):
                try:
                    img = Image(path, width=col_width-0.5*cm, height=5.5*cm, kind='proportional')
                    cell_content = [img, Spacer(1, 0.1*cm), Paragraph(caption_text, self.styles['ImageTitle'])]
                except Exception:
                    cell_content = [Paragraph(f"[Gambar Rusak]", self.styles['TableCell'])]
            else:
                cell_content = [Paragraph(f"[Gambar Tidak Ditemukan]", self.styles['TableCell'])]
            
            all_cells.append(cell_content)

        # Bangun Table Data
        table_data = []
        for i in range(0, len(all_cells), 2):
            if i + 1 < len(all_cells):
                # Pasangan Genap
                table_data.append([all_cells[i], all_cells[i+1]])
            else:
                # Sisa Ganjil
                table_data.append([all_cells[i], ''])

        if table_data:
            img_table = Table(table_data, colWidths=[col_width, col_width])
            
            # Style Dasar
            table_style = [
                ('VALIGN', (0,0), (-1,-1), 'TOP'),
                ('ALIGN', (0,0), (-1,-1), 'CENTER'),
                ('LEFTPADDING', (0,0), (-1,-1), 2),
                ('RIGHTPADDING', (0,0), (-1,-1), 2),
                ('TOPPADDING', (0,0), (-1,-1), 10),
                ('BOTTOMPADDING', (0,0), (-1,-1), 10),
                ('GRID', (0,0), (-1,-1), 1, colors.black),
            ]

            # Jika ganjil, span baris terakhir
            if len(all_cells) % 2 != 0:
                last_row = len(table_data) - 1
                table_style.append(('SPAN', (0, last_row), (1, last_row)))
                table_style.append(('ALIGN', (0, last_row), (1, last_row), 'CENTER'))

            img_table.setStyle(TableStyle(table_style))
            self.story.append(img_table)

    def generate(self):
        if PdfWriter is None: return False

        temp_pdf = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
        temp_pdf_path = temp_pdf.name
        temp_pdf.close()

        try:
            doc = SimpleDocTemplate(
                temp_pdf_path, pagesize=A4,
                topMargin=4.5*cm, bottomMargin=2*cm,
                leftMargin=self.left_margin, rightMargin=self.right_margin
            )

            self.story.append(Paragraph("LAPORAN PEMELIHARAAN MANDIRI WRS NG", self.styles['MainTitle']))
            self.story.append(Paragraph(self.data.get('tempat', '').upper(), self.styles['SubTitle']))
            
            self._build_main_info_block()

            if self.data.get('dokumentasi_peralatan'):
                self.story.append(PageBreak())
                self._build_image_documentation_section("DOKUMENTASI PERALATAN", 'dokumentasi_peralatan')

            if self.data.get('dokumentasi_kegiatan'):
                self.story.append(PageBreak())
                self._build_image_documentation_section("DOKUMENTASI KEGIATAN", 'dokumentasi_kegiatan')

            doc.build(self.story, onFirstPage=self._add_header_footer, onLaterPages=self._add_header_footer)

            merger = PdfWriter()
            merger.append(temp_pdf_path)
            
            if self.surat_tugas_path and os.path.exists(self.surat_tugas_path):
                merger.append(self.surat_tugas_path)
            if self.checklist_path and os.path.exists(self.checklist_path):
                merger.append(self.checklist_path)

            with open(self.file_path, "wb") as f_out:
                merger.write(f_out)
            merger.close()
            return True

        except Exception as e:
            messagebox.showerror("PDF Error", f"Gagal: {e}")
            return False
        finally:
            if os.path.exists(temp_pdf_path): os.remove(temp_pdf_path)