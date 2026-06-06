# Studi Komparatif Algoritma Log Parsing untuk Otomatisasi Ekstraksi Event Template dari Unstructured System Log

**Mini Project — Komputasi Berbasis Jaringan (Digital Forensics & Incident Response)**
Benchmark toolkit: `logpai/logparser` (paket PyPI `logparser3`) · Dataset: `loghub_2k_corrected` (16 sistem) · Environment: lokal (Windows, Python 3.9.13)

---

## 1. Ringkasan Eksekutif

Mini project ini membandingkan **5 algoritma log parsing** — **Drain, Spell, IPLoM, Logram, Brain** — pada **16 dataset** sistem nyata (`loghub_2k_corrected`, 2.000 baris/sistem) di tiga dimensi: **akurasi** (GA, PA, FGA), **efisiensi komputasi** (parsing time, peak memory, throughput, skalabilitas), dan **kualitas template** (over/under-abstraction). Ground truth memakai versi **corrected** (koreksi ICSE 2022). Seed 42, 3 ulangan per kombinasi.

**Temuan utama:**

1. **Brain adalah parser terbaik secara keseluruhan** — rata-rata **GA = 0.977** dan **FGA = 0.929**, jauh di atas parser lain, dan unggul signifikan secara statistik (Friedman p = 6.5×10⁻⁸). Brain satu-satunya parser yang konsisten tinggi di hampir semua domain.
2. **Drain** menempati posisi kedua (GA 0.861) dan memiliki **PA tertinggi (0.400)** — template string-nya paling sering identik dengan ground truth.
3. **Logram paling lemah** akurasinya (GA 0.551, FGA 0.422). Pada data kecil (2k) ia tercepat (~26.000 baris/dtk), tetapi keunggulan ini **tidak bertahan pada data nyata berskala besar** (lihat poin 4) karena pendekatan n-gram-nya cenderung **over-abstraction** (33% template terlalu general).
4. **Efisiensi sangat bergantung skala & keragaman template** (data nyata, HDFS 11 juta baris): Logram yang tampak tercepat pada data kecil justru **paling lambat & tidak praktis pada skala besar** — Linux 500K ~2.365 s (211 baris/dtk), HDFS 500K 297 s. *(Branch ini memakai patch agar Logram tidak crash seperti di `main`; lihat §4.4.)* Sebaliknya **Drain & IPLoM paling stabil & cepat**, dan **Brain paling boros memori** (~1,4 GB pada 500K). Kesimpulan efisiensi dari data kecil bisa menyesatkan.
5. **Kualitas parsing berdampak langsung ke downstream:** pada deteksi anomali berbasis frekuensi, Brain mencapai F1 = 0.978 sedangkan Logram hanya 0.523 — parser buruk memfragmentasi template dan menghasilkan anomali palsu.
6. **PA rendah untuk semua parser** (terbaik hanya 0.400): PA sangat ketat terhadap konvensi format template, menjadikannya metrik pembeda yang melengkapi GA.

---

## 2. Pendahuluan

**Log abstraction / log parsing** mengubah *raw log message* tak terstruktur menjadi **event template** terstruktur dengan mengganti bagian dinamis (angka, IP, path, ID) menjadi wildcard `<*>`. Contoh:

```
raw  : PacketResponder 1 for block blk_38865049064139660 terminating
templ: PacketResponder <*> for block <*> terminating
```

Proses ini fondasi pipeline log analytics modern (anomaly detection, root-cause analysis, AIOps). Toolkit `logpai/logparser` (ICSE 2019, DSN 2016) menyediakan implementasi banyak algoritma parsing dan benchmark pada dataset `loghub`. **Tujuan:** membandingkan algoritma pada tiga dimensi dan menentukan parser paling praktis untuk pipeline AIOps.

---

## 3. Infrastruktur & Metodologi

### 3.1 Environment (reproducibility)
- **Komputer lokal** (Windows, Python 3.9.13). Virtual environment terpisah `mini_project/.venv`.
- **Toolkit dari PyPI:** `pip install logparser3==1.0.4` (terverifikasi memuat kelima parser termasuk Brain) — bukan dari source repositori induk; project bersifat mandiri.
- **Dependensi** (`requirements.txt`): `logparser3`, `regex==2022.3.2`, `numpy`, `pandas`, `scipy`, `scikit-learn`, `tqdm`, `nltk`, `matplotlib`, `seaborn`, `scikit-posthocs`.
- **Seed 42**, 3 ulangan per kombinasi. Parsing time diukur `time.perf_counter()`, peak memory `tracemalloc` (run terpisah agar timing tidak terbebani profiler).
- **Endpoint tunggal:** `python main.py` menjalankan seluruh tahap (benchmark → hyperparameter → skalabilitas → downstream → tabel → visualisasi).

