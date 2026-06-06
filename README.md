# Mini Project — Studi Komparatif Algoritma Log Parsing

Studi komparatif **5 algoritma log parsing** (Drain, Spell, IPLoM, Logram, Brain) pada **16 dataset** sistem log di tiga dimensi: **akurasi** (GA, PA, FGA), **efisiensi komputasi** (parsing time, peak memory, throughput, skalabilitas), dan **kualitas template** (over/under-abstraction). Mata kuliah *Komputasi Berbasis Jaringan* — Digital Forensics & Incident Response.

Project ini **mandiri**: toolkit log parsing dipasang dari PyPI (`logparser3`), dan dataset disertakan di folder `data/`. Tidak ada ketergantungan ke folder lain.

- **Ground truth:** `loghub_2k_corrected` (versi terkoreksi ICSE 2022) sebagai satu-satunya acuan untuk semua metrik.

## 1. Prasyarat
- Python **3.9+** (diuji pada 3.9.13, Windows).

## 2. Setup
Dari dalam folder `mini_project/`:

```powershell
# 1. Buat virtual environment
python -m venv .venv

# 2. Install seluruh dependensi (termasuk logparser3 dari PyPI)
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

(Pada macOS/Linux: `python3 -m venv .venv` lalu `.venv/bin/python -m pip install -r requirements.txt`.)

## 3. Menjalankan
**Satu perintah untuk seluruh proses** (benchmark → hyperparameter → skalabilitas → downstream → tabel → visualisasi):

```powershell
.\.venv\Scripts\python.exe main.py
```

Opsi melewati tahap skalabilitas (paling lama, ~puluhan menit pada volume 500K):

```powershell
.\.venv\Scripts\python.exe main.py --skip-scalability
```

Setiap tahap juga bisa dijalankan terpisah, mis. `python benchmark.py`, `python tables.py`, `python visualize.py`.

Hasil: tabel CSV + `results/tables.md` di `results/`, grafik PNG di `figures/`, laporan di `report/laporan.md`.

## 4. Struktur
```
mini_project/
  main.py            # endpoint: menjalankan seluruh pipeline
  config.py          # path, daftar parser/dataset, setting per parser, factory parser
  metrics.py         # metrik GA, PA, FGA, over/under-abstraction
  benchmark.py       # tahap 1: akurasi & efisiensi (5 parser x 16 dataset x 3 run)
  hyperparameter.py  # tahap 2: sensitivitas hyperparameter (Drain, Brain)
  scalability.py     # tahap 3: parsing time & memori vs volume (2K-500K)
  downstream.py      # tahap 4: anomaly detection berbasis frekuensi
  tables.py          # tahap 5: agregasi hasil menjadi tabel
  visualize.py       # tahap 6: visualisasi
  requirements.txt
  data/loghub_2k_corrected/   # dataset + ground truth terkoreksi
  results/                    # output CSV + tables.md
  figures/                    # output PNG
  report/laporan.md           # laporan komparatif
```

## 5. Metrik
| Metrik | Arti |
|---|---|
| GA | Group Accuracy — proporsi pesan dikelompokkan ke template benar |
| PA | Parsing Accuracy — proporsi pesan dengan string template identik ground truth |
| FGA | Full-Group Accuracy — F1 di level template |
| Over/Under-abstraction Rate | kualitas template (terlalu general / terpecah) |
| Parsing time / Peak memory / Throughput | efisiensi (perf_counter + tracemalloc) |

## 6. Uji skalabilitas dengan data skala penuh (opsional)
Secara default `scalability.py` membentuk volume besar dengan mereplikasi 2.000 baris
(mengukur scaling komputasi). Untuk menguji dengan log nyata berskala besar, unduh
dataset penuh lalu letakkan sebagai `data/fullscale/<Dataset>.log` (mis.
`data/fullscale/HDFS.log`, `data/fullscale/Linux.log`). `scalability.py` akan otomatis
memakainya (mengambil N baris pertama) dengan setting/log_format dataset yang sama.

**Tautan unduhan langsung (dipakai pada uji skalabilitas ini):**
- HDFS_v1: https://zenodo.org/records/8196385/files/HDFS_v1.zip?download=1 → ekstrak, salin `HDFS.log` ke `data/fullscale/HDFS.log`
- Linux: https://zenodo.org/records/8196385/files/Linux.tar.gz?download=1 → ekstrak, salin `Linux.log` ke `data/fullscale/Linux.log`

Sumber unduhan lain (gratis untuk riset/akademik):
- Loghub (per dataset, tautan Zenodo di README): https://github.com/logpai/loghub
  - HDFS: https://github.com/logpai/loghub/tree/master/HDFS
  - Linux: https://github.com/logpai/loghub/tree/master/Linux
- Loghub di Zenodo (ISSRE'23): https://zenodo.org/records/8196385
- Loghub-2.0 — dataset berskala besar & teranotasi (paling cocok untuk skalabilitas):
  https://github.com/logpai/loghub-2.0 — Zenodo: https://zenodo.org/records/8275861

## 7. Catatan
- Paket PyPI `logparser3` (v1.0.4) memuat kelima parser termasuk Brain.
- Reproducibility: seed 42, 3 ulangan; kelima parser deterministik (CV jumlah template = 0).
- Parameter Brain yang di-sweep adalah `threshold` (integer), bukan "tau".
- Environment: dijalankan di komputer lokal (Windows, Python 3.9.13).
