from datetime import date
import html
import os
import pandas as pd
import psycopg2
from psycopg2.extras import RealDictCursor
import streamlit as st
import streamlit.components.v1 as components


DbError = psycopg2.Error


KATEGORI_BY_JENIS = {
    "Pemasukan": [
        "Gaji",
        "Bonus",
        "Usaha / Freelance",
        "Investasi",
        "Hadiah / Pemberian",
        "Lainnya",
    ],
    "Pengeluaran": [
        "Makanan & Minuman",
        "Transportasi",
        "Tagihan & Utilitas",
        "Belanja Kebutuhan",
        "Kesehatan",
        "Pendidikan",
        "Hiburan",
        "Lainnya",
    ],
}


def _get_db_config() -> dict:
    """Mengambil konfigurasi koneksi Supabase (PostgreSQL) dari env var atau st.secrets."""
    secrets_sb = {}
    try:
        for section in ("supabase", "postgres"):
            if section in st.secrets:
                secrets_sb = dict(st.secrets[section])
                break
    except Exception:
        secrets_sb = {}

    db_url = (
        os.getenv("SUPABASE_DB_URL")
        or os.getenv("DATABASE_URL")
        or secrets_sb.get("db_url")
        or secrets_sb.get("url")
        or ""
    ).strip()

    return {
        "db_url": db_url,
        "host": os.getenv("SUPABASE_DB_HOST", secrets_sb.get("host", "")).strip(),
        "port": int(os.getenv("SUPABASE_DB_PORT", secrets_sb.get("port", 5432))),
        "user": os.getenv("SUPABASE_DB_USER", secrets_sb.get("user", "postgres")).strip(),
        "password": os.getenv("SUPABASE_DB_PASSWORD", secrets_sb.get("password", "")),
        "database": os.getenv(
            "SUPABASE_DB_NAME", secrets_sb.get("database", "postgres")
        ).strip(),
        "sslmode": os.getenv("SUPABASE_DB_SSLMODE", secrets_sb.get("sslmode", "require")),
    }


def get_db_connection():
    """Membuka koneksi ke database PostgreSQL Supabase menggunakan psycopg2."""
    cfg = _get_db_config()
    if cfg["db_url"]:
        return psycopg2.connect(cfg["db_url"], sslmode=cfg["sslmode"])
    if not cfg["host"] or not cfg["password"]:
        raise ValueError(
            "Konfigurasi Supabase belum diisi. Atur SUPABASE_DB_URL (atau "
            "SUPABASE_DB_HOST, SUPABASE_DB_USER, SUPABASE_DB_PASSWORD) pada "
            "environment variable atau .streamlit/secrets.toml."
        )
    return psycopg2.connect(
        host=cfg["host"],
        port=cfg["port"],
        user=cfg["user"],
        password=cfg["password"],
        dbname=cfg["database"],
        sslmode=cfg["sslmode"],
    )


def get_dict_cursor(conn):
    """Mengembalikan cursor yang menghasilkan baris berbentuk dictionary."""
    return conn.cursor(cursor_factory=RealDictCursor)