### 3.2 Parser yang diuji (5 parser, 4 family)
| Parser | Family | Hyperparameter kunci |
|---|---|---|
| Drain | Tree-based (fixed-depth tree) | `depth`, `st` (similarity threshold) |
| Brain | Tree-based (bidirectional parallel tree) | `threshold`, `delimiter` |
| Spell | Streaming (Longest Common Subsequence) | `tau` |
| Logram | N-gram (n-gram dictionary) | `doubleThreshold`, `triThreshold` |
| IPLoM | Clustering (iterative partitioning) | `CT`, `lowerBound` |

Hyperparameter default per dataset diambil dari konfigurasi resmi `logparser` (lihat `config.py`).

### 3.3 Dataset
`loghub_2k_corrected`: HDFS, Hadoop, Spark, Zookeeper, BGL, HPC, Thunderbird, Windows, Linux, Android, HealthApp, Apache, Proxifier, OpenSSH, OpenStack, Mac (16 sistem, 2.000 baris dengan ground-truth template terkoreksi ICSE 2022). Versi corrected dipakai sebagai **satu-satunya** acuan untuk GA, PA, dan FGA.

### 3.4 Definisi metrik
- **GA (Group Accuracy):** proporsi pesan yang di-assign ke grup/template benar (message-level grouping). *Metrik utama.* Dihitung dengan evaluator resmi `logparser.utils.evaluator`.
- **PA (Parsing Accuracy):** proporsi pesan yang **string template-nya identik** dengan ground truth (ICSE 2022).
- **FGA (Full-Group Accuracy):** F1 di level template — sebuah template benar bila **himpunan pesan anggotanya identik** dengan satu ground-truth template.
- **Jumlah Template, Over-abstraction Rate** (% template dengan rasio token `<*>` > 50%), **Under-abstraction Rate** (% GT template yang terpecah ≥2 template parser), **Parsing Time, Peak Memory, Throughput, Template Stability (CV)**.

### 3.5 Catatan koreksi terhadap dokumen tugas
1. **Kolom "Accuracy" pada benchmark repo = GA**, bukan PA. PA & FGA tidak ada di evaluator bawaan dan **dibangun khusus** (`metrics.py`).
2. **Parameter Brain yang sebenarnya `threshold` (integer)**, bukan "tau (0.3–0.9)". Sweep Brain pada `threshold ∈ {2,3,4,5,6}`.
3. **Ground truth corrected** (ICSE 2022) dipakai untuk seluruh metrik.

### 3.6 Desain Eksperimen (Variabel)
Studi ini berbentuk eksperimen faktorial: beberapa faktor divariasikan, sisanya dijaga konstan, lalu variabel respon diukur.

**Variabel tetap** (dikontrol agar perbandingan adil): dataset `loghub_2k_corrected` (16 sistem, 2.000 baris/sistem); preprocessing default per parser; seed 42; 3 ulangan (dilaporkan rata-rata); environment lokal (Windows, Python 3.9.13); definisi metrik mengikuti ICSE 2019/2022.

**Variabel manipulasi (faktor & level):**
| Faktor | Level |
|---|---|
| Algoritma parser | Drain, Spell, IPLoM, Logram, Brain (5) |
| Dataset sistem log | 16 sistem loghub |
| Hyperparameter Drain | depth {2,3,4,5} × st {0.3,0.4,0.5,0.6,0.7} (HDFS, Linux, OpenSSH) |
| Hyperparameter Brain | threshold {2,3,4,5,6} (koreksi dari "tau" pada dokumen tugas) |
| Volume log (skalabilitas) | 2K, 10K, 50K, 100K, 500K (HDFS, Linux) |
| Kategori parser | tree-based, streaming (LCS), n-gram, clustering |

**Variabel respon (diukur):** GA, PA, FGA, jumlah template, over-abstraction rate (%), under-abstraction rate (%), parsing time (detik), peak memory (MB), throughput (baris/dtk), template stability (CV).

---

