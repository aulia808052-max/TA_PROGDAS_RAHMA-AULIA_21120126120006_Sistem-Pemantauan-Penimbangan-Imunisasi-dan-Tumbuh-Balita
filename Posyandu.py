import json
import os
import tkinter as tk
from tkinter import ttk
from datetime import date, datetime

FILE_DATA = "data_posyandu.json"

BG = "#FFF7F2"          
AKSEN = "#BFDDF0"       
TEKS = "#3D4A5C"        
HIJAU_BTN = "#BDE5C8"   
MERAH_BTN = "#F7C8CE"   
HIJAU = "#4E9A6B"       
MERAH = "#D1626F"       
ORANYE = "#C98A3B"      
LATAR_HIJAU = "#E3F4E8"     
LATAR_KUNING = "#FFF1D1"    
LATAR_MERAH = "#FBE1E4"     
LATAR_ABU = "#F0F2F5"       

TOLERANSI_BULAN = 1        
JENIS_KELAMIN = ["Laki-laki", "Perempuan"]


JADWAL_IMUNISASI = [
    ("HB-0", 0), ("BCG", 1), ("Polio 1", 1),
    ("DPT-HB-Hib 1", 2), ("Polio 2", 2),
    ("DPT-HB-Hib 2", 3), ("Polio 3", 3),
    ("DPT-HB-Hib 3", 4), ("Polio 4", 4), ("IPV", 4),
    ("Campak-Rubella", 9),
    ("DPT-HB-Hib Lanjutan", 18), ("Campak-Rubella Lanjutan", 18),
]
NAMA_VAKSIN = [v for v, _ in JADWAL_IMUNISASI]



def parse_tanggal(teks):
    return datetime.strptime(teks.strip(), "%Y-%m-%d").date()


def hitung_umur_bulan(lahir, acuan):
    bulan = (acuan.year - lahir.year) * 12 + (acuan.month - lahir.month)
    if acuan.day < lahir.day:          # PERCABANGAN: belum genap bulan
        bulan -= 1
    return max(bulan, 0)


def format_umur(bulan):
    if bulan >= 12:
        return f"{bulan // 12} thn {bulan % 12} bln"
    return f"{bulan} bln"



class Catatan:
    def __init__(self, tanggal):                       
        self.tanggal = tanggal

    def ke_dict(self):
        return {"tanggal": self.tanggal.isoformat()}


class Penimbangan(Catatan):
    def __init__(self, tanggal, berat, tinggi):
        super().__init__(tanggal)
        self.berat = berat       # kg
        self.tinggi = tinggi     # cm

    def ke_dict(self):           
        data = super().ke_dict()
        data.update({"berat": self.berat, "tinggi": self.tinggi})
        return data


class PemberianImunisasi(Catatan):
    def __init__(self, tanggal, vaksin):
        super().__init__(tanggal)
        self.vaksin = vaksin

    def ke_dict(self):           
        data = super().ke_dict()
        data["vaksin"] = self.vaksin
        return data



