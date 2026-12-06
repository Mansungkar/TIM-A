import hashlib
import secrets
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd

# Lokasi penyimpanan database lokal (nantinya mudah dimigrasi ke MySQL/XAMPP karena kuerinya standar SQL)
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)
DB_PATH = DATA_DIR / "stokpintar_saas.db"


def get_connection() -> sqlite3.Connection:
    """Membuka koneksi ke database SQLite dengan dukungan row factory."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _hash_password(password: str, salt: Optional[str] = None) -> Tuple[str, str]:
    """Mengenkripsi password menggunakan SHA-256 + salt acak."""
    if not salt:
        salt = secrets.token_hex(16)
    hashed = hashlib.sha256(f"{salt}:{password}".encode("utf-8")).hexdigest()
    return hashed, salt


def _generate_invite_code() -> str:
    """Membuat kode undangan unik untuk setiap toko baru (contoh: TK-4821)."""
    angka = secrets.randbelow(9000) + 1000
    return f"TK-{angka}"


def init_db():
    """Membuat tabel multi-tenant (stores, users, transaksi, stok) jika belum ada."""
    conn = get_connection()
    cur = conn.cursor()

    # 1. Tabel Toko (Tenant Isolation)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS stores (
            store_id INTEGER PRIMARY KEY AUTOINCREMENT,
            store_name TEXT NOT NULL,
            invite_code TEXT UNIQUE NOT NULL,
            lead_time_days INTEGER DEFAULT 3,
            safety_factor REAL DEFAULT 1.5,
            wa_supplier TEXT DEFAULT '',
            ai_data_sharing INTEGER DEFAULT 1,
            created_at TEXT NOT NULL
        );
    """)

    # 2. Tabel Pengguna & Hak Akses (RBAC: Owner, Admin Gudang, Kasir)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            store_id INTEGER NOT NULL,
            full_name TEXT NOT NULL,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('Owner', 'Admin Gudang', 'Kasir')),
            is_active INTEGER DEFAULT 1,
            created_at TEXT NOT NULL,
            FOREIGN KEY (store_id) REFERENCES stores(store_id) ON DELETE CASCADE
        );
    """)

    # 3. Tabel Histori Transaksi Penjualan (Terkunci per store_id)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS sales_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            store_id INTEGER NOT NULL,
            tanggal TEXT NOT NULL,
            sku TEXT NOT NULL,
            nama_produk TEXT NOT NULL,
            terjual REAL NOT NULL,
            harga_satuan REAL DEFAULT 0,
            FOREIGN KEY (store_id) REFERENCES stores(store_id) ON DELETE CASCADE
        );
    """)

    # 4. Tabel Stok Gudang Saat Ini (Terkunci per store_id)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS current_stock (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            store_id INTEGER NOT NULL,
            sku TEXT NOT NULL,
            nama_produk TEXT NOT NULL,
            stok_saat_ini REAL NOT NULL DEFAULT 0,
            harga_beli REAL NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL,
            UNIQUE(store_id, sku),
            FOREIGN KEY (store_id) REFERENCES stores(store_id) ON DELETE CASCADE
        );
    """)

    conn.commit()
    conn.close()


# =====================================================================
# FUNGSI AUTENTIKASI & MULTI-TENANT (DAFTAR TOKO, GABUNG KODE, LOGIN)
# =====================================================================

def register_new_store(store_name: str, owner_name: str, username: str, password: str) -> Tuple[bool, str]:
    """Mendaftarkan toko baru beserta akun Owner pertamanya."""
    init_db()
    conn = get_connection()
    cur = conn.cursor()
    try:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        invite_code = _generate_invite_code()
        while cur.execute("SELECT 1 FROM stores WHERE invite_code = ?", (invite_code,)).fetchone():
            invite_code = _generate_invite_code()

        cur.execute(
            "INSERT INTO stores (store_name, invite_code, created_at) VALUES (?, ?, ?)",
            (store_name.strip(), invite_code, now),
        )
        store_id = cur.lastrowid

        pw_hash, salt = _hash_password(password)
        cur.execute(
            """
            INSERT INTO users (store_id, full_name, username, password_hash, salt, role, created_at)
            VALUES (?, ?, ?, ?, ?, 'Owner', ?)
            """,
            (store_id, owner_name.strip(), username.strip().lower(), pw_hash, salt, now),
        )
        conn.commit()
        return True, f"Toko '{store_name}' berhasil dibuat! Kode Undangan Staf Anda: {invite_code}"
    except sqlite3.IntegrityError:
        return False, "Username sudah digunakan. Silakan pilih username lain."
    finally:
        conn.close()


def join_existing_store(invite_code: str, full_name: str, username: str, password: str, role: str = "Kasir") -> Tuple[bool, str]:
    """Mendaftarkan akun staf (Admin Gudang / Kasir) ke toko yang sudah ada via Kode Undangan."""
    init_db()
    if role not in ("Admin Gudang", "Kasir"):
        return False, "Peran pendaftaran staf hanya diperbolehkan untuk Admin Gudang atau Kasir."

    conn = get_connection()
    cur = conn.cursor()
    try:
        store = cur.execute(
            "SELECT store_id, store_name FROM stores WHERE invite_code = ?",
            (invite_code.strip().upper(),),
        ).fetchone()
        if not store:
            return False, "Kode Undangan Toko tidak ditemukan. Periksa kembali kode dari Owner."

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        pw_hash, salt = _hash_password(password)
        cur.execute(
            """
            INSERT INTO users (store_id, full_name, username, password_hash, salt, role, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (store["store_id"], full_name.strip(), username.strip().lower(), pw_hash, salt, role, now),
        )
        conn.commit()
        return True, f"Berhasil bergabung ke toko '{store['store_name']}' sebagai {role}."
    except sqlite3.IntegrityError:
        return False, "Username sudah terdaftar. Gunakan username lain."
    finally:
        conn.close()


