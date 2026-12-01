-- ============================================================================
-- Rancangan Database: DompetKu (Aplikasi Keuangan Pribadi)
-- DBMS: PostgreSQL (Supabase)
-- Jalankan script ini di Supabase SQL Editor (atau biarkan aplikasi membuatnya
-- otomatis saat pertama kali dijalankan).
-- ============================================================================

-- 1. Tabel users: menyimpan data akun pengguna untuk autentikasi (Register & Login)
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    nama VARCHAR(100) NOT NULL,
    username VARCHAR(50) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- 2. Tabel transaksi: tabel utama untuk menyimpan catatan keuangan pribadi pengguna
--    Relasi: user_id (Foreign Key) -> users(id) [One-to-Many]
CREATE TABLE IF NOT EXISTS transaksi (
    id SERIAL PRIMARY KEY,
    user_id INT NOT NULL REFERENCES users(id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    tanggal DATE NOT NULL,
    jenis_transaksi VARCHAR(20) NOT NULL
        CHECK (jenis_transaksi IN ('Pemasukan', 'Pengeluaran')),
    kategori VARCHAR(50) NOT NULL,
    keterangan VARCHAR(255) NOT NULL,
    nominal NUMERIC(15, 2) NOT NULL,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- Indeks untuk mempercepat query berdasarkan user_id dan tanggal
CREATE INDEX IF NOT EXISTS idx_transaksi_user_tanggal ON transaksi (user_id, tanggal);