## 4. Hasil & Analisis

### 4.1 Akurasi

#### Tabel 4.4 — Group Accuracy (GA)
| Dataset | Drain | Spell | IPLoM | Logram | Brain |
| --- | --- | --- | --- | --- | --- |
| HDFS | 0.9975 | 1.0000 | 1.0000 | 0.9300 | 0.9975 |
| Hadoop | 0.9475 | 0.7775 | 0.9540 | 0.4510 | 0.9490 |
| Spark | 0.9200 | 0.9050 | 0.9200 | 0.2820 | 0.9975 |
| Zookeeper | 0.9665 | 0.9635 | 0.9615 | 0.7235 | 0.9875 |
| BGL | 0.9625 | 0.7865 | 0.9390 | 0.5870 | 0.9860 |
| HPC | 0.8870 | 0.6540 | 0.8290 | 0.9105 | 0.9450 |
| Thunderbird | 0.9550 | 0.8435 | 0.6630 | 0.5540 | 0.9710 |
| Windows | 0.9970 | 0.9885 | 0.5670 | 0.6940 | 0.9970 |
| Linux | 0.6900 | 0.6050 | 0.6715 | 0.3610 | 0.9960 |
| Android | 0.8305 | 0.8625 | 0.7560 | 0.7420 | 0.8630 |
| HealthApp | 0.7800 | 0.6390 | 0.8215 | 0.2665 | 1.0000 |
| Apache | 1.0000 | 1.0000 | 1.0000 | 0.3125 | 1.0000 |
| Proxifier | 0.5265 | 0.5265 | 0.5165 | 0.5035 | 1.0000 |
| OpenSSH | 0.7890 | 0.5555 | 0.5415 | 0.6105 | 0.9985 |
| OpenStack | 0.7325 | 0.7640 | 0.3305 | 0.3255 | 1.0000 |
| Mac | 0.7865 | 0.7565 | 0.6705 | 0.5680 | 0.9420 |
| **Rata-rata** | **0.8605** | **0.7892** | **0.7588** | **0.5513** | **0.9769** |

#### Tabel 4.4 (PA) — Parsing Accuracy
| Dataset | Drain | Spell | IPLoM | Logram | Brain |
| --- | --- | --- | --- | --- | --- |
| HDFS | 0.6255 | 0.3005 | 0.0000 | 0.0045 | 0.9585 |
| Hadoop | 0.5135 | 0.1125 | 0.1045 | 0.1190 | 0.1555 |
| Spark | 0.3820 | 0.3205 | 0.3205 | 0.2810 | 0.3755 |
| Zookeeper | 0.4970 | 0.4520 | 0.4520 | 0.4735 | 0.5015 |
| BGL | 0.3435 | 0.1965 | 0.2925 | 0.1245 | 0.4070 |
| HPC | 0.6355 | 0.5295 | 0.6375 | 0.6430 | 0.6600 |
| Thunderbird | 0.0465 | 0.0265 | 0.0295 | 0.0040 | 0.0450 |
| Windows | 0.4620 | 0.0035 | 0.0010 | 0.1405 | 0.4615 |
| Linux | 0.1720 | 0.0875 | 0.1480 | 0.1240 | 0.1750 |
| Android | 0.5475 | 0.1500 | 0.0995 | 0.2780 | 0.2385 |
| HealthApp | 0.2305 | 0.1520 | 0.1490 | 0.1120 | 0.2540 |
| Apache | 0.6935 | 0.6935 | 0.6935 | 0.0065 | 0.6995 |
| Proxifier | 0.5035 | 0.4780 | 0.0000 | 0.0000 | 0.5265 |
| OpenSSH | 0.5080 | 0.1905 | 0.0000 | 0.2980 | 0.2850 |
| OpenStack | 0.0185 | 0.0000 | 0.0000 | 0.0000 | 0.1120 |
| Mac | 0.2175 | 0.0325 | 0.0405 | 0.1685 | 0.3420 |
| **Rata-rata** | **0.3998** | **0.2328** | **0.1855** | **0.1736** | **0.3873** |