def authenticate_user(username: str, password: str) -> Optional[Dict]:
    """Memverifikasi login pengguna dan mengembalikan profil lengkap beserta data tokonya."""
    init_db()
    conn = get_connection()
    row = conn.execute(
        """
        SELECT u.user_id, u.store_id, u.full_name, u.username, u.password_hash, u.salt, u.role, u.is_active,
               s.store_name, s.invite_code, s.lead_time_days, s.safety_factor, s.wa_supplier, s.ai_data_sharing
        FROM users u
        JOIN stores s ON u.store_id = s.store_id
        WHERE u.username = ?
        """,
        (username.strip().lower(),),
    ).fetchone()
    conn.close()

    if not row or not row["is_active"]:
        return None

    pw_hash, _ = _hash_password(password, row["salt"])
    if pw_hash != row["password_hash"]:
        return None

    return dict(row)


# =====================================================================
# MANAJEMEN TIM (RBAC) & PENGATURAN PRIVASI TOKO (KHUSUS OWNER)
# =====================================================================

def get_store_members(store_id: int) -> pd.DataFrame:
    """Mengambil daftar seluruh anggota tim pada toko tertentu."""
    conn = get_connection()
    df = pd.read_sql_query(
        """
        SELECT user_id, full_name AS Nama, username AS Username, role AS Peran,
               CASE WHEN is_active = 1 THEN 'Aktif' ELSE 'Nonaktif' END AS Status,
               created_at AS Bergabung
        FROM users
        WHERE store_id = ?
        ORDER BY user_id ASC
        """,
        conn,
        params=(store_id,),
    )
    conn.close()
    return df


def update_member_role_or_status(store_id: int, target_user_id: int, new_role: str, is_active: int) -> bool:
    """Mengubah hak akses atau status aktif anggota staf dalam satu toko."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        UPDATE users
        SET role = ?, is_active = ?
        WHERE user_id = ? AND store_id = ?
        """,
        (new_role, is_active, target_user_id, store_id),
    )
    changed = cur.rowcount > 0
    conn.commit()
    conn.close()
    return changed


