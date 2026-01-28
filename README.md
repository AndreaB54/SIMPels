# SIMPels (Sistem Informasi Manajemen Pemeliharaan Instrumen)

![Python](https://img.shields.io/badge/Python-3.11-blue?style=for-the-badge&logo=python)
![Tkinter](https://img.shields.io/badge/GUI-Tkinter-green?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Deployed%20(Internal)-success?style=for-the-badge)
![License](https://img.shields.io/badge/License-CC_BY--NC--ND_4.0-red?style=for-the-badge)

**SIMPels** adalah aplikasi desktop berbasis Python yang dirancang untuk mendigitalkan dan mengotomatisasi proses pelaporan pemeliharaan instrumen geofisika. Saat ini, aplikasi telah diimplementasikan secara internal di lingkungan Stasiun Geofisika terkait untuk mendukung efisiensi operasional harian.

---

> [!WARNING]
> ### ⚠️ DISCLAIMER (PENYANGKALAN PENTING)
>
> 1.  **Status Independen:** Aplikasi ini adalah **Karya Intelektual Mandiri** yang dikembangkan sebagai **Proyek Portofolio / Studi Kasus Akademik** oleh mahasiswa Universitas Kristen Duta Wacana (UKDW).
> 2.  **Bukan Produk Resmi:** Aplikasi ini **TIDAK** diproduksi, diterbitkan, atau dikelola secara resmi oleh **Badan Meteorologi, Klimatologi, dan Geofisika (BMKG)** Pusat.
> 3.  **Penggunaan Internal:** Penggunaan format laporan dan prosedur dalam aplikasi ini disesuaikan untuk kebutuhan internal stasiun tempat penelitian dilakukan.
> 4.  **Larangan Pencatutan:** Dilarang keras menggunakan aplikasi atau kode sumber ini dengan mengklaimnya sebagai produk resmi instansi pemerintah mana pun tanpa izin tertulis yang sah.

---

## 👤 Tentang Pengembang

Proyek ini dikembangkan sebagai bagian dari studi akademik oleh:

* **Nama:** Andrea Marie Baikole
* **Fakultas:** Teknologi Informasi
* **Universitas:** Universitas Kristen Duta Wacana (UKDW)

---

## 📸 Screenshots

<div align="center">
  <img src="assets/logo_aplikasi.png" alt="Logo SIMPels" width="400">
  <br>
  <i>(Logo Aplikasi)</i>
</div>

---

## ✨ Fitur Utama

* **Smart Autocomplete:** Mengisi otomatis data stasiun (Koordinat, Alamat, Kontak) berdasarkan kode stasiun.
* **Dynamic Form:** Formulir input yang fleksibel menyesuaikan jenis laporan (WRS-NG, Accelerograph, Intensitymeter, Seismograph).
* **Database Lokal (SQLite):** Penyimpanan data terpusat secara *offline-first* tanpa memerlukan koneksi internet stabil.
* **PDF Generator Engine:** Menghasilkan laporan PDF siap cetak yang menggabungkan Surat Tugas, Checklist, dan Dokumentasi Foto secara otomatis.
* **Photo Management:** Upload dan preview foto kondisi "Sebelum" dan "Sesudah" pemeliharaan.

## 🛠️ Teknologi yang Digunakan

* **Bahasa:** Python 3.11+
* **GUI:** Tkinter & TtkBootstrap
* **Database:** SQLite 3
* **Reporting:** ReportLab & PyPDF
* **Image Processing:** Pillow (PIL)

---

## 🚀 Cara Instalasi & Menjalankan

Ikuti langkah ini untuk menjalankan aplikasi di komputer lokal Anda (tujuan pembelajaran):

1.  **Clone Repositori**
    ```bash
    git clone [https://github.com/AndreaB54/Sistem_Manajemen_Laporan_BMKG.git](https://github.com/AndreaB54/Sistem_Manajemen_Laporan_BMKG.git)
    cd Sistem_Manajemen_Laporan_BMKG
    ```

2.  **Buat Virtual Environment (Disarankan)**
    ```bash
    python -m venv venv
    # Windows
    venv\Scripts\activate
    ```

3.  **Install Dependensi**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Jalankan Aplikasi**
    ```bash
    python main.py
    ```

---

## ⛔ Lisensi & Hak Cipta

Proyek ini dilisensikan di bawah **Creative Commons Attribution-NonCommercial-NoDerivatives 4.0 International (CC BY-NC-ND 4.0)**.

<a rel="license" href="http://creativecommons.org/licenses/by-nc-nd/4.0/"><img alt="Creative Commons License" style="border-width:0" src="https://i.creativecommons.org/l/by-nc-nd/4.0/88x31.png" /></a>

**Ketentuan Penggunaan:**

1.  ✅ **Hanya untuk Edukasi:** Anda diizinkan mengunduh, membaca, dan menjalankan kode ini untuk tujuan pembelajaran pribadi atau referensi akademik.
2.  ✅ **Wajib Kredit:** Anda harus mencantumkan nama pembuat asli (**Andrea Marie Baikole**) jika menggunakan materi ini sebagai referensi studi.

**LARANGAN KERAS (STRICTLY PROHIBITED):**

* ❌ **DILARANG MENJUAL (Non-Commercial):** Anda tidak boleh menjual, menyewakan, atau menggunakan kode ini untuk keuntungan komersial apa pun (termasuk proyek berbayar, layanan jasa, dll).
* ❌ **DILARANG MEMODIFIKASI & MENYEBARKAN (No Derivatives):** Anda tidak boleh mengubah kode ini lalu mendistribusikan atau menerbitkan ulang hasil ubahan tersebut (Forking untuk tujuan rilis ulang dilarang).
* ❌ **DILARANG SUBLISENSI:** Anda tidak boleh melisensikan ulang materi ini di bawah syarat yang berbeda.

Pelanggaran terhadap ketentuan lisensi ini akan ditindaklanjuti sesuai hukum yang berlaku.

Lihat file [LICENSE](LICENSE) untuk teks hukum lengkapnya.

---

## 👨‍💻 Kontak

Untuk keperluan akademik, tawaran kerjasama (hiring), atau diskusi teknis, silakan hubungi pengembang:

* **Andrea Marie Baikole**
* 📧 Email: [andrea.baikole@gmail.com](mailto:andrea.baikole@gmail.com)
* 💼 LinkedIn: [Andrea Marie Baikole](https://www.linkedin.com/in/andrea-marie-baikole/)

---
