# Laporan Singkat Proyek UTS — Aplikasi Keuangan Pribadi

## 1. Identitas Aplikasi
- **Nama Aplikasi**: **DompetKu**
- **Subtema**: Aplikasi Pencatatan Keuangan Pribadi
- **Teknologi**: Python, Streamlit, Supabase PostgreSQL (`psycopg2-binary`), Pandas
- **Struktur Proyek**:
  ```text
  UTS_ADINDA_PUTRI_AYU/
  ├── login.py
  ├── menu.py
  ├── requirements.txt
  ├── database.sql
  └── LAPORAN.md
  ```

---

## 2. Tujuan Aplikasi
1. Membantu pengguna mencatat pemasukan dan pengeluaran pribadi secara terstruktur (tanggal, jenis transaksi, kategori, keterangan, dan nominal).
2. Menyediakan sistem autentikasi (**Register** dan **Login**) agar data keuangan setiap pengguna tersimpan aman dan terpisah per akun.
3. Menyimpan seluruh data secara persisten di database **MySQL** sehingga tetap tersedia saat aplikasi dijalankan ulang.
4. Menyajikan ringkasan keuangan (Total Pemasukan, Total Pengeluaran, Saldo Bersih) dan tabel riwayat transaksi yang dapat difilter serta diunduh sebagai CSV.

---

## 3. Rancangan Database (`db_keuangan_pribadi`)

### A. Tabel `users`
Menyimpan data akun pengguna untuk proses registrasi dan login.

| Kolom | Tipe Data | Keterangan / Fungsi |
| :--- | :--- | :--- |
| `id` | `INT AUTO_INCREMENT PRIMARY KEY` | Primary key unik untuk setiap pengguna. |
| `nama` | `VARCHAR(100) NOT NULL` | Nama lengkap pengguna (ditampilkan pada sapaan Dashboard & sidebar). |
| `username` | `VARCHAR(50) NOT NULL UNIQUE` | Nama pengguna unik untuk login (mencegah duplikasi akun). |
| `password` | `VARCHAR(255) NOT NULL` | Password pengguna yang telah di-hash menggunakan SHA-256. |
| `created_at` | `TIMESTAMP DEFAULT CURRENT_TIMESTAMP` | Waktu pembuatan akun secara otomatis. |

### B. Tabel `transaksi`
Tabel utama untuk menyimpan seluruh catatan keuangan pribadi pengguna.

| Kolom | Tipe Data | Keterangan / Fungsi |
| :--- | :--- | :--- |
| `id` | `INT AUTO_INCREMENT PRIMARY KEY` | Primary key unik untuk setiap transaksi. |
| `user_id` | `INT NOT NULL` | Foreign key yang merujuk ke `users(id)` untuk menandai pemilik transaksi. |
| `tanggal` | `DATE NOT NULL` | Tanggal terjadinya transaksi. |
| `jenis_transaksi` | `ENUM('Pemasukan', 'Pengeluaran') NOT NULL` | Jenis arus kas transaksi. |
| `kategori` | `VARCHAR(50) NOT NULL` | Kategori transaksi (misalnya Gaji, Makanan & Minuman, Transportasi, Tagihan, dll.). |
| `keterangan` | `VARCHAR(255) NOT NULL` | Deskripsi atau catatan detail transaksi. |
| `nominal` | `DECIMAL(15, 2) NOT NULL` | Jumlah uang dalam Rupiah. |
| `created_at` | `TIMESTAMP DEFAULT CURRENT_TIMESTAMP` | Waktu pencatatan transaksi ke database. |

### C. Hubungan Antartabel
- Relasi antara `users` dan `transaksi` adalah **One-to-Many (1:N)**.
- Satu akun pengguna (`users.id`) dapat memiliki banyak data transaksi (`transaksi.user_id`).
- Menggunakan `FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE ON UPDATE CASCADE` sehingga integritas data terjaga.

---

## 4. Penjelasan Fitur Program

### A. `login.py` (Program Utama & Autentikasi)
- **Register**: Memvalidasi input (nama, username tanpa spasi, password minimal 6 karakter, konfirmasi password), memeriksa keunikan username (`SELECT`), lalu menyimpan akun baru dengan `INSERT INTO users ... VALUES (%s, %s, %s)`.
- **Login**: Memeriksa kecocokan username dan hash password terhadap tabel `users` (`SELECT ... WHERE username = %s AND password = %s`).
- **Session Management**: Menggunakan `st.session_state["logged_in"]`, `user_id`, `nama`, dan `username`. Jika belum login, hanya halaman Login/Register yang ditampilkan. Setelah berhasil login, `login.py` memanggil fungsi `show_menu()` dari `menu.py`.

### B. `menu.py` (Menu Utama Setelah Login)
1. **Dashboard / Beranda**: Menampilkan judul aplikasi, sapaan personal kepada pengguna, ringkasan Total Pemasukan, Total Pengeluaran, Saldo Bersih, Jumlah Transaksi, tabel 5 transaksi terbaru, dan grafik batang pengeluaran per kategori.
2. **Tambah / Input Data**: Form input menggunakan komponen Streamlit (`st.date_input`, `st.selectbox`, `st.number_input`, `st.text_input`). Kategori otomatis menyesuaikan jenis transaksi yang dipilih. Tombol **Simpan Data** menjalankan perintah `INSERT INTO transaksi ... VALUES (%s, %s, %s, %s, %s, %s)`.
3. **Lihat Data**: Menjalankan perintah `SELECT` dari tabel `transaksi` sesuai `user_id` yang login, mengolahnya dengan `pandas`, menyediakan filter jenis transaksi, filter kategori, pencarian keterangan, serta tombol ekspor CSV.
4. **Logout**: Menghapus status login pada `st.session_state` dan menjalankan `st.rerun()` agar pengguna kembali ke halaman Login.

---

## 5. Cara Menjalankan Aplikasi

1. Buat proyek di **Supabase**, lalu salin Connection String PostgreSQL (`URI`) dari menu **Connect** / **Database Settings**.
2. (Opsional) Jalankan `database.sql` di **Supabase SQL Editor**, atau langsung jalankan aplikasi karena `login.py` otomatis membuat tabel `users` dan `transaksi` jika belum ada.
3. Instal pustaka Python yang diperlukan:
   ```bash
   pip install -r requirements.txt
   ```
4. Atur kredensial Supabase melalui environment variable (`SUPABASE_DB_URL`, atau `SUPABASE_DB_HOST`, `SUPABASE_DB_PORT`, `SUPABASE_DB_USER`, `SUPABASE_DB_PASSWORD`, `SUPABASE_DB_NAME`) atau melalui file `.streamlit/secrets.toml`:
   ```toml
   [supabase]
   db_url = "postgresql://postgres.<project-ref>:<password>@aws-0-<region>.pooler.supabase.com:6543/postgres"
   ```
5. Jalankan aplikasi melalui `login.py`:
   ```bash
   streamlit run login.py
   ```