def init_database() -> tuple[bool, str]:
    """Memastikan tabel users serta transaksi tersedia di database Supabase."""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                nama VARCHAR(100) NOT NULL,
                username VARCHAR(50) NOT NULL UNIQUE,
                password VARCHAR(255) NOT NULL,
                created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        cursor.execute(
            """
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
            )
            """
        )
        cursor.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_transaksi_user_tanggal
            ON transaksi (user_id, tanggal)
            """
        )
        conn.commit()
        return True, ""
    except ValueError as err:
        return False, str(err)
    except DbError as err:
        return False, f"Gagal terhubung ke Supabase (PostgreSQL): {err}"
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and not conn.closed:
            conn.close()


def format_rupiah(nilai: float | int) -> str:
    """Memformat angka menjadi format mata uang Rupiah."""
    return f"Rp {nilai:,.0f}".replace(",", ".")


def inject_neonav_theme() -> None:
    """Menyuntikkan CSS persis tema NeoNav (gradient, pill navbar, floating circles, glassmorphism, footer)."""
    st.markdown(
        """
        <style>
        /* Sembunyikan chrome bawaan Streamlit */
        #MainMenu {visibility: hidden;}
        header[data-testid="stHeader"] {background: transparent; height: 0;}
        footer {visibility: hidden;}

        /* ==================== GLOBAL STYLES ==================== */
        .stApp {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 50%, #f093fb 100%);
            min-height: 100vh;
            color: #ffffff;
            overflow-x: hidden;
        }

        .block-container {
            padding-top: 1.5rem !important;
            padding-bottom: 2.5rem !important;
            max-width: 1080px !important;
            position: relative;
            z-index: 2;
        }

        /* ==================== FLOATING ELEMENTS ==================== */
        .floating-elements {
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            pointer-events: none;
            z-index: 0;
        }
        .floating-circle {
            position: absolute;
            border-radius: 50%;
            background: linear-gradient(135deg, rgba(255, 255, 255, 0.14), rgba(255, 255, 255, 0.05));
            animation: float 6s ease-in-out infinite;
        }
        .floating-circle:nth-child(1) {
            width: 80px;
            height: 80px;
            top: 20%;
            left: 10%;
            animation-delay: 0s;
        }
        .floating-circle:nth-child(2) {
            width: 120px;
            height: 120px;
            top: 60%;
            right: 15%;
            animation-delay: 2s;
        }
        .floating-circle:nth-child(3) {
            width: 60px;
            height: 60px;
            bottom: 20%;
            left: 20%;
            animation-delay: 4s;
        }
        @keyframes float {
            0%, 100% { transform: translateY(0px) rotate(0deg); }
            50% { transform: translateY(-20px) rotate(180deg); }
        }

        /* ==================== ADVANCED NAVIGATION BAR ==================== */
        .navbar {
            background: rgba(255, 255, 255, 0.1);
            backdrop-filter: blur(20px);
            -webkit-backdrop-filter: blur(20px);
            border: 1px solid rgba(255, 255, 255, 0.2);
            border-radius: 50px;
            padding: 12px 25px;
            margin-bottom: 18px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 12px;
            box-shadow:
                0 20px 40px rgba(0, 0, 0, 0.1),
                inset 0 1px 0 rgba(255, 255, 255, 0.2);
            transition: all 0.4s cubic-bezier(0.25, 0.46, 0.45, 0.94);
            position: relative;
            overflow: hidden;
        }
        .navbar::before {
            content: '';
            position: absolute;
            top: 0;
            left: -100%;
            width: 100%;
            height: 100%;
            background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.12), transparent);
            transition: left 0.8s ease;
        }
        .navbar:hover::before { left: 100%; }
        .navbar:hover {
            transform: translateY(-2px);
            box-shadow:
                0 25px 50px rgba(0, 0, 0, 0.15),
                inset 0 1px 0 rgba(255, 255, 255, 0.3);
        }

        /* ==================== LOGO SECTION ==================== */
        .navbar-brand {
            display: flex;
            align-items: center;
            gap: 12px;
            text-decoration: none;
            color: white;
            font-weight: 700;
            font-size: 1.4rem;
            z-index: 2;
            position: relative;
        }
        .logo-icon {
            width: 40px;
            height: 40px;
            background: linear-gradient(135deg, #ff6b6b, #4ecdc4);
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            position: relative;
            overflow: hidden;
            box-shadow: 0 8px 16px rgba(0, 0, 0, 0.2);
        }
        .logo-icon::before {
            content: '';
            position: absolute;
            width: 20px;
            height: 20px;
            background: rgba(255, 255, 255, 0.9);
            border-radius: 50%;
            animation: logo-pulse 2s ease-in-out infinite;
        }
        @keyframes logo-pulse {
            0%, 100% { transform: scale(1); opacity: 0.8; }
            50% { transform: scale(1.2); opacity: 1; }
        }
        .brand-text {
            background: linear-gradient(135deg, #ffffff, #f0f0f0);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
            text-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
        }
        .nav-badge-pill {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            padding: 8px 18px;
            border-radius: 25px;
            background: linear-gradient(135deg, rgba(255, 255, 255, 0.2), rgba(255, 255, 255, 0.1));
            border: 1px solid rgba(255, 255, 255, 0.25);
            color: #ffffff;
            font-weight: 500;
            font-size: 0.9rem;
            box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.3), 0 4px 12px rgba(0, 0, 0, 0.1);
            z-index: 2;
        }

        /* ==================== HERO / GLASS CARDS ==================== */
        .neonav-hero {
            background: rgba(255, 255, 255, 0.1);
            backdrop-filter: blur(15px);
            -webkit-backdrop-filter: blur(15px);
            border: 1px solid rgba(255, 255, 255, 0.2);
            border-radius: 25px;
            padding: 28px 32px;
            margin-bottom: 22px;
            box-shadow: 0 20px 40px rgba(0, 0, 0, 0.15);
        }
        .neonav-hero h1 {
            margin: 0 0 8px 0;
            font-size: 2.1rem;
            font-weight: 700;
            background: linear-gradient(135deg, #ffffff, #f0f0f0);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }
        .neonav-hero p {
            margin: 0;
            color: rgba(255, 255, 255, 0.88);
            font-size: 1rem;
            line-height: 1.6;
        }

        /* ==================== NAVIGATION RADIO AS PILL LINKS ==================== */
        div[data-testid="stRadio"] > div[role="radiogroup"] {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            background: rgba(255, 255, 255, 0.1);
            backdrop-filter: blur(20px);
            border: 1px solid rgba(255, 255, 255, 0.2);
            border-radius: 50px;
            padding: 8px 14px;
            box-shadow: 0 12px 28px rgba(0, 0, 0, 0.12), inset 0 1px 0 rgba(255, 255, 255, 0.2);
        }
        div[data-testid="stRadio"] > div[role="radiogroup"] label {
            border-radius: 25px;
            padding: 8px 16px;
            transition: all 0.3s cubic-bezier(0.25, 0.46, 0.45, 0.94);
            border: 1px solid transparent;
        }
        div[data-testid="stRadio"] > div[role="radiogroup"] label:hover {
            background: rgba(255, 255, 255, 0.15);
            transform: translateY(-2px);
        }
        div[data-testid="stRadio"] > div[role="radiogroup"] label p {
            color: rgba(255, 255, 255, 0.95) !important;
            font-weight: 500;
            font-size: 0.92rem;
        }

        /* ==================== CONTACT FORM / METRIC GLASS CARDS ==================== */
        [data-testid="stForm"],
        [data-testid="stMetric"] {
            background: rgba(255, 255, 255, 0.1);
            backdrop-filter: blur(15px);
            -webkit-backdrop-filter: blur(15px);
            border: 1px solid rgba(255, 255, 255, 0.2);
            border-radius: 25px;
            padding: 24px 28px;
            box-shadow: 0 20px 40px rgba(0, 0, 0, 0.15);
            transition: transform 0.3s ease;
        }
        [data-testid="stMetric"]:hover {
            transform: translateY(-6px);
        }
        [data-testid="stMetricLabel"] p {
            color: rgba(255, 255, 255, 0.82) !important;
            font-weight: 500;
        }
        [data-testid="stMetricValue"] {
            color: #ffffff !important;
        }

        /* Tabs Login / Register */
        .stTabs [data-baseweb="tab-list"] {
            gap: 8px;
            background: rgba(255, 255, 255, 0.1);
            backdrop-filter: blur(20px);
            padding: 8px;
            border-radius: 50px;
            border: 1px solid rgba(255, 255, 255, 0.2);
        }
        .stTabs [data-baseweb="tab"] {
            border-radius: 25px;
            color: rgba(255, 255, 255, 0.88);
            font-weight: 600;
            padding: 10px 22px;
        }
        .stTabs [aria-selected="true"] {
            background: linear-gradient(135deg, rgba(255, 255, 255, 0.25), rgba(255, 255, 255, 0.12)) !important;
            color: #ffffff !important;
            box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.3), 0 4px 12px rgba(0, 0, 0, 0.1);
        }

        /* Form Inputs (.form-input) */
        .stTextInput input,
        .stNumberInput input,
        .stDateInput input,
        .stSelectbox [data-baseweb="select"] > div {
            background: rgba(255, 255, 255, 0.12) !important;
            border: 1px solid rgba(255, 255, 255, 0.25) !important;
            border-radius: 15px !important;
            color: #ffffff !important;
            backdrop-filter: blur(10px);
            transition: all 0.3s ease;
        }
        .stTextInput input::placeholder {
            color: rgba(255, 255, 255, 0.65) !important;
        }
        .stTextInput input:focus,
        .stNumberInput input:focus,
        .stDateInput input:focus {
            border-color: rgba(255, 255, 255, 0.5) !important;
            background: rgba(255, 255, 255, 0.18) !important;
            box-shadow: 0 0 20px rgba(255, 255, 255, 0.15) !important;
        }
        .stTextInput label p,
        .stNumberInput label p,
        .stDateInput label p,
        .stSelectbox label p,
        .stMarkdown p,
        .stMarkdown li,
        h1, h2, h3, h4 {
            color: #ffffff;
        }

        /* ==================== SUBMIT & CTA BUTTONS ==================== */
        .stButton > button[kind="primary"],
        .stFormSubmitButton > button[kind="primary"] {
            background: linear-gradient(135deg, #667eea, #764ba2) !important;
            color: #ffffff !important;
            border: 1px solid rgba(255, 255, 255, 0.25) !important;
            border-radius: 15px !important;
            font-weight: 600 !important;
            padding: 12px 24px !important;
            box-shadow: 0 10px 25px rgba(102, 126, 234, 0.35);
            transition: all 0.3s ease;
        }
        .stButton > button[kind="primary"]:hover,
        .stFormSubmitButton > button[kind="primary"]:hover {
            transform: translateY(-2px);
            box-shadow: 0 15px 30px rgba(102, 126, 234, 0.5);
        }

        /* Tombol CTA / Logout bergaya .cta-button */
        .stButton > button:not([kind="primary"]),
        .stDownloadButton > button {
            background: linear-gradient(135deg, #ff6b6b, #ee5a52) !important;
            color: #ffffff !important;
            border: none !important;
            border-radius: 25px !important;
            font-weight: 600 !important;
            box-shadow: 0 8px 20px rgba(255, 107, 107, 0.3);
            transition: all 0.3s ease;
        }
        .stButton > button:not([kind="primary"]):hover,
        .stDownloadButton > button:hover {
            transform: translateY(-1px);
            box-shadow: 0 10px 24px rgba(255, 107, 107, 0.45);
        }

        /* ==================== FOOTER ==================== */
        .footer {
            background: rgba(255, 255, 255, 0.1);
            backdrop-filter: blur(20px);
            -webkit-backdrop-filter: blur(20px);
            border: 1px solid rgba(255, 255, 255, 0.2);
            border-radius: 50px;
            margin: 32px auto 12px;
            padding: 22px 36px;
            box-shadow:
                0 20px 40px rgba(0, 0, 0, 0.1),
                inset 0 1px 0 rgba(255, 255, 255, 0.2);
            position: relative;
            overflow: hidden;
        }
        .footer::before {
            content: '';
            position: absolute;
            top: 0;
            left: -100%;
            width: 100%;
            height: 100%;
            background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.1), transparent);
            transition: left 0.8s ease;
        }
        .footer:hover::before { left: 100%; }
        .footer-content {
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 16px;
            color: white;
            position: relative;
            z-index: 2;
        }
        .footer-brand {
            display: flex;
            align-items: center;
            gap: 12px;
            color: white;
            font-weight: 700;
            font-size: 1.15rem;
        }
        .footer-logo {
            width: 35px;
            height: 35px;
            background: linear-gradient(135deg, #ff6b6b, #4ecdc4);
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            position: relative;
            overflow: hidden;
            box-shadow: 0 6px 12px rgba(0, 0, 0, 0.2);
        }
        .footer-logo::before {
            content: '';
            position: absolute;
            width: 16px;
            height: 16px;
            background: rgba(255, 255, 255, 0.9);
            border-radius: 50%;
            animation: logo-pulse 2s ease-in-out infinite;
        }
        .footer-copy {
            color: rgba(255, 255, 255, 0.85);
            font-size: 0.88rem;
        }

        .navbar-container {
            position: sticky;
            top: 12px;
            z-index: 1000;
            transition: all 0.4s cubic-bezier(0.25, 0.46, 0.45, 0.94);
        }
        .navbar-container.scrolled .navbar {
            background: rgba(255, 255, 255, 0.16);
            box-shadow: 0 25px 50px rgba(0, 0, 0, 0.2), inset 0 1px 0 rgba(255, 255, 255, 0.35);
        }

        /* ==================== MOBILE MENU TOGGLE & DRAWER ==================== */
        .mobile-toggle {
            display: none;
            background: none;
            border: none;
            color: white;
            cursor: pointer;
            padding: 8px;
            border-radius: 50%;
            transition: all 0.3s ease;
            z-index: 1001;
            position: relative;
            flex-shrink: 0;
        }
        .mobile-toggle:hover {
            background: rgba(255, 255, 255, 0.1);
            transform: scale(1.1);
        }
        .hamburger {
            display: flex;
            flex-direction: column;
            gap: 4px;
            width: 24px;
            height: 18px;
            justify-content: center;
        }
        .hamburger span {
            width: 24px;
            height: 2px;
            background: white;
            border-radius: 2px;
            transition: all 0.3s ease;
            display: block;
        }
        .mobile-toggle.active .hamburger span:nth-child(1) {
            transform: rotate(45deg) translate(6px, 6px);
        }
        .mobile-toggle.active .hamburger span:nth-child(2) {
            opacity: 0;
            transform: translateX(-20px);
        }
        .mobile-toggle.active .hamburger span:nth-child(3) {
            transform: rotate(-45deg) translate(6px, -6px);
        }
        .mobile-menu-overlay {
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100vh;
            background: rgba(0, 0, 0, 0.8);
            backdrop-filter: blur(10px);
            z-index: 1500;
            opacity: 0;
            visibility: hidden;
            transition: all 0.3s ease;
        }
        .mobile-menu-overlay.active {
            opacity: 1;
            visibility: visible;
        }
        .mobile-menu {
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100vh;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 50%, #f093fb 100%);
            z-index: 1600;
            transform: translateY(-100%);
            transition: transform 0.4s cubic-bezier(0.25, 0.46, 0.45, 0.94);
            overflow-y: auto;
        }
        .mobile-menu.active {
            transform: translateY(0);
        }
        .mobile-menu-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 26px 28px 18px;
            border-bottom: 1px solid rgba(255, 255, 255, 0.15);
        }
        .mobile-menu-brand {
            display: flex;
            align-items: center;
            gap: 12px;
            text-decoration: none;
            color: white;
            font-weight: 700;
            font-size: 1.4rem;
        }
        .mobile-menu-close {
            background: none;
            border: none;
            color: white;
            font-size: 2rem;
            cursor: pointer;
            padding: 8px;
            border-radius: 50%;
            transition: all 0.3s ease;
            display: flex;
            align-items: center;
            justify-content: center;
            width: 48px;
            height: 48px;
        }
        .mobile-menu-close:hover {
            background: rgba(255, 255, 255, 0.15);
            transform: scale(1.1);
        }
        .mobile-menu-nav {
            padding: 32px 24px;
            list-style: none;
            margin: 0;
        }
        .mobile-menu-item {
            margin-bottom: 8px;
        }
        .mobile-menu-link {
            display: flex;
            align-items: center;
            gap: 16px;
            padding: 18px 22px;
            text-decoration: none;
            color: rgba(255, 255, 255, 0.92);
            font-weight: 500;
            font-size: 1.08rem;
            border-radius: 20px;
            transition: all 0.3s ease;
            background: rgba(255, 255, 255, 0.08);
            border: 1px solid rgba(255, 255, 255, 0.15);
            margin-bottom: 12px;
            cursor: pointer;
        }
        .mobile-menu-link:hover,
        .mobile-menu-link.active {
            background: rgba(255, 255, 255, 0.2);
            color: white;
            transform: translateX(8px);
            border-color: rgba(255, 255, 255, 0.3);
        }

        @media (max-width: 992px) {
            .mobile-toggle {
                display: flex !important;
                align-items: center;
                justify-content: center;
            }
            .nav-badge-pill {
                display: none;
            }
        }
        @media (max-width: 768px) {
            .navbar { padding: 12px 18px; }
            .brand-text { font-size: 1.15rem; }
            .footer { padding: 18px 22px; border-radius: 30px; }
            .footer-content { flex-direction: column; text-align: center; }
        }
        @media (max-width: 480px) {
            .logo-icon { width: 35px; height: 35px; }
            .brand-text { font-size: 1.05rem; }
        }
        </style>

        <div class="floating-elements">
            <div class="floating-circle"></div>
            <div class="floating-circle"></div>
            <div class="floating-circle"></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_neonav_navbar(
    right_badge: str = "Keuangan Pribadi",
    nav_items: list[str] | None = None,
) -> None:
    """Menampilkan navbar glassmorphic NeoNav beserta mobile menu drawer."""
    items = nav_items or ["🔐 Login", "📝 Register"]
    links_html = "".join(
        f'<li class="mobile-menu-item">'
        f'<a href="#" class="mobile-menu-link{" active" if idx == 0 else ""}" '
        f'data-st-target="{html.escape(label)}"><span>{html.escape(label)}</span></a>'
        f"</li>"
        for idx, label in enumerate(items)
    )
    st.markdown(
        f"""
        <div class="navbar-container">
            <nav class="navbar">
                <div class="navbar-brand">
                    <div class="logo-icon"></div>
                    <span class="brand-text">DompetKu</span>
                </div>
                <div class="nav-badge-pill">{right_badge}</div>
                <button class="mobile-toggle" id="mobileToggle" type="button" aria-label="Toggle Menu">
                    <div class="hamburger">
                        <span></span>
                        <span></span>
                        <span></span>
                    </div>
                </button>
            </nav>
        </div>

        <div class="mobile-menu-overlay" id="mobileMenuOverlay"></div>

        <div class="mobile-menu" id="mobileMenu">
            <div class="mobile-menu-header">
                <div class="mobile-menu-brand">
                    <div class="logo-icon"></div>
                    <span class="brand-text">DompetKu</span>
                </div>
                <button class="mobile-menu-close" id="mobileMenuClose" type="button" aria-label="Close Menu">
                    <span>×</span>
                </button>
            </div>
            <ul class="mobile-menu-nav">
                {links_html}
            </ul>
        </div>
        """,
        unsafe_allow_html=True,
    )


def inject_neonav_scripts() -> None:
    """Menyuntikkan JavaScript interaktif NeoNav (mobile toggle, scroll, hover, smooth scroll, resize)."""
    components.html(
        """
        <script>
        (function() {
            const doc = window.parent.document;
            const win = window.parent;

            function bindNeoNav() {
                const mobileToggle = doc.getElementById('mobileToggle');
                const mobileMenu = doc.getElementById('mobileMenu');
                const mobileMenuOverlay = doc.getElementById('mobileMenuOverlay');
                const mobileMenuClose = doc.getElementById('mobileMenuClose');
                const mobileMenuLinks = doc.querySelectorAll('.mobile-menu-link');
                const navLinks = doc.querySelectorAll('.nav-link');

                if (!mobileToggle || !mobileMenu || !mobileMenuOverlay || !mobileMenuClose) {
                    return;
                }

                function openMobileMenu() {
                    mobileToggle.classList.add('active');
                    mobileMenu.classList.add('active');
                    mobileMenuOverlay.classList.add('active');
                    doc.body.style.overflow = 'hidden';
                }

                function closeMobileMenu() {
                    mobileToggle.classList.remove('active');
                    mobileMenu.classList.remove('active');
                    mobileMenuOverlay.classList.remove('active');
                    doc.body.style.overflow = '';
                }

                if (!mobileToggle.dataset.neonavBound) {
                    mobileToggle.dataset.neonavBound = '1';
                    mobileToggle.addEventListener('click', function(e) {
                        e.preventDefault();
                        e.stopPropagation();
                        if (mobileMenu.classList.contains('active')) {
                            closeMobileMenu();
                        } else {
                            openMobileMenu();
                        }
                    });
                }

                if (!mobileMenuClose.dataset.neonavBound) {
                    mobileMenuClose.dataset.neonavBound = '1';
                    mobileMenuClose.addEventListener('click', function(e) {
                        e.preventDefault();
                        closeMobileMenu();
                    });
                }

                if (!mobileMenuOverlay.dataset.neonavBound) {
                    mobileMenuOverlay.dataset.neonavBound = '1';
                    mobileMenuOverlay.addEventListener('click', function() {
                        closeMobileMenu();
                    });
                }

                mobileMenuLinks.forEach(function(link) {
                    if (link.dataset.neonavBound) return;
                    link.dataset.neonavBound = '1';
                    link.addEventListener('click', function(e) {
                        e.preventDefault();
                        closeMobileMenu();
                        mobileMenuLinks.forEach(function(l) { l.classList.remove('active'); });
                        this.classList.add('active');

                        const targetLabel = this.getAttribute('data-st-target');
                        if (targetLabel) {
                            const candidates = doc.querySelectorAll(
                                '[data-testid="stRadio"] label, [data-baseweb="tab"], button'
                            );
                            candidates.forEach(function(el) {
                                if (el.innerText && el.innerText.trim() === targetLabel.trim()) {
                                    el.click();
                                }
                            });
                        }
                    });
                });

                navLinks.forEach(function(link) {
                    if (link.dataset.neonavBound) return;
                    link.dataset.neonavBound = '1';
                    link.addEventListener('click', function() {
                        closeMobileMenu();
                        navLinks.forEach(function(l) { l.classList.remove('active'); });
                        if (!this.classList.contains('cta-button')) {
                            this.classList.add('active');
                        }
                    });
                });

                const floatingCircles = doc.querySelectorAll('.floating-circle');
                floatingCircles.forEach(function(circle) {
                    if (circle.dataset.neonavBound) return;
                    circle.dataset.neonavBound = '1';
                    circle.addEventListener('mouseenter', function() {
                        this.style.transform = 'scale(1.2)';
                    });
                    circle.addEventListener('mouseleave', function() {
                        this.style.transform = 'scale(1)';
                    });
                });

                if (!win.__neonavGlobalBound) {
                    win.__neonavGlobalBound = true;

                    doc.addEventListener('keydown', function(e) {
                        const menu = doc.getElementById('mobileMenu');
                        if (e.key === 'Escape' && menu && menu.classList.contains('active')) {
                            closeMobileMenu();
                        }
                    });

                    win.addEventListener('scroll', function() {
                        const navbar = doc.querySelector('.navbar-container');
                        if (!navbar) return;
                        const scrollTop = win.pageYOffset || doc.documentElement.scrollTop;
                        if (scrollTop > 50) {
                            navbar.classList.add('scrolled');
                        } else {
                            navbar.classList.remove('scrolled');
                        }
                    });

                    win.addEventListener('resize', function() {
                        const menu = doc.getElementById('mobileMenu');
                        if (win.innerWidth > 992 && menu && menu.classList.contains('active')) {
                            closeMobileMenu();
                        }
                    });
                }
            }

            setTimeout(bindNeoNav, 80);
        })();
        </script>
        """,
        height=0,
    )


def render_neonav_footer() -> None:
    """Menampilkan footer glassmorphic NeoNav."""
    st.markdown(
        """
        <footer class="footer">
            <div class="footer-content">
                <div class="footer-brand">
                    <div class="footer-logo"></div>
                    <span>DompetKu • NeoNav</span>
                </div>
                <div class="footer-copy">
                    © 2026 DompetKu. Aplikasi Keuangan Pribadi berbasis Streamlit &amp; Supabase.
                </div>
            </div>
        </footer>
        """,
        unsafe_allow_html=True,
    )


def fetch_user_transactions(user_id: int) -> pd.DataFrame:
    """Mengambil seluruh data transaksi milik pengguna dari database Supabase."""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = get_dict_cursor(conn)
        query = """
            SELECT id, tanggal, jenis_transaksi, kategori, keterangan, nominal, created_at
            FROM transaksi
            WHERE user_id = %s
            ORDER BY tanggal DESC, id DESC
        """
        cursor.execute(query, (user_id,))
        rows = cursor.fetchall()
        if not rows:
            return pd.DataFrame(
                columns=[
                    "id",
                    "tanggal",
                    "jenis_transaksi",
                    "kategori",
                    "keterangan",
                    "nominal",
                    "created_at",
                ]
            )
        df = pd.DataFrame([dict(r) for r in rows])
        df["nominal"] = pd.to_numeric(df["nominal"], errors="coerce").fillna(0.0)
        return df
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and not conn.closed:
            conn.close()


def insert_transaction(
    user_id: int,
    tanggal: date,
    jenis_transaksi: str,
    kategori: str,
    keterangan: str,
    nominal: float,
) -> tuple[bool, str]:
    """Menyimpan data transaksi baru ke tabel transaksi di Supabase."""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        query = """
            INSERT INTO transaksi (user_id, tanggal, jenis_transaksi, kategori, keterangan, nominal)
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        cursor.execute(
            query,
            (user_id, tanggal, jenis_transaksi, kategori, keterangan, nominal),
        )
        conn.commit()
        return True, "Data transaksi berhasil disimpan ke database Supabase!"
    except DbError as err:
        return False, f"Gagal menyimpan transaksi: {err}"
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and not conn.closed:
            conn.close()


def _render_dashboard(user_id: int, nama: str) -> None:
    """Menampilkan halaman Dashboard / Beranda."""
    safe_nama = html.escape(str(nama))
    st.markdown(
        f"""
        <div class="neonav-hero">
            <h1>Selamat datang, {safe_nama}!</h1>
            <p>Kelola catatan pemasukan dan pengeluaran harian Anda secara terstruktur.
            Semua data tersimpan langsung ke database Supabase sehingga tetap tersedia saat aplikasi dibuka kembali.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    try:
        df = fetch_user_transactions(user_id)
    except DbError as err:
        st.error(f"Gagal mengambil data dari database: {err}")
        return

    total_pemasukan = (
        df.loc[df["jenis_transaksi"] == "Pemasukan", "nominal"].sum()
        if not df.empty
        else 0
    )
    total_pengeluaran = (
        df.loc[df["jenis_transaksi"] == "Pengeluaran", "nominal"].sum()
        if not df.empty
        else 0
    )
    saldo = total_pemasukan - total_pengeluaran
    jumlah_transaksi = len(df)

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Pemasukan", format_rupiah(total_pemasukan))
    col2.metric("Total Pengeluaran", format_rupiah(total_pengeluaran))
    col3.metric("Saldo Bersih", format_rupiah(saldo))
    col4.metric("Jumlah Transaksi", f"{jumlah_transaksi}")

    st.divider()
    if df.empty:
        st.info(
            "Belum ada data transaksi. Silakan buka menu **Tambah Data** untuk "
            "mencatat transaksi pertama Anda."
        )
        return

    left_col, right_col = st.columns([3, 2])
    with left_col:
        st.markdown("#### 🕒 5 Transaksi Terbaru")
        recent_df = df.head(5).copy()
        recent_df["Tanggal"] = pd.to_datetime(recent_df["tanggal"]).dt.strftime(
            "%d-%m-%Y"
        )
        recent_df["Nominal"] = recent_df["nominal"].apply(format_rupiah)
        display_recent = recent_df[
            ["Tanggal", "jenis_transaksi", "kategori", "keterangan", "Nominal"]
        ].rename(
            columns={
                "jenis_transaksi": "Jenis",
                "kategori": "Kategori",
                "keterangan": "Keterangan",
            }
        )
        st.dataframe(display_recent, use_container_width=True, hide_index=True)

    with right_col:
        st.markdown("#### 📊 Ringkasan per Kategori")
        pengeluaran_df = df[df["jenis_transaksi"] == "Pengeluaran"]
        if pengeluaran_df.empty:
            st.caption("Belum ada data pengeluaran untuk ditampilkan pada grafik.")
        else:
            chart_data = (
                pengeluaran_df.groupby("kategori")["nominal"]
                .sum()
                .sort_values(ascending=False)
            )
            st.bar_chart(chart_data)


def _render_input_data(user_id: int) -> None:
    """Menampilkan form Tambah / Input Data dan proses Simpan ke Supabase."""
    st.markdown(
        """
        <div class="neonav-hero">
            <h1>➕ Tambah Data Transaksi</h1>
            <p>Catat pemasukan atau pengeluaran baru secara detail ke database Supabase.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_tgl, col_jenis = st.columns(2)
    with col_tgl:
        tanggal = st.date_input("Tanggal Transaksi", value=date.today())
    with col_jenis:
        jenis_transaksi = st.selectbox(
            "Jenis Transaksi",
            options=["Pengeluaran", "Pemasukan"],
        )

    kategori_options = KATEGORI_BY_JENIS[jenis_transaksi]
    col_kat, col_nom = st.columns(2)
    with col_kat:
        kategori = st.selectbox("Kategori", options=kategori_options)
    with col_nom:
        nominal = st.number_input(
            "Nominal (Rp)",
            min_value=1,
            value=10000,
            step=1000,
            format="%d",
        )

    keterangan = st.text_input(
        "Keterangan",
        max_chars=255,
        placeholder="Contoh: Makan siang di kantin, Gaji bulanan, Bayar listrik",
    )

    if st.button("💾 Simpan Data", type="primary", use_container_width=True):
        keterangan_clean = keterangan.strip()
        if not keterangan_clean:
            st.warning("Keterangan transaksi tidak boleh kosong.")
            return
        if nominal <= 0:
            st.warning("Nominal transaksi harus lebih dari 0.")
            return

        sukses, pesan = insert_transaction(
            user_id=user_id,
            tanggal=tanggal,
            jenis_transaksi=jenis_transaksi,
            kategori=kategori,
            keterangan=keterangan_clean,
            nominal=float(nominal),
        )
        if sukses:
            st.success(pesan)
        else:
            st.error(pesan)


def _render_lihat_data(user_id: int) -> None:
    """Mengambil data dari database (SELECT) dan menampilkannya dalam tabel."""
    st.markdown(
        """
        <div class="neonav-hero">
            <h1>📋 Lihat Data Transaksi</h1>
            <p>Data di bawah ini diambil langsung dari tabel <code>transaksi</code> di Supabase.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    try:
        df = fetch_user_transactions(user_id)
    except DbError as err:
        st.error(f"Gagal membaca data dari Supabase: {err}")
        return

    if df.empty:
        st.info("Belum ada data transaksi yang tersimpan di database.")
        return

    f_col1, f_col2, f_col3 = st.columns(3)
    with f_col1:
        filter_jenis = st.selectbox(
            "Filter Jenis Transaksi",
            options=["Semua", "Pemasukan", "Pengeluaran"],
        )
    with f_col2:
        semua_kategori = ["Semua"] + sorted(df["kategori"].unique().tolist())
        filter_kategori = st.selectbox("Filter Kategori", options=semua_kategori)
    with f_col3:
        kata_kunci = st.text_input(
            "Cari Keterangan",
            placeholder="Ketik kata kunci...",
        ).strip()

    filtered_df = df.copy()
    if filter_jenis != "Semua":
        filtered_df = filtered_df[filtered_df["jenis_transaksi"] == filter_jenis]
    if filter_kategori != "Semua":
        filtered_df = filtered_df[filtered_df["kategori"] == filter_kategori]
    if kata_kunci:
        filtered_df = filtered_df[
            filtered_df["keterangan"].str.contains(kata_kunci, case=False, na=False)
        ]

    total_in = filtered_df.loc[
        filtered_df["jenis_transaksi"] == "Pemasukan", "nominal"
    ].sum()
    total_out = filtered_df.loc[
        filtered_df["jenis_transaksi"] == "Pengeluaran", "nominal"
    ].sum()

    m1, m2, m3 = st.columns(3)
    m1.metric("Total Pemasukan (Filter)", format_rupiah(total_in))
    m2.metric("Total Pengeluaran (Filter)", format_rupiah(total_out))
    m3.metric("Selisih", format_rupiah(total_in - total_out))

    if filtered_df.empty:
        st.warning("Tidak ada transaksi yang cocok dengan filter yang dipilih.")
        return

    table_df = filtered_df.copy()
    table_df["Tanggal"] = pd.to_datetime(table_df["tanggal"]).dt.strftime("%d-%m-%Y")
    table_df["Nominal (Rp)"] = table_df["nominal"].apply(format_rupiah)
    display_df = table_df[
        ["id", "Tanggal", "jenis_transaksi", "kategori", "keterangan", "Nominal (Rp)"]
    ].rename(
        columns={
            "id": "ID",
            "jenis_transaksi": "Jenis Transaksi",
            "kategori": "Kategori",
            "keterangan": "Keterangan",
        }
    )

    st.dataframe(display_df, use_container_width=True, hide_index=True)

    csv_data = filtered_df[
        ["id", "tanggal", "jenis_transaksi", "kategori", "keterangan", "nominal"]
    ].to_csv(index=False)
    st.download_button(
        label="⬇️ Unduh Data (CSV)",
        data=csv_data,
        file_name="laporan_keuangan_pribadi.csv",
        mime="text/csv",
    )


def show_menu() -> None:
    """Menampilkan navigasi menu utama bergaya NeoNav setelah pengguna berhasil login."""
    inject_neonav_theme()

    user_id = st.session_state.get("user_id")
    nama = st.session_state.get("nama", "Pengguna")
    username = st.session_state.get("username", "-")

    safe_nama = html.escape(str(nama))
    safe_username = html.escape(str(username))
    render_neonav_navbar(
        right_badge=f"👤 {safe_nama} (@{safe_username})",
        nav_items=["🏠 Dashboard", "➕ Tambah Data", "📋 Lihat Data", "🚪 Logout"],
    )

    nav_col, logout_col = st.columns([5, 1])
    with nav_col:
        pilihan = st.radio(
            "Navigasi Menu",
            options=["🏠 Dashboard", "➕ Tambah Data", "📋 Lihat Data"],
            horizontal=True,
            label_visibility="collapsed",
        )
    with logout_col:
        if st.button("🚪 Logout", use_container_width=True):
            st.session_state["logged_in"] = False
            st.session_state["user_id"] = None
            st.session_state["nama"] = None
            st.session_state["username"] = None
            st.rerun()

    st.write("")

    if pilihan == "🏠 Dashboard":
        _render_dashboard(user_id, nama)
    elif pilihan == "➕ Tambah Data":
        _render_input_data(user_id)
    elif pilihan == "📋 Lihat Data":
        _render_lihat_data(user_id)

    render_neonav_footer()
    inject_neonav_scripts()
