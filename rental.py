import mysql.connector
from datetime import datetime, date
import random

# ================== DATABASE ==================
class Database:
    def __init__(self):
        self.conn = mysql.connector.connect(
            host="localhost",
            user="root",      
            password="",      
            database="rental_db"
        )
        self.cursor = self.conn.cursor(dictionary=True)

    def execute(self, query, params=None):
        self.cursor.execute(query, params or ())
        self.conn.commit()

    def fetchall(self, query, params=None):
        self.cursor.execute(query, params or ())
        return self.cursor.fetchall()

    def fetchone(self, query, params=None):
        self.cursor.execute(query, params or ())
        return self.cursor.fetchone()


# ================== USERS (Login) ==================
class User:
    def __init__(self, db: Database):
        self.db = db

    def _ensure_dob_column(self):
        """Tambah kolom dob DATE jika belum ada (toleran jika gagal)."""
        try:
            self.db.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS dob DATE")
        except Exception:
            try:
                self.db.execute("ALTER TABLE users ADD COLUMN dob DATE")
            except Exception:
                pass

    def create(self, username, password, role="staff", dob=None):
        """
        Jika dob diisi, simpan (format 'YYYY-MM-DD' atau datetime.date).
        """
        # pastikan kolom dob ada agar tidak gagal saat insert dengan kolom dob
        self._ensure_dob_column()

        if dob:
            # terima string atau date/datetime
            if isinstance(dob, (datetime, date)):
                dob_val = dob.strftime("%Y-%m-%d")
            else:
                dob_val = str(dob)
            try:
                self.db.execute(
                    "INSERT INTO users (username, password, role, dob) VALUES (%s, %s, %s, %s)",
                    (username, password, role, dob_val)
                )
            except Exception:
                # fallback ke insert tanpa dob
                self.db.execute(
                    "INSERT INTO users (username, password, role) VALUES (%s, %s, %s)",
                    (username, password, role)
                )
        else:
            self.db.execute(
                "INSERT INTO users (username, password, role) VALUES (%s, %s, %s)",
                (username, password, role)
            )
        print("✅ User berhasil ditambahkan")

    def login(self, username, password):
        user = self.db.fetchone("SELECT * FROM users WHERE username=%s AND password=%s",
                                (username, password))
        if user:
            print(f"✅ Login berhasil, selamat datang {user['role']} {user['username']}")
            return True
        else:
            print("❌ Login gagal")
            return False

    def reset_password(self, username):
        """
        Lupa password dengan verifikasi tanggal lahir + OTP.
        Alur:
        - Cari user berdasarkan username
        - Minta tanggal lahir (jika tersimpan, cocokkan; jika belum tersimpan,
          tawarkan menyimpan tanggal lahir terlebih dahulu)
        - Kirim OTP (simulasi print), minta input OTP (3 percobaan)
        - Jika OTP benar, minta password baru dan konfirmasi -> update
        """
        # pastikan kolom dob ada agar SELECT memberi key 'dob' bila tersedia
        self._ensure_dob_column()

        u = self.db.fetchone("SELECT * FROM users WHERE username=%s", (username,))
        if not u:
            print("❌ Username tidak ditemukan.")
            return False

        # minta tanggal lahir untuk verifikasi / jika belum ada, bisa di-set
        dob_input = input("Masukkan tanggal lahir (YYYY-MM-DD) untuk verifikasi: ").strip()
        try:
            dob_entered = datetime.strptime(dob_input, "%Y-%m-%d").date()
        except ValueError:
            print("❌ Format tanggal lahir tidak valid.")
            return False

        stored_dob = u.get("dob") if isinstance(u, dict) else None
        # jika stored_dob ada, ubah ke date untuk perbandingan
        if stored_dob:
            if isinstance(stored_dob, datetime):
                stored_dob = stored_dob.date()
            elif isinstance(stored_dob, str):
                try:
                    stored_dob = datetime.strptime(stored_dob, "%Y-%m-%d").date()
                except Exception:
                    stored_dob = None

        if stored_dob:
            if stored_dob != dob_entered:
                print("❌ Tanggal lahir tidak cocok.")
                return False
        else:
            # tidak ada DOB tersimpan -> tawarkan menyimpan (opsional)
            save = input("Tanggal lahir belum tersimpan. Simpan tanggal lahir ini ke akun? (y/n): ").strip().lower()
            if save == "y":
                try:
                    self.db.execute("UPDATE users SET dob=%s WHERE username=%s", (dob_entered.strftime("%Y-%m-%d"), username))
                    print("✅ Tanggal lahir disimpan.")
                except Exception:
                    print("⚠️ Gagal menyimpan tanggal lahir (abaikan jika tidak ingin disimpan).")

        # generate OTP 6 digit (simulasi kirim)
        otp = f"{random.randint(0, 999999):06d}"
        print(f"[SIMULASI] OTP dikirim: {otp}")  # di produksi, kirim via email/SMS

        attempts = 3
        while attempts > 0:
            entered = input("Masukkan OTP: ").strip()
            if entered == otp:
                # OTP valid -> minta password baru
                new_pass = input("Masukkan password baru: ")
                confirm = input("Konfirmasi password baru: ")
                if new_pass != confirm:
                    print("❌ Password tidak cocok.")
                    return False
                self.db.execute("UPDATE users SET password=%s WHERE username=%s", (new_pass, username))
                print("✅ Password berhasil diubah.")
                return True
            attempts -= 1
            print(f"❌ OTP salah. Sisa percobaan: {attempts}")
        print("❌ Gagal verifikasi OTP.")
        return False