def update_store_settings(store_id: int, lead_time_days: int, safety_factor: float, wa_supplier: str, ai_data_sharing: int):
    """Memperbarui parameter restock, kontak supplier WA, dan izin privasi AI lokal."""
    conn = get_connection()
    conn.execute(
        """
        UPDATE stores
        SET lead_time_days = ?, safety_factor = ?, wa_supplier = ?, ai_data_sharing = ?
        WHERE store_id = ?
        """,
        (lead_time_days, safety_factor, wa_supplier.strip(), ai_data_sharing, store_id),
    )
    conn.commit()
    conn.close()


# =====================================================================
# OPERASI DATA TRANSAKSI & STOK TERISOLASI PER STORE_ID
# =====================================================================

def save_sales_data(store_id: int, df_sales: pd.DataFrame, replace_existing: bool = True):
    """Menyimpan histori transaksi penjualan ke database yang terkunci pada store_id."""
    conn = get_connection()
    cur = conn.cursor()
    if replace_existing:
        cur.execute("DELETE FROM sales_history WHERE store_id = ?", (store_id,))

    records = [
        (
            store_id,
            str(row["tanggal"])[:10],
            str(row["sku"]),
            str(row["nama_produk"]),
            float(row["terjual"]),
            float(row.get("harga_satuan", 0)),
        )
        for _, row in df_sales.iterrows()
    ]
    cur.executemany(
        """
        INSERT INTO sales_history (store_id, tanggal, sku, nama_produk, terjual, harga_satuan)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        records,
    )

    # Sinkronkan daftar SKU unik ke tabel stok saat ini jika belum ada
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    unique_skus = df_sales[["sku", "nama_produk"]].drop_duplicates(subset=["sku"])
    for _, item in unique_skus.iterrows():
        cur.execute(
            """
            INSERT OR IGNORE INTO current_stock (store_id, sku, nama_produk, stok_saat_ini, harga_beli, updated_at)
            VALUES (?, ?, ?, 0, 0, ?)
            """,
            (store_id, str(item["sku"]), str(item["nama_produk"]), now),
        )

    conn.commit()
    conn.close()


def load_sales_data(store_id: int) -> pd.DataFrame:
    """Mengambil histori transaksi khusus milik toko yang sedang login."""
    conn = get_connection()
    df = pd.read_sql_query(
        """
        SELECT tanggal, sku, nama_produk, terjual, harga_satuan
        FROM sales_history
        WHERE store_id = ?
        ORDER BY tanggal ASC
        """,
        conn,
        params=(store_id,),
    )
    conn.close()
    if not df.empty:
        df["tanggal"] = pd.to_datetime(df["tanggal"])
    return df


def load_current_stock(store_id: int) -> pd.DataFrame:
    """Mengambil data stok fisik gudang khusus milik toko yang sedang login."""
    conn = get_connection()
    df = pd.read_sql_query(
        """
        SELECT sku, nama_produk, stok_saat_ini, harga_beli, updated_at
        FROM current_stock
        WHERE store_id = ?
        ORDER BY nama_produk ASC
        """,
        conn,
        params=(store_id,),
    )
    conn.close()
    return df


def upsert_stock_items(store_id: int, df_stock: pd.DataFrame):
    """Memperbarui atau menambahkan stok fisik produk untuk toko tertentu."""
    conn = get_connection()
    cur = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    for _, row in df_stock.iterrows():
        cur.execute(
            """
            INSERT INTO current_stock (store_id, sku, nama_produk, stok_saat_ini, harga_beli, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(store_id, sku) DO UPDATE SET
                nama_produk = excluded.nama_produk,
                stok_saat_ini = excluded.stok_saat_ini,
                harga_beli = excluded.harga_beli,
                updated_at = excluded.updated_at
            """,
            (
                store_id,
                str(row["sku"]),
                str(row["nama_produk"]),
                float(row["stok_saat_ini"]),
                float(row.get("harga_beli", 0)),
                now,
            ),
        )
    conn.commit()
    conn.close()


def delete_all_store_data(store_id: int):
    """Menghapus seluruh transaksi dan stok toko (fitur kontrol privasi Owner)."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM sales_history WHERE store_id = ?", (store_id,))
    cur.execute("DELETE FROM current_stock WHERE store_id = ?", (store_id,))
    conn.commit()
    conn.close()