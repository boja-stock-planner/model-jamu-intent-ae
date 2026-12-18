"""Preprocessing chat. Isinya diambil dari notebook klasifikasi intent.
Jangan diubah tanpa melatih ulang model, karena model dilatih dari teks hasil kode ini."""
import csv
import re
import warnings
from pathlib import Path
from dataclasses import dataclass
from itertools import product

from rapidfuzz import process
from rapidfuzz.distance import OSA

FOLDER_DATA = Path(__file__).parent / "data"


# Config menyimpan lokasi file dan aturan koreksi typo yang dipakai saat menyiapkan
# preprocessor.
@dataclass(frozen=True)
class Config:
    path_kamus: Path = FOLDER_DATA / "kamus_alay.csv"       # tanpa header: slang,baku
    path_kata_valid: Path = FOLDER_DATA / "kata_valid.txt"  # satu kata per baris
    path_stopwords: Path = FOLDER_DATA / "stopwords.txt"    # satu kata per baris
    encoding: str = "utf-8"

    # Koreksi typo berdasarkan kemiripan ejaan sengaja dimatikan untuk pemrosesan dataset.
    # Sel tes mengaktifkannya sendiri untuk menguji aturan itu.
    pakai_fuzzy: bool = False    # nyalain kalau KBBI udah masuk kata_valid.txt
    min_panjang_typo: int = 4    # kata lebih pendek dari ini gak dikoreksi
    min_kemiripan: float = 0.80  # 0 sampai 1, makin tinggi makin hati-hati


# Baca file satu kata per baris. Hasilnya berupa set agar keanggotaan sebuah kata mudah
# diperiksa.
def load_daftar_kata(path, encoding):
    daftar_kata = set()
    with open(path, encoding=encoding) as file:
        for baris in file:
            kata = baris.strip()

            if kata:
                # Huruf kecil menyamakan format file sumber dengan teks yang sudah dibersihkan.
                daftar_kata.add(kata.lower())

    return daftar_kata


# Ubah isi CSV menjadi kamus dengan tulisan informal sebagai kunci dan bentuk baku sebagai
# nilainya.
def load_kamus(path, encoding):
    kamus = {}
    with open(path, encoding=encoding, newline="") as file:
        # Kalau bentuk informal yang sama muncul beberapa kali, pasangan terakhir dipakai.
        for baris in csv.reader(file):
            # Baris tanpa pasangan lengkap dilewati sebelum kedua kolom dibaca.
            if len(baris) < 2:
                continue
            slang = baris[0].strip().lower()
            baku = baris[1].strip().lower()
            kamus[slang] = baku
    return kamus


# Link.              "cek www.toko.com ya" -> "cek   ya"
LINK = re.compile(r"https?://\S+|www\.\S+")

# Tanda baca, kecuali titik/koma di dalam angka.
#                    "ada?!" -> "ada"      "1,5" -> tetap "1,5"
TANDA_BACA = re.compile(r"(?!(?<=\d)[.,]\d)[^\w\s]|_")

# Kata ulang.        "kira2" -> "kira kira"
KATA_ULANG = re.compile(r"\b([a-z]+)2\b")

# Rp nempel.         "rp2m" -> "rp 2m"
RP_NEMPEL = re.compile(r"\brp(?=\d)")

# Satuan nempel.     "500gr" -> "500 gr"    "1,5jt" -> "1,5 jt"
SATUAN_NEMPEL = re.compile(r"\b(\d+(?:[.,]\d+)?)([a-z]+)\b")


SATUAN = set(
    "g gr gram kg ons mg ml l lt liter cc mm cm m km k rb ribu jt juta "
    "pcs bks btl sachet saset dus box biji butir lusin kodi x "
    "hr hari mgg minggu bln bulan thn tahun jam mnt menit dtk detik an".split()
)

# "analisis 4M" itu nama metode, bukan 4 meter
SEBELUM_NAMA_METODE = {"analisis", "metode", "prinsip", "konsep", "audit", "faktor"}


# Fungsi ini dipanggil untuk setiap angka yang menempel pada huruf. Hasilnya bisa berupa
# tulisan asli atau angka dan satuan yang dipisah.
def pecah_satuan(cocok):
    """ "500gr" -> "500 gr"    "3pl" -> tetap    "analisis 4m" -> tetap """
    angka, huruf = cocok.groups()
    # Pertahankan bentuk seperti 3PL jika hurufnya tidak dikenal sebagai satuan.
    if huruf not in SATUAN:
        return cocok.group()

    # Lihat kata sebelum satuan untuk mengenali nama metode, seperti analisis 4M.
    teks_sebelum_satuan = cocok.string[:cocok.start()]
    kata_sebelum_satuan = teks_sebelum_satuan.split()
    sebelumnya = kata_sebelum_satuan[-1:]
    if huruf == "m" and sebelumnya and sebelumnya[0] in SEBELUM_NAMA_METODE:
        return cocok.group()

    return f"{angka} {huruf}"