# ================== CUSTOMERS ==================
class Customer:
    def __init__(self, db: Database):
        self.db = db

    def create(self, name, phone, email):
        self.db.execute(
            "INSERT INTO customers (name, phone, email) VALUES (%s, %s, %s)",
            (name, phone, email)
        )
        print("✅ Pelanggan berhasil ditambahkan")

    def read(self):
        data = self.db.fetchall("SELECT * FROM customers")
        print("\n=== Data Pelanggan ===")
        for row in data:
            print(row)

    def update(self, customer_id, name=None, phone=None, email=None):
        c = self.db.fetchone("SELECT * FROM customers WHERE id=%s", (customer_id,))
        if not c:
            print("❌ Pelanggan tidak ditemukan.")
            return

        new_name = name if name else c['name']
        new_phone = phone if phone else c['phone']
        new_email = email if email else c['email']

        self.db.execute(
            "UPDATE customers SET name=%s, phone=%s, email=%s WHERE id=%s",
            (new_name, new_phone, new_email, customer_id)
        )
        print("✅ Data pelanggan berhasil diperbarui.")

    def delete(self, customer_id):
        ongoing = self.db.fetchone(
            "SELECT COUNT(*) AS cnt FROM rentals WHERE customer_id=%s AND status='ongoing'",
            (customer_id,)
        )
        if ongoing and ongoing["cnt"] > 0:
            print("❌ Pelanggan tidak bisa dihapus: masih ada penyewaan yang berlangsung.")
            return

        c = self.db.fetchone("SELECT * FROM customers WHERE id=%s", (customer_id,))
        if not c:
            print("❌ Pelanggan tidak ditemukan.")
            return

        confirm = input(f"Yakin mau hapus pelanggan ID {customer_id} ({c['name']})? (y/n): ")
        if confirm.lower() != 'y':
            print("Batal hapus.")
            return

        self.db.execute("DELETE FROM customers WHERE id=%s", (customer_id,))
        print("✅ Pelanggan berhasil dihapus.")


