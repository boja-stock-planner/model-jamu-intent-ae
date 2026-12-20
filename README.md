# Boja AE: layanan FastAPI untuk Tanya AI

Layanan internal yang dipanggil Express (repo FS), tidak pernah langsung oleh browser. Isinya:

| Endpoint | Fungsi |
|---|---|
| `GET /health` | Cek hidup. Tanpa kunci |
| `POST /classify` | Intent sebuah chat (model SVM terkalibrasi, LLM bila ragu) |
| `POST /extract` | Produk, pemesan, periode, dan jumlah dari sebuah chat |
| `POST /ask` | Jawaban dari data yang dikirim Express; angka dicek kode, bukan prompt |

Kontrak lengkap ada di `docs/rencana-teknis.md` (A.10 dan A.14). Aturan proyek ada di `docs/spec-ae.md`.
Belum ada: `/forecast` (menunggu fungsi baseline dari DS), `/explain`, `/insight`, RAG.

## Menjalankan di lokal

```bash
python -m venv venv && source venv/bin/activate     # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                  # isi INTERNAL_API_KEY
uvicorn main:app --reload --port 8000
```

Swagger ada di <http://127.0.0.1:8000/docs> (hanya saat `APP_ENV=development`).

## Env

| Nama | Wajib | Isi |
|---|---|---|
| `INTERNAL_API_KEY` | ya | Dicocokkan dengan header `X-Internal-Key`. **Nilainya harus sama** dengan `ML_INTERNAL_KEY` di repo FS |
| `APP_ENV` | tidak | `development` (bawaan) atau `production`. Production menutup `/docs`, `/redoc`, `/openapi.json` |
| `CLASSIFY_POLICY` | tidak | `model_llm` (bawaan) atau `document` |
| `LLM_FALLBACK_ENABLED` | tidak | `false` mematikan semua panggilan LLM. `/classify` jalan tanpa cadangan, `/ask` selalu menjawab dari template |
| `AI_API_KEY` | tidak | Kunci GLM (lewat router), penyedia utama |
| `GROQ_API_KEY` | tidak | Kunci Groq, cadangan |
| `PORT` | hosting | Diisi hosting (Render) |

Nilai env salah membuat server **gagal start** dengan pesan jelas. Kunci hanya di `.env` (sudah di `.gitignore`) dan di secrets hosting, tidak pernah di kode atau chat.

## Contoh pemanggilan

Ganti `GANTI_DENGAN_KUNCI` dengan nilai `INTERNAL_API_KEY`. Teks chat selalu di body JSON, tidak pernah di URL.

```bash
curl http://127.0.0.1:8000/health
# {"ok":true,"modelIntent":"svm-calibrated-v1","modelForecast":null}
```

```bash
curl -X POST http://127.0.0.1:8000/classify \
  -H "X-Internal-Key: GANTI_DENGAN_KUNCI" -H "Content-Type: application/json" \
  -d '{"text":"omzet bulan ini berapa"}'
# {"intent":"data_bisnis","skor":0.995,"model":"model","aksi":"jawab","pilihan":[]}
```

```bash
curl -X POST http://127.0.0.1:8000/extract \
  -H "X-Internal-Key: GANTI_DENGAN_KUNCI" -H "Content-Type: application/json" \
  -d '{"text":"pesanan pak joko kunyit asam 40 bks bulan lalu","today":"2026-12-20",
       "master":{"produk":[{"id":"KA","nama":"Kunyit Asam","alias":["ka"]}],
                 "pemesan":[{"id":"P3","nama":"Pak Joko","area":"Solo"}]}}'
# {"produk":[{"id":"KA","nama":"Kunyit Asam"}],"pemesan":[{"id":"P3","nama":"Pak Joko"}],
#  "periode":[{"mulai":"2026-11-01","selesai":"2026-11-30","label":"bulan lalu"}],
#  "jumlah":[{"nilai":40,"satuan":"bungkus"}],"ambigu":[]}
```

```bash
curl -X POST http://127.0.0.1:8000/ask \
  -H "X-Internal-Key: GANTI_DENGAN_KUNCI" -H "Content-Type: application/json" \
  -d '{"pertanyaan":"Kenapa Rempah Pagi harus dibuat 2.500?","halaman":"beranda",
       "intent":"data_produksi","skor":0.93,
       "konteks":{"saran":[{"produk":"Rempah Pagi","buat":2500,"satuan":"sachet","stok":800}]}}'
# 200 {"intent","skor","jawaban","sumber","status":"ok"|"template"|"ditolak","model"}
```

Kode error: `401` kunci salah atau tidak ada · `413` body lebih dari 2 MB (`PAYLOAD_TOO_LARGE`) · `422` input tidak sah (teks kosong atau lebih dari 500 huruf, `data_resep` atau konteks berisi resep di `/ask`) · `429 AI_QUOTA` · `504 AI_TIMEOUT` · `502 AI_ERROR` (tiga terakhir hanya `/ask`).

## Tes

```bash
pytest -q
```

Tidak ada tes yang memanggil LLM atau API luar sungguhan. Tes `/ask` memakai LLM palsu (`app.dependency_overrides[get_llm]`).

## Deploy

Start command:

```bash
uvicorn main:app --host 0.0.0.0 --port $PORT
```

Isi env di secrets hosting, bukan di repo: minimal `INTERNAL_API_KEY` dan `APP_ENV=production`, lalu `AI_API_KEY` (dan `GROQ_API_KEY` bila dipakai). Express memanggil `/health` saat start dan tiap 10 menit, sekalian membangunkan service di paket gratis.

Deploy dan pengisian secret produksi dikerjakan manusia.

## Aturan yang dijaga kode

1. Angka di jawaban LLM harus ada di `konteks`. Kalau tidak, jawaban diganti template.
2. Resep tidak pernah dikirim ke LLM.
3. Teks chat tidak masuk log dan tidak ada di URL.
4. FastAPI tidak menyentuh database dan LLM tidak menulis SQL. Data datang dari Express lewat `konteks` dan `master`.
