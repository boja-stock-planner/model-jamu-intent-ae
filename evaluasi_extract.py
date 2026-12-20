"""Per-column accuracy of /extract on 25 hand-labelled chats (synthetic, all labelled DUMMY).

Run:  python evaluasi_extract.py   (no network, no LLM)

Each case lists what the four columns must be. An ambiguous case must land in `ambigu`
with its candidates and must NOT fill the column: guessing counts as a miss.
"""
from extraction import extract

TODAY = "2026-12-20"  # fixed on purpose, so the numbers in README never drift

MASTER = {
  "produk": [
    {"id": "KA", "nama": "Kunyit Asam", "alias": ["ka"]},
    {"id": "JM", "nama": "Jahe Merah"},
    {"id": "JH", "nama": "Jahe Hangat"},
    {"id": "BK", "nama": "Beras Kencur"},
    {"id": "TL", "nama": "Temulawak"},
    {"id": "SN", "nama": "Sinom"},
  ],
  "pemesan": [
    {"id": "P1", "nama": "Kafe Rimba", "area": "Medan"},
    {"id": "P2", "nama": "Kedai Purnama", "area": "Palembang"},
    {"id": "P3", "nama": "Pak Joko", "area": "Solo"},
    {"id": "P4", "nama": "Kedai Lazuardi", "area": "Jambi"},
  ],
}

# (text, produk ids, pemesan ids, periode mulai or None, jumlah nilai or None, ambigu kinds)
CASES = [
  ("kunyit asam 40 bks pak joko", ["KA"], ["P3"], None, 40, []),
  ("kafe rimba pesan beras kencur 300 sachet", ["BK"], ["P1"], None, 300, []),
  ("pesanan kedai purnama temulawak 150 pcs bulan lalu", ["TL"], ["P2"], "2026-11-01", 150, []),
  ("sinom 200 sachet buat kedai lazuardi", ["SN"], ["P4"], None, 200, []),
  ("stok sinom berapa bulan ini", ["SN"], [], "2026-12-01", None, []),
  ("omzet kafe rimba bulan lalu", [], ["P1"], "2026-11-01", None, []),
  ("kirim kunyit asam 1500 sachet ke pak joko", ["KA"], ["P3"], None, 1500, []),
  ("ka 3rb sachet kedai lazuardi", ["KA"], ["P4"], None, 3000, []),
  ("beras kencur 2 ribu sachet bulan ini", ["BK"], [], "2026-12-01", 2000, []),
  ("kedai purnama minta temulawak 80 bungkus", ["TL"], ["P2"], None, 80, []),
  ("penjualan sinom bulan lalu berapa", ["SN"], [], "2026-11-01", None, []),
  ("pak joko order jahe merah 500 sachet", ["JM"], ["P3"], None, 500, []),
  ("jahe hangat 120 sachet kafe rimba", ["JH"], ["P1"], None, 120, []),
  ("pesanan kedai lazuardi bulan ini", [], ["P4"], "2026-12-01", None, []),
  ("kunyit asam dan sinom 100 sachet", ["KA", "SN"], [], None, 100, []),
  ("tolong catat beras kencur 60 bks pak joko", ["BK"], ["P3"], None, 60, []),
  ("temulawak kafe rimba bulan lalu", ["TL"], ["P1"], "2026-11-01", None, []),
  ("sisa stok jahe merah berapa", ["JM"], [], None, None, []),
  ("kedai purnama beras kencur 250 sachet", ["BK"], ["P2"], None, 250, []),
  ("sinom pak joko 90 pcs", ["SN"], ["P3"], None, 90, []),
  # Ambiguous: must be flagged, never guessed
  ("jahe 300", [], [], None, 300, ["produk"]),
  ("stok jahe berapa", [], [], None, None, ["produk"]),
  ("pesan jahe 50 sachet pak joko", [], ["P3"], None, 50, ["produk"]),
  ("jahe 200 kafe rimba", [], ["P1"], None, 200, ["produk"]),
  ("kedai 100 sachet sinom", ["SN"], [], None, 100, ["pemesan"]),
]


def ids(items):
  return [item["id"] for item in items]


def score(master=MASTER, today=TODAY):
  """-> ({column: (right, total)}, [(text, column, expected, got)] for every miss)"""
  columns = {name: [0, 0] for name in ("produk", "pemesan", "periode", "jumlah", "ambigu")}
  misses = []
  for text, produk, pemesan, mulai, jumlah, ambigu in CASES:
    result = extract(text, today, master)
    got = {
      "produk": ids(result["produk"]),
      "pemesan": ids(result["pemesan"]),
      "periode": result["periode"][0]["mulai"] if result["periode"] else None,
      "jumlah": result["jumlah"][0]["nilai"] if result["jumlah"] else None,
      "ambigu": sorted(item["jenis"] for item in result["ambigu"]),
    }
    want = {"produk": produk, "pemesan": pemesan, "periode": mulai, "jumlah": jumlah, "ambigu": sorted(ambigu)}
    for name in columns:
      columns[name][1] += 1
      if got[name] == want[name]:
        columns[name][0] += 1
      else:
        misses.append((text, name, want[name], got[name]))
  return columns, misses


if __name__ == "__main__":
  columns, misses = score()
  print(f"{len(CASES)} chat")
  for name, (right, total) in columns.items():
    print(f"{name:8s} {right}/{total} = {right / total:.0%}")
  for miss in misses:
    print("MISS", miss)