# ================== VEHICLES ==================
class Vehicle:
    def __init__(self, db: Database):
        self.db = db

    def create(self, brand, model, year, price_per_day):
        self.db.execute(
            "INSERT INTO vehicles (brand, model, year, price_per_day) VALUES (%s, %s, %s, %s)",
            (brand, model, year, price_per_day)
        )
        print("✅ Kendaraan berhasil ditambahkan")

    def read_available(self):
        data = self.db.fetchall("SELECT * FROM vehicles WHERE available=TRUE")
        print("\n=== Kendaraan Tersedia ===")
        for v in data:
            print(v)

    def update(self, vehicle_id, brand=None, model=None, year=None, price_per_day=None):
        v = self.db.fetchone("SELECT * FROM vehicles WHERE id=%s", (vehicle_id,))
        if not v:
            print("❌ Kendaraan tidak ditemukan.")
            return

        new_brand = brand if brand else v['brand']
        new_model = model if model else v['model']
        new_year = year if year else v['year']
        new_price = price_per_day if price_per_day else v['price_per_day']

        self.db.execute(
            "UPDATE vehicles SET brand=%s, model=%s, year=%s, price_per_day=%s WHERE id=%s",
            (new_brand, new_model, new_year, new_price, vehicle_id)
        )
        print("✅ Data kendaraan berhasil diperbarui.")

    def delete(self, vehicle_id):
        ongoing = self.db.fetchone(
            "SELECT COUNT(*) AS cnt FROM rentals WHERE vehicle_id=%s AND status='ongoing'",
            (vehicle_id,)
        )
        if ongoing and ongoing["cnt"] > 0:
            print("❌ Kendaraan tidak bisa dihapus: masih ada penyewaan yang berlangsung.")
            return

        v = self.db.fetchone("SELECT * FROM vehicles WHERE id=%s", (vehicle_id,))
        if not v:
            print("❌ Kendaraan tidak ditemukan.")
            return

        confirm = input(f"Yakin mau hapus kendaraan ID {vehicle_id} ({v['brand']} {v['model']})? (y/n): ")
        if confirm.lower() != 'y':
            print("Batal hapus.")
            return

        self.db.execute("DELETE FROM vehicles WHERE id=%s", (vehicle_id,))
        print("✅ Kendaraan berhasil dihapus.")


# ================== RENTALS ==================
class Rental:
    def __init__(self, db: Database):
        self.db = db

    def create(self, vehicle_id, customer_id, rent_date):
        self.db.execute("UPDATE vehicles SET available=FALSE WHERE id=%s", (vehicle_id,))
        self.db.execute(
            "INSERT INTO rentals (vehicle_id, customer_id, rent_date, status) VALUES (%s, %s, %s, %s)",
            (vehicle_id, customer_id, rent_date, "ongoing")
        )
        print("✅ Penyewaan berhasil dicatat")

    def return_vehicle(self, rental_id, return_date):
        self.db.execute("UPDATE rentals SET return_date=%s, status='returned' WHERE id=%s",
                        (return_date, rental_id))
        rental = self.db.fetchone("SELECT vehicle_id FROM rentals WHERE id=%s", (rental_id,))
        if rental:
            self.db.execute("UPDATE vehicles SET available=TRUE WHERE id=%s", (rental["vehicle_id"],))
        print("✅ Kendaraan berhasil dikembalikan")