class Balita:
    def __init__(self, nama, jenis_kelamin, lahir, orang_tua):
        self.nama = nama
        self.jenis_kelamin = jenis_kelamin
        self.lahir = lahir                  
        self.orang_tua = orang_tua
        self._penimbangan = []              
        self._imunisasi = []

    @property
    def penimbangan(self):                  
        return list(self._penimbangan)

    @property
    def imunisasi(self):
        return list(self._imunisasi)

    def umur_bulan(self, acuan=None):
        return hitung_umur_bulan(self.lahir, acuan or date.today())

    
    def tambah_penimbangan(self, tanggal, berat, tinggi):
        if tanggal < self.lahir:
            return False, "Tanggal penimbangan tidak boleh sebelum tanggal lahir."
        if tanggal > date.today():
            return False, "Tanggal penimbangan tidak boleh di masa depan."
        if not 0 < berat <= 40:
            return False, "Berat badan tidak wajar (harus lebih dari 0 dan maksimal 40 kg)."
        if not 20 <= tinggi <= 130:
            return False, "Tinggi badan tidak wajar (harus 20 sampai 130 cm)."
        for p in self._penimbangan:         
            if p.tanggal == tanggal:
                return False, f"Sudah ada data penimbangan {self.nama} di tanggal itu."
        self._penimbangan.append(Penimbangan(tanggal, berat, tinggi))
        self._penimbangan.sort(key=lambda p: p.tanggal)
        tren = [r["tren"] for r in self.riwayat_penimbangan() if r["tanggal"] == tanggal][0]
        return True, f"Penimbangan {self.nama} tercatat. Tren berat badan: {tren}."

    def riwayat_penimbangan(self):
        hasil, sebelumnya = [], None
        for p in self._penimbangan:         
            if sebelumnya is None:
                d_berat = d_tinggi = None
                tren = "Pengukuran pertama"
            else:
                d_berat = round(p.berat - sebelumnya.berat, 2)
                d_tinggi = round(p.tinggi - sebelumnya.tinggi, 1)
                if d_berat > 0:             
                    tren = "Naik"
                elif d_berat == 0:
                    tren = "Tidak naik"
                else:
                    tren = "Turun"
            hasil.append({"tanggal": p.tanggal,
                          "umur": hitung_umur_bulan(self.lahir, p.tanggal),
                          "berat": p.berat, "tinggi": p.tinggi,
                          "d_berat": d_berat, "d_tinggi": d_tinggi, "tren": tren})
            sebelumnya = p
        return hasil

    
    def cari_imunisasi(self, vaksin):
        for i in self._imunisasi:
            if i.vaksin == vaksin:
                return i
        return None

    def tambah_imunisasi(self, tanggal, vaksin):
        if vaksin not in NAMA_VAKSIN:
            return False, "Pilih jenis imunisasi dulu."
        if tanggal < self.lahir:
            return False, "Tanggal imunisasi tidak boleh sebelum tanggal lahir."
        if tanggal > date.today():
            return False, "Tanggal imunisasi tidak boleh di masa depan."
        if self.cari_imunisasi(vaksin) is not None:
            return False, f"Imunisasi {vaksin} untuk {self.nama} sudah tercatat."
        self._imunisasi.append(PemberianImunisasi(tanggal, vaksin))
        self._imunisasi.sort(key=lambda i: i.tanggal)
        return True, f"Imunisasi {vaksin} untuk {self.nama} tercatat."

    def status_imunisasi(self, acuan=None):
        umur = self.umur_bulan(acuan)
        hasil = []
        for vaksin, ideal in JADWAL_IMUNISASI:          # PERULANGAN
            catatan = self.cari_imunisasi(vaksin)
            if catatan is not None:                      # PERCABANGAN status
                status, tanggal = "Sudah", catatan.tanggal.isoformat()
            elif umur < ideal:
                status, tanggal = "Belum waktunya", "-"
            elif umur <= ideal + TOLERANSI_BULAN:
                status, tanggal = "Jatuh tempo", "-"
            else:
                status, tanggal = "Terlambat", "-"
            hasil.append({"vaksin": vaksin, "ideal": ideal, "status": status, "tanggal": tanggal})
        return hasil

    def pengingat(self, acuan=None):
        return [s["vaksin"] for s in self.status_imunisasi(acuan)
                if s["status"] in ("Jatuh tempo", "Terlambat")]

    # --- penyimpanan ---
    def ke_dict(self):
        return {"nama": self.nama, "jenis_kelamin": self.jenis_kelamin,
                "lahir": self.lahir.isoformat(), "orang_tua": self.orang_tua,
                "penimbangan": [p.ke_dict() for p in self._penimbangan],
                "imunisasi": [i.ke_dict() for i in self._imunisasi]}

    @classmethod
    def dari_dict(cls, d):
        b = cls(d["nama"], d["jenis_kelamin"], parse_tanggal(d["lahir"]), d["orang_tua"])
        for p in d.get("penimbangan", []):
            b._penimbangan.append(Penimbangan(parse_tanggal(p["tanggal"]), p["berat"], p["tinggi"]))
        for i in d.get("imunisasi", []):
            b._imunisasi.append(PemberianImunisasi(parse_tanggal(i["tanggal"]), i["vaksin"]))
        return b