#### Tabel 4.4 (FGA) — Full-Group Accuracy
| Dataset | Drain | Spell | IPLoM | Logram | Brain |
| --- | --- | --- | --- | --- | --- |
| HDFS | 0.8667 | 1.0000 | 1.0000 | 0.5946 | 0.8667 |
| Hadoop | 0.8203 | 0.6050 | 0.8626 | 0.3028 | 0.8880 |
| Spark | 0.7692 | 0.5106 | 0.7692 | 0.0731 | 0.9118 |
| Zookeeper | 0.8542 | 0.7290 | 0.7447 | 0.4536 | 0.8485 |
| BGL | 0.8333 | 0.4869 | 0.8319 | 0.4793 | 0.9312 |
| HPC | 0.7527 | 0.7391 | 0.7111 | 0.6526 | 0.8542 |
| Thunderbird | 0.7734 | 0.6379 | 0.7835 | 0.2200 | 0.9150 |
| Windows | 0.9320 | 0.7767 | 0.7742 | 0.4444 | 0.9388 |
| Linux | 0.9304 | 0.8018 | 0.7963 | 0.1600 | 0.9748 |
| Android | 0.7842 | 0.8343 | 0.7475 | 0.5018 | 0.8848 |
| HealthApp | 0.3514 | 0.3668 | 0.4633 | 0.1037 | 1.0000 |
| Apache | 1.0000 | 1.0000 | 1.0000 | 0.3636 | 1.0000 |
| Proxifier | 0.5385 | 0.1373 | 0.6000 | 0.4545 | 1.0000 |
| OpenSSH | 0.8800 | 0.6792 | 0.7200 | 0.7692 | 0.9434 |
| OpenStack | 0.1170 | 0.0891 | 0.6933 | 0.5750 | 1.0000 |
| Mac | 0.7973 | 0.6838 | 0.7431 | 0.5963 | 0.9018 |
| **Rata-rata** | **0.7500** | **0.6298** | **0.7650** | **0.4215** | **0.9287** |

**Analisis akurasi.**
- **Brain mendominasi GA & FGA**, dengan keunggulan ekstrem pada dataset yang menyulitkan parser lain: Linux (0.996 vs Drain 0.690), OpenStack (1.000 vs IPLoM 0.331), Proxifier (1.000 vs ~0.52), HealthApp (1.000 vs Logram 0.267). Menunjukkan robustness lintas domain.
- **Drain stabil** namun kalah pada beberapa kasus sulit (Linux 0.690, Proxifier 0.527). GA HDFS kami (0.9975) cocok dengan baseline resmi Drain, memvalidasi reproducibility harness.
- **PA jauh di bawah GA untuk semua parser** (terbaik 0.400 oleh Drain). PA menuntut string template identik, sehingga sensitif terhadap konvensi wildcard & preprocessing regex. Contoh: HDFS Brain PA 0.959 vs Drain 0.626 — regex Drain mengubah `blk_<id>` menjadi `<*>` (kehilangan prefiks). PA melengkapi GA, bukan menggantikan.
- **FGA**: Brain (0.929) memimpin; menariknya IPLoM (0.765) sedikit di atas Drain (0.750) pada FGA meski GA-nya lebih rendah — IPLoM lebih sering membentuk grup yang persis benar walau total grouping-nya kurang akurat.

![Heatmap GA](../figures/heatmap_GA.png)
![Heatmap PA](../figures/heatmap_PA.png)
![Heatmap FGA](../figures/heatmap_FGA.png)
![Ranking GA](../figures/bar_ranking_GA.png)

### 4.2 Performa Komputasi (Tabel 4.4b)

| Metrik | Drain | Spell | IPLoM | Logram | Brain |
| --- | --- | --- | --- | --- | --- |
| Parsing Time — HDFS (s) | 0.205 | 0.188 | 0.165 | 0.107 | 0.176 |
| Parsing Time — Linux (s) | 0.196 | 0.184 | 0.184 | 0.090 | 0.223 |
| Parsing Time — Hadoop (s) | 0.201 | 0.200 | 0.206 | 0.078 | 0.223 |
| Peak Memory — HDFS (MB) | 2.14 | 1.93 | 2.79 | 2.20 | 5.71 |
| Peak Memory — Linux (MB) | 2.27 | 2.23 | 3.42 | 2.07 | 6.41 |
| Throughput rata-rata (baris/dtk) | 11771 | 9655 | 12095 | 25911 | 12520 |
| Jumlah Template — HDFS (GT=14) | 16 | 14 | 14 | 23 | 16 |
| Jumlah Template — Linux (GT=118) | 112 | 99 | 98 | 32 | 120 |
| Over-abstraction Rate (%) | 4.42 | 0.95 | 2.35 | 33.38 | 4.67 |
| Under-abstraction Rate (%) | 7.01 | 8.51 | 4.00 | 12.36 | 3.15 |
| Template Stability CV | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |

**Analisis efisiensi (skala 2k).**
- **Logram tercepat** (throughput ~25.900 baris/dtk) karena hanya membangun kamus n-gram — namun dibayar akurasi terburuk, dan keunggulan kecepatan ini runtuh pada data nyata berskala besar (lihat §4.4).
- **IPLoM dan Brain juga cepat** (~12.000–12.500 baris/dtk); **Spell paling lambat** (~9.700 baris/dtk) karena pencocokan LCS. Drain di tengah (~11.800).
- **Brain memakai memori paling besar** (~5,7–6,4 MB pada 2k) karena struktur bidirectional parallel tree; parser lain ~2–3 MB.
- **Template Stability CV = 0** untuk semua parser: kelima parser **deterministik**, jumlah template identik antar-3-run. Metrik ini baru bernilai > 0 untuk parser stokastik (mis. MoLFI/NuLog) yang di luar scope.

![Pareto akurasi vs waktu](../figures/scatter_pareto.png)
![Radar multi-metrik](../figures/radar_multimetric.png)

### 4.3 Hyperparameter Sensitivity (Tabel 4.4c)

#### Drain — GA sebagai fungsi `depth × st`
**HDFS** (insensitif depth; sensitif st):
| depth\st | 0.3 | 0.4 | 0.5 | 0.6 | 0.7 |
| --- | --- | --- | --- | --- | --- |
| 2 | 0.9975 | 0.9975 | 0.9975 | 0.9400 | 0.6530 |
| 3 | 0.9975 | 0.9975 | 0.9975 | 0.9400 | 0.6530 |
| 4 | 0.9975 | 0.9975 | 0.9975 | 0.9400 | 0.6530 |
| 5 | 0.9975 | 0.9975 | 0.9975 | 0.9400 | 0.6530 |

**Linux** (st rendah lebih baik; depth sedikit membantu):
| depth\st | 0.3 | 0.4 | 0.5 | 0.6 | 0.7 |
| --- | --- | --- | --- | --- | --- |
| 2 | 0.6710 | 0.6725 | 0.2210 | 0.2260 | 0.2355 |
| 3 | 0.6710 | 0.6725 | 0.2210 | 0.2260 | 0.2355 |
| 4 | 0.6820 | 0.6840 | 0.2320 | 0.2320 | 0.2355 |
| 5 | 0.6900 | 0.6900 | 0.2380 | 0.2380 | 0.2355 |

**OpenSSH** (depth tinggi membantu):
| depth\st | 0.3 | 0.4 | 0.5 | 0.6 | 0.7 |
| --- | --- | --- | --- | --- | --- |
| 2 | 0.5275 | 0.5275 | 0.5275 | 0.7195 | 0.6785 |
| 3 | 0.5275 | 0.5275 | 0.5275 | 0.7195 | 0.6785 |
| 4 | 0.7195 | 0.7195 | 0.7195 | 0.7195 | 0.6785 |
| 5 | 0.7890 | 0.7890 | 0.7890 | 0.7890 | 0.7480 |

#### Brain — GA sebagai fungsi `threshold` (koreksi dari "tau" pada dokumen tugas)
| Dataset | th=2 | th=3 | th=4 | th=5 | th=6 |
| --- | --- | --- | --- | --- | --- |
| HDFS | 0.9975 | 0.9975 | 0.9975 | 0.9975 | 0.9975 |
| Linux | 0.7360 | 0.8075 | 0.9960 | 0.8735 | 0.8735 |
| OpenSSH | 0.7195 | 0.9985 | 0.9985 | 0.9985 | 0.9985 |

**Analisis sensitivity.**
- **`st` adalah parameter Drain paling kritis** dan arah optimalnya **bergantung dataset**: HDFS/Linux menuntut `st` rendah (≤0.4–0.5), OpenSSH lebih baik pada `st` tinggi (≥0.6). `depth` hampir tak berpengaruh kecuali OpenSSH (depth 5 menaikkan GA 0.72→0.79). Tuning Drain sulit digeneralisasi lintas dataset.
- **Brain lebih robust:** HDFS konstan; Linux optimal pada `threshold = 4` (0.996); OpenSSH stabil untuk `threshold ≥ 3`. Robustness ini memperkuat posisi Brain.