# ================== PAYMENTS ==================
class Payment:
    def __init__(self, db: Database):
        self.db = db

    def _ensure_dp_column(self):
        """Coba tambahkan kolom dp_amount jika belum ada (abaikan error jika gagal)."""
        try:
            self.db.execute("ALTER TABLE payments ADD COLUMN dp_amount DECIMAL(12,2) DEFAULT 0")
        except Exception:
            pass

    def create(self, rental_id):
        data = self.db.fetchone("""
            SELECT r.rent_date, r.return_date, v.price_per_day
            FROM rentals r
            JOIN vehicles v ON r.vehicle_id = v.id
            WHERE r.id=%s
        """, (rental_id,))

        if not data or not data["return_date"]:
            print("❌ Data tidak valid atau kendaraan belum dikembalikan")
            return

        # hitung total
        rent_date = data["rent_date"]
        return_date = data["return_date"]
        # jika tanggal berupa string/datetime, pastikan pengurangan bekerja
        if isinstance(rent_date, str):
            try:
                rent_date = datetime.strptime(rent_date, "%Y-%m-%d")
            except Exception:
                rent_date = datetime.fromisoformat(rent_date)
        if isinstance(return_date, str):
            try:
                return_date = datetime.strptime(return_date, "%Y-%m-%d")
            except Exception:
                return_date = datetime.fromisoformat(return_date)

        days = (return_date - rent_date).days
        if days <= 0:
            days = 1
        total_cost = days * float(data["price_per_day"])

        # pastikan kolom dp ada
        self._ensure_dp_column()

        # tanya pilihan pembayaran
        while True:
            choice = input(f"Total: Rp{total_cost:,.2f}. Bayar penuh sekarang? (y = penuh / n = DP): ").strip().lower()
            if choice in ("y", "n"):
                break
            print("Pilihan tidak valid. Masukkan 'y' atau 'n'.")

        if choice == "y":
            dp_amount = float(total_cost)
            paid = True
        else:
            dp_in = input("Masukkan jumlah DP (angka): ").strip().replace(",", "")
            try:
                dp_amount = float(dp_in)
                if dp_amount < 0:
                    print("❌ DP tidak boleh negatif")
                    return
            except ValueError:
                print("❌ Nilai DP tidak valid")
                return
            paid = dp_amount >= float(total_cost)

        # simpan pembayaran (coba dengan kolom dp_amount)
        try:
            self.db.execute(
                "INSERT INTO payments (rental_id, total_cost, dp_amount, paid) VALUES (%s, %s, %s, %s)",
                (rental_id, float(total_cost), float(dp_amount), paid)
            )
        except Exception:
            # fallback ke insert tanpa dp_amount (jika kolom tidak ada)
            try:
                self.db.execute(
                    "INSERT INTO payments (rental_id, total_cost, paid) VALUES (%s, %s, %s)",
                    (rental_id, float(total_cost), paid)
                )
                print("⚠️ Kolom dp_amount tidak tersedia di DB — menyimpan tanpa nilai DP.")
            except Exception as e:
                print("❌ Gagal menyimpan pembayaran:", e)
                return

        sisa = float(total_cost) - float(dp_amount)
        if sisa <= 0:
            print(f"💰 Pembayaran penuh tercatat. Total: Rp{total_cost:,.2f}")
        else:
            print(f"💰 DP tercatat: Rp{dp_amount:,.2f} | Sisa: Rp{sisa:,.2f} | Status lunas: {'Ya' if paid else 'Belum'}")

    def list_transactions(self):
        """
        Tampilkan daftar transaksi (rental + pembayaran) dalam format tabel rapi,
        menampilkan kolom DP dan Sisa.
        """
        rows = self.db.fetchall("""
            SELECT r.id AS rental_id, r.rent_date, r.return_date, r.status,
                   c.name AS customer, v.brand, v.model, v.price_per_day,
                   p.total_cost, p.dp_amount, p.paid
            FROM rentals r
            JOIN customers c ON r.customer_id = c.id
            JOIN vehicles v ON r.vehicle_id = v.id
            LEFT JOIN payments p ON p.rental_id = r.id
            ORDER BY r.rent_date DESC
        """)
        print("\n=== Daftar Transaksi ===")
        if not rows:
            print("Tidak ada transaksi.")
            return

        def fmt_date(d):
            if d is None:
                return "-"
            if isinstance(d, datetime):
                return d.strftime("%Y-%m-%d")
            try:
                return str(d)[:10]
            except Exception:
                return str(d)

        formatted = []
        for row in rows:
            rent_date = fmt_date(row.get('rent_date'))
            return_date = fmt_date(row.get('return_date'))
            vehicle = f"{row.get('brand','')} {row.get('model','')}".strip()
            total = None if row.get('total_cost') is None else float(row['total_cost'])
            dp = None if row.get('dp_amount') is None else float(row['dp_amount'])
            paid = row.get('paid')
            total_disp = "-" if total is None else f"Rp{total:,.2f}"
            dp_disp = "-" if dp is None else f"Rp{dp:,.2f}"
            sisa_val = None
            if total is not None:
                sisa_val = total - (dp or 0.0)
            sisa_disp = "-" if sisa_val is None else f"Rp{sisa_val:,.2f}"
            formatted.append({
                "ID": str(row.get('rental_id', '-')),
                "Pelanggan": str(row.get('customer', '-')),
                "Kendaraan": vehicle or "-",
                "Sewa": rent_date,
                "Kembali": return_date,
                "Status": str(row.get('status', '-')),
                "Total": total_disp,
                "DP": dp_disp,
                "Sisa": sisa_disp,
                "Lunas": "Ya" if paid else "Belum"
            })

        headers = ["ID", "Pelanggan", "Kendaraan", "Sewa", "Kembali", "Status", "Total", "DP", "Sisa", "Lunas"]
        max_width = 30
        col_widths = {}
        for h in headers:
            max_len = len(h)
            for r in formatted:
                max_len = max(max_len, len(r[h]))
            col_widths[h] = min(max_len, max_width)

        # Cetak header
        header_line = " | ".join(h.ljust(col_widths[h]) for h in headers)
        sep_line = "-+-".join("-" * col_widths[h] for h in headers)
        print(header_line)
        print(sep_line)

        # Cetak baris
        for r in formatted:
            parts = []
            for h in headers:
                val = r[h]
                if len(val) > col_widths[h]:
                    val = val[:col_widths[h]-3] + "..."
                parts.append(val.ljust(col_widths[h]))
            print(" | ".join(parts))

        print(f"\nTotal transaksi: {len(formatted)}")

    def pay_remaining(self, rental_id):
        """
        Bayar sisa untuk pembayaran yang belum lunas.
        - Cari entri payments terakhir untuk rental_id
        - Jika tidak ada, minta gunakan 'Bayar' untuk membuat pembayaran awal
        - Minta jumlah yang dibayar sekarang, update dp_amount dan status paid
        """
        # ambil pembayaran terakhir untuk rental
        p = self.db.fetchone("SELECT * FROM payments WHERE rental_id=%s ORDER BY id DESC LIMIT 1", (rental_id,))
        if not p:
            print("❌ Belum ada catatan pembayaran untuk rental ini. Gunakan 'Bayar' untuk membuat pembayaran awal.")
            return

        # dapatkan total (dari payments jika ada, fallback dari join rentals+vehicles)
        total = p.get("total_cost")
        if total is None:
            r = self.db.fetchone("""
                SELECT v.price_per_day, r.rent_date, r.return_date
                FROM rentals r JOIN vehicles v ON r.vehicle_id=v.id
                WHERE r.id=%s
            """, (rental_id,))
            if not r or not r.get("return_date"):
                print("❌ Tidak dapat menentukan total. Pastikan rental sudah dikembalikan.")
                return
            rent_date = r["rent_date"]
            return_date = r["return_date"]
            if isinstance(rent_date, str):
                rent_date = datetime.fromisoformat(rent_date)
            if isinstance(return_date, str):
                return_date = datetime.fromisoformat(return_date)
            days = (return_date - rent_date).days
            if days <= 0:
                days = 1
            total = days * float(r["price_per_day"])

        # ambil dp saat ini (jika kolom ada)
        dp = 0.0
        if "dp_amount" in p and p.get("dp_amount") is not None:
            try:
                dp = float(p["dp_amount"])
            except Exception:
                dp = 0.0

        remaining = float(total) - dp
        if remaining <= 0 or p.get("paid"):
            print("✅ Pembayaran sudah lunas.")
            return

        print(f"Total: Rp{float(total):,.2f} | Sudah bayar DP: Rp{dp:,.2f} | Sisa: Rp{remaining:,.2f}")
        pay_in = input("Masukkan jumlah yang dibayar sekarang (enter = lunasi penuh): ").strip().replace(",", "")
        if pay_in == "":
            pay_amount = remaining
        else:
            try:
                pay_amount = float(pay_in)
            except ValueError:
                print("❌ Nilai tidak valid.")
                return
            if pay_amount <= 0:
                print("❌ Jumlah harus lebih dari 0.")
                return
            # tidak boleh lebih dari sisa (opsional: izinkan tapi akan dikap)
            if pay_amount > remaining:
                print(f"⚠️ Jumlah pembayaran lebih dari sisa. Akan dibulatkan ke sisa Rp{remaining:,.2f}.")
                pay_amount = remaining

        new_dp = dp + pay_amount
        new_paid = new_dp >= float(total)

        # update baris pembayaran terakhir (jika ada kolom dp_amount)
        try:
            if "dp_amount" in p:
                self.db.execute("UPDATE payments SET dp_amount=%s, paid=%s WHERE id=%s",
                                (new_dp, new_paid, p["id"]))
            else:
                # kalau tidak ada kolom dp_amount, update paid saja
                self.db.execute("UPDATE payments SET paid=%s WHERE id=%s", (new_paid, p["id"]))
        except Exception as e:
            print("❌ Gagal menyimpan pembayaran:", e)
            return

        sisa_after = float(total) - new_dp
        if new_paid:
            print(f"✅ Pembayaran lunas. Kembali: Rp{max(0.0, -sisa_after):,.2f}" if sisa_after < 0 else "✅ Pembayaran lunas.")
        else:
            print(f"✅ Pembayaran tercatat. Sisa sekarang: Rp{sisa_after:,.2f}")


