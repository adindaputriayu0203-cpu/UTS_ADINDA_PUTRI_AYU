import hashlib
import streamlit as st

from menu import (
    DbError,
    get_db_connection,
    get_dict_cursor,
    init_database,
    inject_neonav_scripts,
    inject_neonav_theme,
    render_neonav_footer,
    render_neonav_navbar,
    show_menu,
)


st.set_page_config(
    page_title="DompetKu - Aplikasi Keuangan Pribadi",
    page_icon="💰",
    layout="wide",
)


def hash_password(password: str) -> str:
    """Mengenkripsi password menggunakan SHA-256 sebelum disimpan/dibandingkan."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def init_session_state() -> None:
    """Menginisialisasi nilai default pada st.session_state."""
    defaults = {
        "logged_in": False,
        "user_id": None,
        "nama": None,
        "username": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def register_user(nama: str, username: str, password: str) -> tuple[bool, str]:
    """Mendaftarkan akun pengguna baru ke tabel users di Supabase."""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
        if cursor.fetchone() is not None:
            return False, "Username sudah digunakan. Silakan pilih username lain."

        hashed_pw = hash_password(password)
        cursor.execute(
            "INSERT INTO users (nama, username, password) VALUES (%s, %s, %s)",
            (nama, username, hashed_pw),
        )
        conn.commit()
        return True, "Registrasi berhasil! Silakan login menggunakan akun Anda."
    except DbError as err:
        return False, f"Terjadi kesalahan database saat registrasi: {err}"
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and not conn.closed:
            conn.close()


def authenticate_user(username: str, password: str) -> tuple[bool, dict | str]:
    """Memeriksa kecocokan username dan password terhadap tabel users di Supabase."""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = get_dict_cursor(conn)

        hashed_pw = hash_password(password)
        cursor.execute(
            "SELECT id, nama, username FROM users WHERE username = %s AND password = %s",
            (username, hashed_pw),
        )
        user = cursor.fetchone()
        if user is None:
            return False, "Login gagal! Username atau password salah."
        return True, dict(user)
    except DbError as err:
        return False, f"Terjadi kesalahan database saat login: {err}"
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and not conn.closed:
            conn.close()


def render_auth_page() -> None:
    """Menampilkan halaman awal bergaya NeoNav berisi pilihan Login dan Register."""
    inject_neonav_theme()
    render_neonav_navbar(right_badge="🔐 Autentikasi Akun")

    _, center_col, _ = st.columns([1, 2, 1])
    with center_col:
        st.markdown(
            """
            <div class="neonav-hero" style="text-align: center;">
                <h1>DompetKu</h1>
                <p>Aplikasi Pencatatan Keuangan Pribadi berbasis Streamlit &amp; Supabase</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        tab_login, tab_register = st.tabs(["🔐 Login", "📝 Register"])

        with tab_login:
            with st.form("form_login"):
                login_username = st.text_input(
                    "Username",
                    placeholder="Masukkan username Anda",
                )
                login_password = st.text_input(
                    "Password",
                    type="password",
                    placeholder="Masukkan password Anda",
                )
                submit_login = st.form_submit_button(
                    "Masuk", type="primary", use_container_width=True
                )

            if submit_login:
                username_clean = login_username.strip()
                if not username_clean or not login_password:
                    st.warning("Username dan password wajib diisi.")
                else:
                    ok, result = authenticate_user(username_clean, login_password)
                    if ok and isinstance(result, dict):
                        st.session_state["logged_in"] = True
                        st.session_state["user_id"] = result["id"]
                        st.session_state["nama"] = result["nama"]
                        st.session_state["username"] = result["username"]
                        st.success(f"Login berhasil! Selamat datang, {result['nama']}.")
                        st.rerun()
                    else:
                        st.error(str(result))

        with tab_register:
            with st.form("form_register", clear_on_submit=False):
                reg_nama = st.text_input(
                    "Nama Lengkap",
                    placeholder="Contoh: Adinda Putri Ayu",
                )
                reg_username = st.text_input(
                    "Username",
                    placeholder="Contoh: adinda_putri",
                )
                reg_password = st.text_input(
                    "Password",
                    type="password",
                    placeholder="Minimal 6 karakter",
                )
                reg_confirm = st.text_input(
                    "Konfirmasi Password",
                    type="password",
                    placeholder="Ulangi password",
                )
                submit_register = st.form_submit_button(
                    "Daftar Akun", type="primary", use_container_width=True
                )

            if submit_register:
                nama_clean = reg_nama.strip()
                username_clean = reg_username.strip()
                if not nama_clean or not username_clean or not reg_password:
                    st.warning("Semua kolom wajib diisi.")
                elif " " in username_clean:
                    st.warning("Username tidak boleh mengandung spasi.")
                elif len(reg_password) < 6:
                    st.warning("Password minimal terdiri dari 6 karakter.")
                elif reg_password != reg_confirm:
                    st.warning("Konfirmasi password tidak cocok.")
                else:
                    ok, msg = register_user(nama_clean, username_clean, reg_password)
                    if ok:
                        st.success(msg)
                    else:
                        st.error(msg)

    render_neonav_footer()
    inject_neonav_scripts()


def main() -> None:
    init_session_state()

    db_ok, db_msg = init_database()
    if not db_ok:
        inject_neonav_theme()
        render_neonav_navbar(right_badge="⚠️ Status Database")
        st.error(db_msg)
        st.info(
            "Pastikan koneksi PostgreSQL Supabase sudah dikonfigurasi melalui "
            "environment variable (`SUPABASE_DB_URL` atau `SUPABASE_DB_HOST`, "
            "`SUPABASE_DB_USER`, `SUPABASE_DB_PASSWORD`) atau file `.streamlit/secrets.toml`."
        )
        render_neonav_footer()
        inject_neonav_scripts()
        st.stop()

    if st.session_state["logged_in"]:
        show_menu()
    else:
        render_auth_page()


if __name__ == "__main__":
    main()