# Seragamkan huruf dan bersihkan gangguan pada teks. Hasilnya masih satu kalimat, siap untuk
# perapian format.
def bersihin_noise(kalimat):
    kalimat = kalimat.lower()
    kalimat = LINK.sub(" ", kalimat)
    kalimat = kalimat.replace("%", " persen ")
    kalimat = TANDA_BACA.sub(" ", kalimat)
    # Penggantian tautan dan tanda baca bisa meninggalkan beberapa spasi berurutan.
    daftar_kata = kalimat.split()
    return " ".join(daftar_kata)


# Ubah format seperti kira2, rp5000, dan 500gr agar unsur yang menempel bisa dibaca pada tahap
# berikutnya.
def pecah_format(kalimat):
    kalimat = KATA_ULANG.sub(r"\1 \1", kalimat)
    kalimat = RP_NEMPEL.sub("rp ", kalimat)
    kalimat = SATUAN_NEMPEL.sub(pecah_satuan, kalimat)
    return kalimat


class PengunciFrasa:
    """Mengganti frasa dari kamus dan menyambung kata di dalamnya dengan garis bawah."""

    # Siapkan daftar pengganti dan pola pencarian sekali saat objek dibuat. Keduanya dipakai
    # lagi untuk setiap kalimat.
    def __init__(self, kamus):
        self.frasa = {}

        # Ambil entri yang terdiri dari beberapa kata. Contoh pasangan yang disimpan: "leh
        # uga" → "boleh_juga".
        for slang, baku in kamus.items():
            if " " in slang:
                frasa_terkunci = baku.replace(" ", "_")
                self.frasa[slang] = frasa_terkunci

        # Cari frasa yang lebih panjang lebih dahulu jika beberapa pola bertumpang tindih.
        terpanjang_dulu = sorted(self.frasa, key=len, reverse=True)
        daftar_pola = []
        # Siapkan setiap frasa untuk pencarian. re.escape membuat tanda khusus di kamus
        # diperlakukan sebagai tulisan biasa.
        for frasa in terpanjang_dulu:
            daftar_pola.append(re.escape(frasa))

        # Gabungkan frasa menjadi satu pola pencarian. Tanda | berarti "atau".
        pilihan = "|".join(daftar_pola)
        if pilihan:
            # Tanda batas kata mencegah potongan frasa cocok di tengah kata lain.
            self.pola = re.compile(rf"\b(?:{pilihan})\b")
        else:
            self.pola = None

    # Terima satu kalimat dan ganti frasa yang cocok. Garis bawah menjaga hasilnya tetap
    # utuh saat kalimat dipecah menurut spasi.
    def kunci(self, kalimat):
        # Kamus tanpa frasa tidak memerlukan penggantian apa pun.
        if self.pola is None:
            return kalimat

        # Saat pola menemukan frasa, cocok.group() memberi teks persis yang dipakai sebagai
        # kunci di self.frasa.
        def ambil_frasa_pengganti(cocok):
            frasa_asli = cocok.group()
            return self.frasa[frasa_asli]

        return self.pola.sub(ambil_frasa_pengganti, kalimat)


TIGA_HURUF_SAMA = re.compile(r"([a-z])\1{2,}")  # "ooo" di "tolooong"


# Buat calon kata dari huruf yang diketik berulang. Contohnya, maaaaf menghasilkan maaf dan
# maf.
def variasi_huruf_berulang(kata):
    """ "maaaaf" -> ["maaf", "maf"] """
    pilihan = []
    posisi = 0
    # Untuk tiap rangkaian huruf berulang, pertahankan potongan di sekitarnya dan coba dua
    # versi rangkaian: dua huruf atau satu huruf.
    for cocok in TIGA_HURUF_SAMA.finditer(kata):
        huruf = cocok.group(1)
        pilihan.append([kata[posisi:cocok.start()]])
        pilihan.append([huruf * 2, huruf])
        posisi = cocok.end()

    if not pilihan:
        return []

    pilihan.append([kata[posisi:]])
    daftar_variasi = []
    # Susun satu calon kata utuh dari setiap kombinasi potongan yang sudah disiapkan.
    for bagian in product(*pilihan):
        kata_variasi = "".join(bagian)
        daftar_variasi.append(kata_variasi)

    return daftar_variasi