![Sensitivity Drain](../figures/hyperparam_drain.png)
![Sensitivity Brain](../figures/hyperparam_brain.png)

### 4.4 Skalabilitas

> **Branch `logram-patch`:** bagian ini memakai **patch robustness Logram** (`logram_patch.py`) yang menangani baris non-format sehingga Logram **tidak lagi crash**. Pada versi `main` (tanpa patch), Logram gagal/crash pada Linux ≥10K.

Kelima parser dijalankan pada HDFS dan Linux di volume **2K, 10K, 50K, 100K, 500K** baris menggunakan **data nyata berskala penuh**: HDFS_v1 (**11,18 juta baris**) dan Linux penuh (**25.567 baris**; volume di atasnya di-cycle). Berbeda dengan replikasi, di sini **jumlah template tumbuh seiring volume** (mis. HDFS: 12 → 35 template; Linux: 262 → 500+), sehingga uji ini mencerminkan beban nyata.

**Volume terbesar (500K baris):**
| Parser | HDFS time (s) | HDFS mem (MB) | HDFS l/s | Linux time (s) | Linux mem (MB) | Linux l/s |
| --- | --- | --- | --- | --- | --- | --- |
| Drain | 112.4 | 527 | 4450 | **82.8** | 498 | **6039** |
| Spell | 105.9 | 471 | 4723 | 125.7 | 444 | 3977 |
| IPLoM | 94.3 | 713 | 5301 | 90.4 | 761 | 5533 |
| Logram | 297.1 | 519 | 1683 | **2365.1** | 475 | **211** |
| Brain | 117.2 | **1439** | 4266 | 124.0 | **1452** | 4032 |

**Analisis skalabilitas (data nyata, Logram dipatch).**
- **Temuan terpenting — keunggulan kecepatan Logram adalah artefak data kecil.** Setelah patch (tidak crash), Logram tetap **tidak praktis pada skala besar yang beragam**: pada **Linux 500K butuh ~2.365 detik (≈39 menit), throughput anjlok ke 211 baris/dtk** (~28× lebih lambat dari Drain 83 s) dengan over-fragmentasi parah (**1.061 template** vs ~500 ground truth). Pada HDFS 500K pun paling lambat (297 s). Jadi kesimpulan kualitatif sama dengan versi `main`: Logram tidak cocok untuk log berskala besar/beragam — bedanya kini "sangat lambat" alih-alih "crash".
- **Drain dan IPLoM paling skalabel & stabil**: throughput relatif konstan 2K→500K (~5.300–6.000 l/s), scaling mendekati linear. Drain tercepat di Linux 500K (83 s).
- **Brain: akurasi terbaik dengan biaya memori tertinggi** (≈1,4–1,45 GB pada 500K vs IPLoM ~0,7–0,76 GB dan lainnya ~0,45–0,53 GB); waktunya moderat (~117–124 s).
- **Spell** konsisten lebih lambat (~3.900–4.700 l/s).
- **Implikasi praktis:** untuk pipeline volume tinggi, **Drain/IPLoM paling aman**; **Brain** dipakai bila akurasi prioritas dan memori memadai; **Logram dihindari** untuk data berskala besar/beragam (lambat ekstrem walau sudah dipatch).

![Skalabilitas](../figures/scalability.png)

### 4.5 Kualitas Template (Over/Under-abstraction)

- **Logram sangat over-abstraction (33.4%)**: sepertiga template-nya didominasi `<*>`, kehilangan informasi semantik — konsisten dengan FGA/PA terendah; pada HealthApp menghasilkan 542 template (vs 75 GT).
- **Spell under-abstraction tertinggi (8.5%)**, cenderung memecah template (OpenStack 451 vs 43 GT).
- **Brain paling seimbang**: under-abstraction terendah (3.2%), over-abstraction moderat (4.7%), jumlah template paling mendekati GT (Linux 120 vs 118; HealthApp 75 vs 75).

![Kualitas template](../figures/template_quality.png)
![Box plot per family](../figures/boxplot_family.png)

### 4.6 Uji Signifikansi Statistik (Friedman + Nemenyi)

