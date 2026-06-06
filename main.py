"""Endpoint utama: menjalankan seluruh pipeline studi komparatif secara berurutan.

Urutan: benchmark -> hyperparameter -> scalability -> downstream -> tables -> visualize.

Penggunaan:
  python main.py                  # jalankan seluruh tahap
  python main.py --skip-scalability   # lewati uji skalabilitas (tahap paling lama)
"""

import argparse
import time

import benchmark
import hyperparameter
import scalability
import downstream
import tables
import visualize


def _step(title, fn):
    print("\n" + "=" * 70)
    print(">> " + title)
    print("=" * 70)
    start = time.perf_counter()
    fn()
    print("   selesai dalam {0:.1f}s".format(time.perf_counter() - start))


def main():
    ap = argparse.ArgumentParser(description="Pipeline studi komparatif log parsing")
    ap.add_argument("--skip-scalability", action="store_true",
                    help="lewati uji skalabilitas (tahap paling lama)")
    args = ap.parse_args()

    _step("1/6 Benchmark akurasi & efisiensi", benchmark.run)
    _step("2/6 Sensitivitas hyperparameter", hyperparameter.run)
    if not args.skip_scalability:
        _step("3/6 Uji skalabilitas", scalability.run)
    else:
        print("\n>> 3/6 Uji skalabilitas DILEWATI (--skip-scalability)")
    _step("4/6 Downstream anomaly detection", downstream.run)
    _step("5/6 Agregasi tabel", tables.run)
    _step("6/6 Visualisasi", visualize.run)

    print("\nSemua tahap selesai. Lihat results/ dan figures/.")


if __name__ == "__main__":
    main()