# ================== MENU CLI ==================
def menu():
    db = Database()
    user = User(db)
    customer = Customer(db)
    vehicle = Vehicle(db)
    rental = Rental(db)
    payment = Payment(db)

    # --- Autentikasi dengan opsi lupa password ---
    while True:
        print("=== AUTENTIKASI ===")
        print("1. Login")
        print("2. Lupa Password")
        print("0. Keluar")
        auth = input("Pilih: ")

        if auth == "1":
            username = input("Username: ")
            password = input("Password: ")
            if not user.login(username, password):
                continue
            break  # login sukses -> lanjut ke menu utama

        elif auth == "2":
            username = input("Masukkan username untuk reset password: ")
            user.reset_password(username)
            # setelah reset kembali ke menu autentikasi
            continue

        elif auth == "0":
            return

        else:
            print("❌ Pilihan tidak valid")

    while True:
        print("\n=== MENU UTAMA RENTAL KENDARAAN ===")
        print("1. Pelanggan")
        print("2. Kendaraan")
        print("3. Rental")
        print("4. Pembayaran")
        print("0. Keluar")

        choice = input("Pilih menu: ")

        # ---------------- SUB MENU PELANGGAN ----------------
        if choice == "1":
            while True:
                print("\n=== MENU PELANGGAN ===")
                print("1. Tambah Pelanggan")
                print("2. Lihat Pelanggan")
                print("3. Edit Pelanggan")
                print("4. Hapus Pelanggan")
                print("0. Kembali ke Menu Utama")
                sub = input("Pilih: ")

                if sub == "1":
                    name = input("Nama: ")
                    phone = input("No HP: ")
                    email = input("Email: ")
                    customer.create(name, phone, email)
                elif sub == "2":
                    customer.read()
                elif sub == "3":
                    try:
                        cid = int(input("ID Pelanggan: "))
                    except ValueError:
                        print("❌ ID tidak valid")
                        continue
                    name = input("Nama baru (enter untuk tetap): ")
                    phone = input("No HP baru (enter untuk tetap): ")
                    email = input("Email baru (enter untuk tetap): ")
                    customer.update(cid, name or None, phone or None, email or None)
                elif sub == "4":
                    try:
                        cid = int(input("ID Pelanggan: "))
                    except ValueError:
                        print("❌ ID tidak valid")
                        continue
                    customer.delete(cid)
                elif sub == "0":
                    break
                else:
                    print("❌ Pilihan tidak valid")

        # ---------------- SUB MENU KENDARAAN ----------------
        elif choice == "2":
            while True:
                print("\n=== MENU KENDARAAN ===")
                print("1. Tambah Kendaraan")
                print("2. Lihat Kendaraan Tersedia")
                print("3. Edit Kendaraan")
                print("4. Hapus Kendaraan")
                print("0. Kembali ke Menu Utama")
                sub = input("Pilih: ")

                if sub == "1":
                    brand = input("Merek: ")
                    model = input("Model: ")
                    year_input = input("Tahun: ")
                    price_input = input("Harga per hari: ")

                    try:
                        year = int(year_input)
                    except ValueError:
                        print("❌ Tahun tidak valid")
                        continue

                    try:
                        price = float(price_input)
                    except ValueError:
                        print("❌ Harga per hari tidak valid")
                        continue

                    vehicle.create(brand, model, year, price)

                elif sub == "2":
                    vehicle.read_available()

                elif sub == "3":
                    try:
                        vid = int(input("ID Kendaraan: "))
                    except ValueError:
                        print("❌ ID tidak valid")
                        continue

                    brand = input("Merek baru (enter untuk tetap): ")
                    model = input("Model baru (enter untuk tetap): ")
                    year_raw = input("Tahun baru (enter untuk tetap): ")
                    price_raw = input("Harga per hari baru (enter untuk tetap): ")

                    if year_raw:
                        try:
                            year = int(year_raw)
                        except ValueError:
                            print("❌ Tahun tidak valid")
                            continue
                    else:
                        year = None

                    if price_raw:
                        try:
                            price = float(price_raw)
                        except ValueError:
                            print("❌ Harga tidak valid")
                            continue
                    else:
                        price = None

                    vehicle.update(vid, brand or None, model or None, year, price)

                elif sub == "4":
                    try:
                        vid = int(input("ID Kendaraan: "))
                    except ValueError:
                        print("❌ ID tidak valid")
                        continue
                    vehicle.delete(vid)

                elif sub == "0":
                    break

                else:
                    print("❌ Pilihan tidak valid")

        # ---------------- SUB MENU RENTAL ----------------
        elif choice == "3":
            while True:
                print("\n=== MENU RENTAL ===")
                print("1. Sewa Kendaraan")
                print("2. Kembalikan Kendaraan")
                print("0. Kembali ke Menu Utama")
                sub = input("Pilih: ")

                if sub == "1":
                    try:
                        vid = int(input("ID Kendaraan: "))
                        cid = int(input("ID Pelanggan: "))
                    except ValueError:
                        print("❌ ID tidak valid")
                        continue

                    rent_date = input("Tanggal sewa (YYYY-MM-DD): ")
                    try:
                        rent_dt = datetime.strptime(rent_date, "%Y-%m-%d")
                    except ValueError:
                        print("❌ Format tanggal tidak valid")
                        continue

                    # validasi keberadaan kendaraan & ketersediaan serta pelanggan
                    v = db.fetchone("SELECT * FROM vehicles WHERE id=%s", (vid,))
                    if not v:
                        print("❌ Kendaraan tidak ditemukan.")
                        continue
                    if not v.get("available"):
                        print("❌ Kendaraan tidak tersedia.")
                        continue

                    c = db.fetchone("SELECT * FROM customers WHERE id=%s", (cid,))
                    if not c:
                        print("❌ Pelanggan tidak ditemukan.")
                        continue

                    rental.create(vid, cid, rent_dt)

                elif sub == "2":
                    try:
                        rid = int(input("ID Rental: "))
                    except ValueError:
                        print("❌ ID tidak valid")
                        continue

                    return_date = input("Tanggal kembali (YYYY-MM-DD): ")
                    try:
                        return_dt = datetime.strptime(return_date, "%Y-%m-%d")
                    except ValueError:
                        print("❌ Format tanggal tidak valid")
                        continue

                    r = db.fetchone("SELECT * FROM rentals WHERE id=%s", (rid,))
                    if not r:
                        print("❌ Rental tidak ditemukan.")
                        continue
                    if r.get("status") == "returned":
                        print("❌ Rental sudah dikembalikan.")
                        continue

                    rental.return_vehicle(rid, return_dt)

                elif sub == "0":
                    break

                else:
                    print("❌ Pilihan tidak valid")

        # ---------------- SUB MENU PEMBAYARAN ----------------
        elif choice == "4":
            while True:
                print("\n=== MENU PEMBAYARAN ===")
                print("1. Bayar (Catat Pembayaran)")
                print("2. Lihat Transaksi")
                print("3. Bayar Sisa (lunasi DP yang belum lunas)")
                print("0. Kembali ke Menu Utama")
                subp = input("Pilih: ")
                if subp == "1":
                    try:
                        rid = int(input("ID Rental: "))
                    except ValueError:
                        print("❌ ID tidak valid")
                        continue
                    payment.create(rid)
                elif subp == "2":
                    payment.list_transactions()
                elif subp == "3":
                    try:
                        rid = int(input("ID Rental (untuk dilunasi): "))
                    except ValueError:
                        print("❌ ID tidak valid")
                        continue
                    payment.pay_remaining(rid)
                elif subp == "0":
                    break
                else:
                    print("❌ Pilihan tidak valid")

        elif choice == "0":
            print("Kerja Baguss!!!👍")
            break
        else:
            print("❌ Pilihan tidak valid")

# ================== MAIN ==================
if __name__ == "__main__":
    menu()