**Friedman:** χ²(4) = **39.16**, **p = 6.45×10⁻⁸** (≪ 0.05). H₀ ditolak — perbedaan GA antar-parser **signifikan secara statistik**. Average rank (kecil = lebih baik): **Brain 1.3** → Drain 2.5 → Spell 3.2 → IPLoM 3.3 → **Logram 4.6**. Pada Critical Difference diagram (Nemenyi):
- **Brain unggul signifikan** atas Spell, IPLoM, dan Logram;
- **Brain dan Drain tidak berbeda signifikan** satu sama lain; demikian pula klik Spell–IPLoM dan Spell–IPLoM–Logram saling tumpang tindih;
- **Logram berbeda signifikan dari Brain dan Drain** (terburuk).

Kesimpulan statistik memperkuat ranking deskriptif: keunggulan Brain bukan kebetulan.

![Critical Difference diagram](../figures/cd_diagram.png)

### 4.7 Downstream Use-Case: Anomaly Detection

Deteksi anomali sederhana berbasis frekuensi (template langka, frekuensi ≤ 5 dari 2.000 baris, ditandai anomali). Ground truth memberi himpunan anomali ideal; tiap parser dinilai precision/recall/F1 terhadapnya.

| Parser | Anomaly F1 | Precision | Recall | #Anomali parser | #Anomali GT |
| --- | --- | --- | --- | --- | --- |
| Brain | **0.978** | 0.972 | 0.986 | 104.9 | 101.5 |
| IPLoM | 0.892 | 0.931 | 0.875 | 95.6 | 101.5 |
| Drain | 0.834 | 0.827 | 0.944 | 151.3 | 101.5 |
| Spell | 0.713 | 0.665 | 0.918 | 166.8 | 101.5 |
| Logram | 0.523 | 0.675 | 0.590 | 110.3 | 101.5 |

**Analisis downstream.** Urutan kualitas parsing tercermin langsung pada kualitas deteksi anomali. Parser yang **memfragmentasi template** meng-**inflasi anomali palsu**: Spell menandai rata-rata 166.8 anomali (vs 101.5 GT) → presisi 0.665; pada OpenStack, Spell/Drain bahkan menandai 481/544 "anomali" (vs 9 GT). Brain memproduksi himpunan anomali nyaris identik dengan ground truth (F1 0.978). Ini membuktikan tesis utama: **kualitas log parsing menentukan kualitas AIOps hilir**.

![Dampak downstream](../figures/downstream_impact.png)

---

## 5. Diskusi

### 5.1 Ranking keseluruhan
| Rank | Parser | GA | PA | FGA | Time 2k (s) | Throughput 2k | Mem 2k (MB) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | **Brain** | 0.9769 | 0.3873 | 0.9287 | 0.171 | 12520 | 5.76 |
| 2 | Drain | 0.8605 | 0.3998 | 0.7500 | 0.184 | 11771 | 2.24 |
| 3 | Spell | 0.7892 | 0.2328 | 0.6298 | 0.261 | 9655 | 2.68 |
| 4 | IPLoM | 0.7588 | 0.1855 | 0.7650 | 0.172 | 12095 | 3.05 |
| 5 | Logram | 0.5513 | 0.1736 | 0.4215 | 0.084 | 25911 | 2.36 |

### 5.2 Trade-off & Pareto
Pada bidang **akurasi vs kecepatan (2k)**, **Brain mendominasi Pareto front** (akurasi tertinggi, kecepatan kompetitif). Logram menukar akurasi demi kecepatan ekstrem; IPLoM hemat & cepat tapi akurasi sedang; Spell paling lambat. **Namun pada data nyata berskala besar trade-off berubah drastis:** Brain menjadi paling boros memori, sedangkan **Logram justru paling lambat** (di `main` bahkan crash; di branch ini sudah dipatch namun tetap lambat ekstrem — Linux 500K ~39 menit). **Drain dan IPLoM menjadi titik kompromi terbaik di skala besar** — cepat, stabil, dan hemat memori relatif.

### 5.3 Rekomendasi untuk pipeline AIOps
**Brain direkomendasikan sebagai parser default** untuk forensik/AIOps:
1. Akurasi grouping & template tertinggi dan paling konsisten lintas domain.
2. Robust terhadap hyperparameter (mengurangi beban tuning per-dataset — kelemahan Drain).
3. Menghasilkan sinyal downstream (anomaly detection) paling bersih.
4. **Catatan skala:** memori Brain tumbuh paling cepat (≈1,4 GB pada 500K). Untuk volume sangat tinggi dengan sumber daya terbatas, **Drain atau IPLoM** adalah alternatif paling praktis (cepat & stabil pada uji data nyata, akurasi peringkat 2–4). **Logram tidak disarankan** untuk data berskala besar/beragam: bahkan setelah dipatch agar tidak crash, ia sangat lambat (Linux 500K ~39 menit) dan over-fragmentasi.

