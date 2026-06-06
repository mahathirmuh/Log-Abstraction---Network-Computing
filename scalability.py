"""Uji skalabilitas: parsing time & peak memory terhadap volume log.

Volume 2K-500K untuk HDFS dan Linux. Karena log skala penuh tidak disertakan,
volume besar dibentuk dengan mereplikasi 2.000 baris asli. Ini mengukur scaling
komputasi terhadap jumlah baris; jumlah template unik tetap.
Output: results/scalability.csv.
"""

import os
import time
import random
import tracemalloc
import contextlib

import numpy as np
import pandas as pd

import config

SCALE_DATASETS = ["HDFS", "Linux"]
VOLUMES = [2000, 10000, 50000, 100000, 500000]
SCALE_DIR = os.path.join(config.PARSED_DIR, "_scale_input")
# Bila log skala penuh diunduh dan diletakkan di sini sebagai <Dataset>.log,
# uji skalabilitas memakainya. Jika tidak, log 2k direplikasi sampai volume target.
FULLSCALE_DIR = os.path.join(config.HERE, "data", "fullscale")


@contextlib.contextmanager
def _quiet():
    with open(os.devnull, "w") as devnull, contextlib.redirect_stdout(devnull):
        yield


def _source_lines(dataset):
    full = os.path.join(FULLSCALE_DIR, "{0}.log".format(dataset))
    if os.path.exists(full):
        path, mode = full, "fullscale"
    else:
        indir, log_file, _ = config.dataset_paths(dataset)
        path, mode = os.path.join(indir, log_file), "replicated-2k"
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return [ln.rstrip("\n") for ln in f if ln.strip()], mode


def _make_scaled_log(dataset, volume, lines):
    os.makedirs(SCALE_DIR, exist_ok=True)
    out_name = "{0}_{1}.log".format(dataset, volume)
    with open(os.path.join(SCALE_DIR, out_name), "w", encoding="utf-8") as f:
        for i in range(volume):
            f.write(lines[i % len(lines)] + "\n")
    return out_name


def run():
    rows = []
    for dataset in SCALE_DATASETS:
        lines, mode = _source_lines(dataset)
        print("Sumber {0}: {1} ({2} baris tersedia)".format(dataset, mode, len(lines)))
        for volume in VOLUMES:
            log_name = _make_scaled_log(dataset, volume, lines)
            for parser in config.PARSERS:
                outdir = os.path.join(config.PARSED_DIR, "_scale", parser)
                os.makedirs(outdir, exist_ok=True)
                try:
                    random.seed(config.SEED)
                    np.random.seed(config.SEED)
                    p = config.make_parser(parser, dataset, SCALE_DIR, outdir)
                    tracemalloc.start()
                    start = time.perf_counter()
                    with _quiet():
                        p.parse(log_name)
                    elapsed = time.perf_counter() - start
                    peak = tracemalloc.get_traced_memory()[1] / (1024 * 1024)
                    tracemalloc.stop()
                    n_tmpl = int(pd.read_csv(os.path.join(outdir, log_name + "_structured.csv"))["EventTemplate"].nunique())
                    rows.append({"parser": parser, "dataset": dataset, "volume": volume,
                                 "parse_time_s": elapsed, "peak_mem_mb": peak,
                                 "throughput": volume / elapsed if elapsed > 0 else float("nan"),
                                 "n_templates": n_tmpl})
                    print("[OK]  {0:7s} {1:6s} {2:>7d} -> {3:.3f}s {4:.1f}MB {5:.0f} l/s".format(
                        parser, dataset, volume, elapsed, peak, volume / elapsed))
                except Exception as e:  # noqa: BLE001
                    tracemalloc.stop()
                    rows.append({"parser": parser, "dataset": dataset, "volume": volume,
                                 "parse_time_s": float("nan"), "peak_mem_mb": float("nan"),
                                 "throughput": float("nan"), "n_templates": -1})
                    print("[ERR] {0:7s} {1:6s} {2:>7d}: {3}".format(parser, dataset, volume, e))

    pd.DataFrame(rows).to_csv(os.path.join(config.RESULTS_DIR, "scalability.csv"),
                              index=False, float_format="%.6f")
    print("Disimpan: scalability.csv")


if __name__ == "__main__":
    run()