class Posyandu:
    def __init__(self):
        self.balita = []                    

    def cari(self, nama):
        for b in self.balita:
            if b.nama == nama:
                return b
        return None

    def tambah_balita(self, nama, jenis_kelamin, lahir, orang_tua):
        nama, orang_tua = nama.strip(), orang_tua.strip()
        if not nama or not orang_tua:
            return False, "Nama balita dan nama orang tua wajib diisi."
        if jenis_kelamin not in JENIS_KELAMIN:
            return False, "Pilih jenis kelamin dulu."
        if lahir > date.today():
            return False, "Tanggal lahir tidak boleh di masa depan."
        if hitung_umur_bulan(lahir, date.today()) > 60:
            return False, "Balita maksimal berusia 5 tahun (60 bulan)."
        if nama.lower() in [b.nama.lower() for b in self.balita]:
            return False, f"Balita bernama '{nama}' sudah terdaftar."
        self.balita.append(Balita(nama, jenis_kelamin, lahir, orang_tua))
        self.simpan()
        return True, f"Balita '{nama}' berhasil didaftarkan."

    def hapus_balita(self, nama):
        b = self.cari(nama)
        if b is None:
            return False, "Pilih balita di tabel dulu."
        self.balita.remove(b)
        self.simpan()
        return True, f"Data balita '{nama}' dihapus."

    def simpan(self):
        with open(FILE_DATA, "w", encoding="utf-8") as f:
            json.dump([b.ke_dict() for b in self.balita], f, indent=2)

    def muat(self):
        if not os.path.exists(FILE_DATA):
            return
        try:
            with open(FILE_DATA, "r", encoding="utf-8") as f:
                self.balita = [Balita.dari_dict(d) for d in json.load(f)]
        except (json.JSONDecodeError, KeyError, ValueError):   # file kosong/rusak
            self.balita = []


posyandu = Posyandu()



class PosyanduApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Pemantauan Penimbangan, Imunisasi, dan Tumbuh Balita")
        self.geometry("1000x680")
        self.minsize(900, 600)
        self.configure(bg=BG)

        gaya = ttk.Style(self)
        gaya.theme_use("clam")
        gaya.configure("Treeview", background="#FFFFFF", fieldbackground="#FFFFFF",
                       foreground=TEKS, rowheight=26)
        gaya.configure("Treeview.Heading", background=AKSEN, foreground=TEKS,
                       font=("Segoe UI", 9, "bold"))
        gaya.map("Treeview", background=[("selected", "#E6D9F2")],
                 foreground=[("selected", TEKS)])
        gaya.configure("TNotebook", background=BG)
        gaya.configure("TNotebook.Tab", background="#F3E8F7", foreground=TEKS, padding=(12, 6))
        gaya.map("TNotebook.Tab", background=[("selected", AKSEN)])

        tk.Label(self, text="Sistem Pemantauan Penimbangan Imunisasi dan Tumbuh Balita",
                 bg=AKSEN, fg=TEKS, font=("Segoe UI", 13, "bold"), pady=10).pack(fill="x")

        tab = ttk.Notebook(self)
        tab.pack(fill="both", expand=True, padx=10, pady=8)
        self.tab_balita = tk.Frame(tab, bg=BG)
        self.tab_timbang = tk.Frame(tab, bg=BG)
        self.tab_imunisasi = tk.Frame(tab, bg=BG)
        tab.add(self.tab_balita, text="Data Balita")
        tab.add(self.tab_timbang, text="Penimbangan Bulanan")
        tab.add(self.tab_imunisasi, text="Riwayat Imunisasi")
        self.buat_tab_balita()
        self.buat_tab_timbang()
        self.buat_tab_imunisasi()

        self.lbl_pesan = tk.Label(self, text="", bg=BG, anchor="w")
        self.lbl_pesan.pack(fill="x", padx=12, pady=(0, 8))
        self.refresh_semua()

    # ----- util -----
    def pesan(self, teks, sukses):
        """Warna pesan otomatis: hijau berhasil, merah error."""
        self.lbl_pesan.config(text=teks, fg=HIJAU if sukses else MERAH)

    def eksekusi(self, hasil):
        ok, teks = hasil
        self.pesan(teks, ok)
        if ok:
            self.refresh_semua()
        return ok

    def buat_tabel(self, parent, kolom, tinggi=12):
        tabel = ttk.Treeview(parent, columns=[k for k, _, _ in kolom], show="headings", height=tinggi)
        for k, judul, lebar in kolom:
            tabel.heading(k, text=judul)
            tabel.column(k, width=lebar)
        tabel.pack(fill="both", expand=True, padx=8, pady=8)
        return tabel

    def isi_tabel(self, tabel, baris):
        for iid in tabel.get_children():
            tabel.delete(iid)
        for values, tag in baris:             # PERULANGAN isi tabel
            tabel.insert("", "end", values=values, tags=(tag,) if tag else ())

    def label_dan_isian(self, parent, daftar):
        for i, (teks, widget) in enumerate(daftar):
            tk.Label(parent, text=teks, bg=BG).grid(row=0, column=i, sticky="w", padx=4)
            widget.grid(row=1, column=i, padx=4)

    def balita_terpilih(self, cb):
        return posyandu.cari(cb.get())

    # ----- tab data balita -----
    def buat_tab_balita(self):
        form = tk.Frame(self.tab_balita, bg=BG)
        form.pack(fill="x", padx=8, pady=8)
        self.e_nama = tk.Entry(form, width=22)
        self.cb_jk = ttk.Combobox(form, values=JENIS_KELAMIN, state="readonly", width=12)
        self.e_lahir = tk.Entry(form, width=14)
        self.e_ortu = tk.Entry(form, width=22)
        self.label_dan_isian(form, [("Nama Balita", self.e_nama), ("Jenis Kelamin", self.cb_jk),
                                    ("Tanggal Lahir (YYYY-MM-DD)", self.e_lahir),
                                    ("Nama Orang Tua", self.e_ortu)])
        tombol = tk.Frame(self.tab_balita, bg=BG)
        tombol.pack(fill="x", padx=8)
        tk.Button(tombol, text="Tambah Balita", command=self.aksi_tambah_balita, bg=AKSEN,
                  fg=TEKS, relief="flat", padx=10, cursor="hand2").pack(side="left")
        tk.Button(tombol, text="Hapus Balita Terpilih", command=self.aksi_hapus_balita,
                  bg=MERAH_BTN, relief="flat", padx=10, cursor="hand2").pack(side="left", padx=6)
        self.tabel_balita = self.buat_tabel(self.tab_balita, [
            ("nama", "Nama", 150), ("jk", "Jenis Kelamin", 100), ("lahir", "Tanggal Lahir", 100),
            ("umur", "Umur", 90), ("ortu", "Orang Tua", 150), ("bb", "BB Terakhir", 90),
            ("tren", "Tren BB", 140)])
        self.tabel_balita.tag_configure("naik", background=LATAR_HIJAU, foreground=TEKS)
        self.tabel_balita.tag_configure("tidak", background=LATAR_MERAH, foreground=TEKS)

    def aksi_tambah_balita(self):
        try:
            lahir = parse_tanggal(self.e_lahir.get())
        except ValueError:
            self.pesan("Format tanggal lahir harus YYYY-MM-DD, contoh 2025-06-15.", False)
            return
        if self.eksekusi(posyandu.tambah_balita(self.e_nama.get(), self.cb_jk.get(),
                                                 lahir, self.e_ortu.get())):
            for e in (self.e_nama, self.e_lahir, self.e_ortu):
                e.delete(0, "end")
            self.cb_jk.set("")

    def aksi_hapus_balita(self):
        pilihan = self.tabel_balita.selection()
        nama = self.tabel_balita.item(pilihan[0], "values")[0] if pilihan else ""
        self.eksekusi(posyandu.hapus_balita(nama))

    
    def buat_tab_timbang(self):
        form = tk.Frame(self.tab_timbang, bg=BG)
        form.pack(fill="x", padx=8, pady=8)
        self.cb_balita_t = ttk.Combobox(form, state="readonly", width=22)
        self.cb_balita_t.bind("<<ComboboxSelected>>", lambda e: self.refresh_penimbangan())
        self.e_tgl_t = tk.Entry(form, width=14)
        self.e_tgl_t.insert(0, date.today().isoformat())
        self.e_berat = tk.Entry(form, width=10)
        self.e_tinggi = tk.Entry(form, width=10)
        self.label_dan_isian(form, [("Balita", self.cb_balita_t),
                                    ("Tanggal (YYYY-MM-DD)", self.e_tgl_t),
                                    ("Berat (kg)", self.e_berat), ("Tinggi (cm)", self.e_tinggi)])
        tk.Button(form, text="Catat Penimbangan", command=self.aksi_timbang, bg=HIJAU_BTN,
                  fg=TEKS, relief="flat", padx=10, cursor="hand2").grid(row=1, column=4, padx=8)
        self.tabel_timbang = self.buat_tabel(self.tab_timbang, [
            ("tanggal", "Tanggal", 100), ("umur", "Umur", 90), ("berat", "Berat (kg)", 90),
            ("tinggi", "Tinggi (cm)", 90), ("d_berat", "Selisih BB (kg)", 110),
            ("d_tinggi", "Selisih TB (cm)", 110), ("tren", "Tren BB", 150)])
        self.tabel_timbang.tag_configure("naik", background=LATAR_HIJAU, foreground=TEKS)
        self.tabel_timbang.tag_configure("tidak", background=LATAR_MERAH, foreground=TEKS)

    def aksi_timbang(self):
        b = self.balita_terpilih(self.cb_balita_t)
        if b is None:
            self.pesan("Pilih balitanya dulu.", False)
            return
        try:
            tanggal = parse_tanggal(self.e_tgl_t.get())
        except ValueError:
            self.pesan("Format tanggal harus YYYY-MM-DD.", False)
            return
        try:
            berat = float(self.e_berat.get().replace(",", "."))
            tinggi = float(self.e_tinggi.get().replace(",", "."))
        except ValueError:
            self.pesan("Berat dan tinggi harus berupa angka.", False)
            return
        if self.eksekusi(b.tambah_penimbangan(tanggal, berat, tinggi)):
            self.e_berat.delete(0, "end")
            self.e_tinggi.delete(0, "end")

    
    def buat_tab_imunisasi(self):
        form = tk.Frame(self.tab_imunisasi, bg=BG)
        form.pack(fill="x", padx=8, pady=8)
        self.cb_balita_i = ttk.Combobox(form, state="readonly", width=22)
        self.cb_balita_i.bind("<<ComboboxSelected>>", lambda e: self.refresh_imunisasi())
        self.cb_vaksin = ttk.Combobox(form, values=NAMA_VAKSIN, state="readonly", width=24)
        self.e_tgl_i = tk.Entry(form, width=14)
        self.e_tgl_i.insert(0, date.today().isoformat())
        self.label_dan_isian(form, [("Balita", self.cb_balita_i), ("Jenis Imunisasi", self.cb_vaksin),
                                    ("Tanggal (YYYY-MM-DD)", self.e_tgl_i)])
        tk.Button(form, text="Catat Imunisasi", command=self.aksi_imunisasi, bg=HIJAU_BTN,
                  fg=TEKS, relief="flat", padx=10, cursor="hand2").grid(row=1, column=3, padx=8)
        self.lbl_pengingat = tk.Label(self.tab_imunisasi, text="", bg=BG, anchor="w",
                                      justify="left", wraplength=900)
        self.lbl_pengingat.pack(fill="x", padx=12)
        self.tabel_imunisasi = self.buat_tabel(self.tab_imunisasi, [
            ("vaksin", "Imunisasi", 190), ("ideal", "Umur Ideal", 100),
            ("status", "Status", 140), ("tanggal", "Tanggal Diberikan", 140)])
        self.tabel_imunisasi.tag_configure("sudah", background=LATAR_HIJAU, foreground=TEKS)
        self.tabel_imunisasi.tag_configure("jatuh", background=LATAR_KUNING, foreground=TEKS)
        self.tabel_imunisasi.tag_configure("telat", background=LATAR_MERAH, foreground=TEKS)
        self.tabel_imunisasi.tag_configure("belum", background=LATAR_ABU, foreground=TEKS)

    def aksi_imunisasi(self):
        b = self.balita_terpilih(self.cb_balita_i)
        if b is None:
            self.pesan("Pilih balitanya dulu.", False)
            return
        try:
            tanggal = parse_tanggal(self.e_tgl_i.get())
        except ValueError:
            self.pesan("Format tanggal harus YYYY-MM-DD.", False)
            return
        self.eksekusi(b.tambah_imunisasi(tanggal, self.cb_vaksin.get()))

    # ----- refresh -----
    def refresh_semua(self):
        nama = [b.nama for b in posyandu.balita]
        for cb in (self.cb_balita_t, self.cb_balita_i):
            cb.config(values=nama)
            if cb.get() not in nama:
                cb.set("")
        baris = []
        for b in posyandu.balita:
            riwayat = b.riwayat_penimbangan()
            terakhir = riwayat[-1] if riwayat else None
            tren = terakhir["tren"] if terakhir else "Belum ditimbang"
            tag = "naik" if tren == "Naik" else ("tidak" if tren in ("Tidak naik", "Turun") else None)
            baris.append(((b.nama, b.jenis_kelamin, b.lahir.isoformat(), format_umur(b.umur_bulan()),
                           b.orang_tua, f"{terakhir['berat']} kg" if terakhir else "-", tren), tag))
        self.isi_tabel(self.tabel_balita, baris)
        self.refresh_penimbangan()
        self.refresh_imunisasi()

    def refresh_penimbangan(self):
        b = self.balita_terpilih(self.cb_balita_t)
        baris = []
        if b is not None:
            for r in b.riwayat_penimbangan():
                tag = "naik" if r["tren"] == "Naik" else ("tidak" if r["tren"] in ("Tidak naik", "Turun") else None)
                baris.append(((r["tanggal"].isoformat(), format_umur(r["umur"]), r["berat"], r["tinggi"],
                               "-" if r["d_berat"] is None else f"{r['d_berat']:+}",
                               "-" if r["d_tinggi"] is None else f"{r['d_tinggi']:+}", r["tren"]), tag))
        self.isi_tabel(self.tabel_timbang, baris)

    def refresh_imunisasi(self):
        b = self.balita_terpilih(self.cb_balita_i)
        baris = []
        if b is None:
            self.lbl_pengingat.config(text="Pilih balita untuk melihat status imunisasinya.", fg=TEKS)
        else:
            peta_tag = {"Sudah": "sudah", "Jatuh tempo": "jatuh", "Terlambat": "telat", "Belum waktunya": "belum"}
            for s in b.status_imunisasi():
                baris.append(((s["vaksin"], f"{s['ideal']} bln", s["status"], s["tanggal"]), peta_tag[s["status"]]))
            perlu = b.pengingat()
            if perlu:                                    # PERCABANGAN pengingat
                self.lbl_pengingat.config(text="Perlu diperhatikan: " + ", ".join(perlu), fg=MERAH)
            else:
                self.lbl_pengingat.config(text="Semua imunisasi sesuai jadwal.", fg=HIJAU)
        self.isi_tabel(self.tabel_imunisasi, baris)


if __name__ == "__main__":
    posyandu.muat()
    PosyanduApp().mainloop()