Logram tidak disarankan untuk analytics yang menuntut akurasi.

---

## 6. Ancaman Validitas & Keterbatasan
- **Skala data:** evaluasi akurasi memakai 2.000 baris/sistem (ground truth corrected). Skalabilitas memakai **data nyata** (HDFS_v1 11,18 juta baris; Linux penuh 25.567 baris, volume di atasnya di-cycle), sehingga mencerminkan pertumbuhan ruang template yang sebenarnya.
- **Bug Logram upstream** (`tokenSpliter` melempar `message referenced before assignment` pada baris non-format) adalah keterbatasan parser/implementasi, bukan harness. Branch `logram-patch` menambahkan patch robustness (`logram_patch.py`) sehingga Logram tidak crash; setelah dipatch Logram tetap sangat lambat & over-fragmentasi pada skala besar — keduanya menunjukkan Logram tidak cocok untuk log berskala besar/beragam.
- **Cakupan parser:** 5 dari banyak parser (sesuai scope tugas). Parser stokastik/ML/LLM tidak diuji; karenanya CV = 0 untuk semua parser deterministik.
- **PA & format template:** PA sensitif terhadap konvensi wildcard/regex; sebagian perbedaan PA mencerminkan gaya penulisan template.
- **Hyperparameter:** memakai default per-dataset dari konfigurasi resmi (best-effort default, bukan tuning seragam).

---

## 7. Kesimpulan
Dari studi komparatif 5 algoritma pada 16 dataset (ground truth corrected), **Brain adalah algoritma terbaik dan paling praktis**: akurasi grouping (GA 0.977) dan template (FGA 0.929) tertinggi, robust terhadap hyperparameter, dan menghasilkan sinyal downstream paling bersih, dengan keunggulan signifikan secara statistik. Drain runner-up (PA tertinggi, hemat memori). Logram tercepat pada data kecil namun akurasi terburuk; pada uji **data nyata berskala besar** keunggulan kecepatannya runtuh — tanpa patch ia crash pada Linux ≥10K, dan setelah dipatch (branch `logram-patch`) tetap paling lambat (Linux 500K ~39 menit) — sementara Brain paling boros memori dan **Drain/IPLoM justru paling stabil & efisien**. Studi ini menegaskan dua hal: **pemilihan algoritma log parsing berdampak langsung pada kualitas pipeline AIOps hilir**, dan **kesimpulan efisiensi harus divalidasi pada data berskala nyata, bukan sampel kecil/replikasi**.

---

## 8. Referensi
1. Zhu et al. *Tools and Benchmarks for Automated Log Parsing.* ICSE 2019.
2. He et al. *An Evaluation Study on Log Parsing and Its Use in Log Mining.* DSN 2016.
3. He et al. *Drain: An Online Log Parsing Approach with Fixed Depth Tree.* ICWS 2017.
4. Yu et al. *Brain: Log Parsing with Bidirectional Parallel Tree.* TSC 2023.
5. Khan et al. *Guidelines for Assessing the Accuracy of Log Message Template Identification Techniques.* ICSE 2022. (dasar metrik PA/FGA & ground-truth corrected)
6. Repositori toolkit & dataset: logpai/logparser, logpai/loghub.

---

## 9. Lampiran — Reproduksi
Folder `mini_project/` bersifat mandiri. Setup & jalankan (lihat `README.md`):
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py            # seluruh pipeline
# atau: .\.venv\Scripts\python.exe main.py --skip-scalability
```
Output: `results/` (CSV + `tables.md`), `figures/` (PNG), laporan ini di `report/laporan.md`.

**Data skala penuh untuk uji skalabilitas** (unduh, ekstrak, letakkan di `data/fullscale/`):
- HDFS_v1: https://zenodo.org/records/8196385/files/HDFS_v1.zip?download=1 → `data/fullscale/HDFS.log`
- Linux: https://zenodo.org/records/8196385/files/Linux.tar.gz?download=1 → `data/fullscale/Linux.log`