# Normalizer memilih bentuk penulisan untuk satu kata berdasarkan kamus, daftar kata valid,
# dan aturan typo.
class Normalizer:
    # Siapkan sumber kata dan tempat menyimpan hasil yang sudah dihitung untuk pemakaian
    # berikutnya.
    def __init__(self, kamus, kata_valid, config):
        self.kamus = kamus
        # Bentuk baku dari kamus juga dianggap sebagai kata valid.
        kata_baku = set(kamus.values())
        self.valid = kata_valid.union(kata_baku)
        self.pilihan_typo = sorted(self.valid)
        self.config = config
        self.ingatan = {}

    # Simpan hasil per kata agar kata yang sering muncul tidak dihitung ulang.
    def normalisasi_kata(self, kata):
        if kata not in self.ingatan:
            self.ingatan[kata] = self._hitung(kata)
        return self.ingatan[kata]

    # Tentukan hasil dari awal untuk kata yang belum tersimpan, mulai dari bentuk asli hingga
    # kemungkinan koreksi typo.
    def _hitung(self, kata):
        if "_" in kata:
            return kata  # PengunciFrasa sudah menentukan bentuk frasa ini.

        daftar_variasi = variasi_huruf_berulang(kata)
        daftar_calon = [kata] + daftar_variasi
        # Utamakan kata asli, lalu coba bentuk dengan huruf berulang yang dipendekkan.
        # Berhenti saat satu calon dikenali.
        for calon in daftar_calon:
            # Periksa kamus lebih dulu pada setiap calon agar bentuk pengganti eksplisit didahulukan.
            if calon in self.kamus:
                return self.kamus[calon]
            if calon in self.valid:
                return calon

        kata = TIGA_HURUF_SAMA.sub(r"\1\1", kata)
        return self._koreksi_typo(kata)

    # Cari bentuk terdekat dalam daftar kata valid jika koreksi typo diaktifkan. Di
    # pengaturan bawaan, kata langsung dikembalikan.
    def _koreksi_typo(self, kata):
        if not self.config.pakai_fuzzy:
            return kata

        # Koreksi typo hanya berlaku untuk kata yang cukup panjang dan berisi huruf.
        if len(kata) < self.config.min_panjang_typo:
            return kata

        if not kata.isalpha():
            return kata

        # Ambil satu calon terbaik hanya jika melewati batas kemiripan dari konfigurasi.
        cocok = process.extractOne(
            kata,
            self.pilihan_typo,
            scorer=OSA.normalized_similarity,
            score_cutoff=self.config.min_kemiripan,
        )
        if cocok:
            return cocok[0]

        return kata


# Buang stopword sambil mempertahankan urutan kata yang tersisa.
def hapus_stopword(daftar_kata, stopwords):
    hasil = []
    for kata in daftar_kata:
        if kata not in stopwords:
            hasil.append(kata)

    return hasil


class Preprocessor:
    """Menjalankan aturan pembersihan teks yang dipakai notebook dan web."""

    # Buat preprocessor dari file proyek. Fungsi ini membaca kamus, kata valid, dan stopword
    # sebelum menyiapkan objek.
    @classmethod
    def dari_file(cls, config=Config()):
        """Satu pintu buat notebook dan web, biar preprocessing-nya sama persis."""
        # File stopword opsional. Jika absen, lanjutkan dengan daftar kosong.
        if config.path_stopwords.exists():
            stopwords = load_daftar_kata(config.path_stopwords, config.encoding)
        else:
            warnings.warn(f"{config.path_stopwords} gak ada, stopword gak dihapus")
            stopwords = set()

        kamus = load_kamus(config.path_kamus, config.encoding)
        kata_valid = load_daftar_kata(config.path_kata_valid, config.encoding)
        return cls(kamus=kamus, kata_valid=kata_valid, stopwords=stopwords, config=config)

    def __init__(self, kamus, kata_valid, stopwords, config):
        self.kamus = kamus
        self.stopwords = stopwords
        # Siapkan kedua alat dari kamus yang sama. Yang pertama menangani frasa, yang kedua menangani kata.
        self.pengunci_frasa = PengunciFrasa(kamus)
        self.normalizer = Normalizer(kamus, kata_valid, config)

    # Terima satu kalimat mentah dan kembalikan satu teks bersih yang siap dibaca model.
    def preprocess(self, kalimat):
        kalimat = bersihin_noise(kalimat)
        kalimat = pecah_format(kalimat)

        # Kunci frasa sebelum split() agar "boleh_juga" masuk sebagai satu item ke
        # perulangan normalisasi.
        kalimat = self.pengunci_frasa.kunci(kalimat)
        daftar_kata = kalimat.split()

        daftar_kata_normal = []
        # Normalisasi satu per satu. Kata dengan garis bawah sudah ditangani sebagai frasa
        # dan dilewati oleh Normalizer.
        for kata in daftar_kata:
            kata_normal = self.normalizer.normalisasi_kata(kata)
            daftar_kata_normal.append(kata_normal)

        # Gabung lalu pisah lagi karena satu singkatan bisa menghasilkan beberapa kata.
        # Hasil "dmn" menjadi "di" dan "mana" sebelum stopword diperiksa.
        kalimat_normal = " ".join(daftar_kata_normal)
        daftar_kata = kalimat_normal.split()

        # Hapus stopword setelah normalisasi agar bentuk singkatan ikut diperiksa.
        kata_yang_dipakai = hapus_stopword(daftar_kata, self.stopwords)
        kalimat_bersih = " ".join(kata_yang_dipakai)
        return kalimat_bersih
