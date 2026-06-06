"""Benchmark utama: setiap parser x dataset dijalankan N_RUNS kali.

Mengukur akurasi (GA/PA/FGA) dan kualitas template, serta parsing time
(perf_counter) dan peak memory (tracemalloc). Pengukuran waktu dan memori
dipisah agar overhead profiler tidak membebani angka waktu.
Output: results/results_long.csv (satu baris per run).
"""

import os
import time
import random
import tracemalloc
import contextlib
import traceback

import numpy as np
import pandas as pd

import config
import metrics


@contextlib.contextmanager
def _quiet():
    with open(os.devnull, "w") as devnull, contextlib.redirect_stdout(devnull):
        yield


def _count_lines(path):
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return sum(1 for _ in f)


def run_one(parser, dataset):
    indir, log_file, groundtruth = config.dataset_paths(dataset)
    outdir = os.path.join(config.PARSED_DIR, parser)
    os.makedirs(outdir, exist_ok=True)
    n_lines = _count_lines(os.path.join(indir, log_file))
    out_csv = os.path.join(outdir, log_file + "_structured.csv")

    times, template_counts = [], []
    for _ in range(config.N_RUNS):
        random.seed(config.SEED)
        np.random.seed(config.SEED)
        p = config.make_parser(parser, dataset, indir, outdir)
        start = time.perf_counter()
        with _quiet():
            p.parse(log_file)
        times.append(time.perf_counter() - start)
        template_counts.append(int(pd.read_csv(out_csv)["EventTemplate"].nunique()))

    # Pengukuran memori dilakukan pada run terpisah.
    random.seed(config.SEED)
    np.random.seed(config.SEED)
    p = config.make_parser(parser, dataset, indir, outdir)
    tracemalloc.start()
    with _quiet():
        p.parse(log_file)
    peak_mem = tracemalloc.get_traced_memory()[1] / (1024 * 1024)
    tracemalloc.stop()

    with _quiet():
        m = metrics.evaluate_all(groundtruth, out_csv)

    rows = []
    for i, t in enumerate(times, start=1):
        rows.append({
            "parser": parser, "dataset": dataset, "run": i,
            "parse_time_s": t, "peak_mem_mb": peak_mem,
            "throughput": n_lines / t if t > 0 else float("nan"),
            "n_templates": template_counts[i - 1], "gt_templates": m["gt_templates"],
            "GA": m["GA"], "PA": m["PA"], "FGA": m["FGA"],
            "PTA": m["PTA"], "RTA": m["RTA"], "F1": m["F1"],
            "over_rate": m["over_rate"], "under_rate": m["under_rate"],
        })
    return rows


def run():
    all_rows, failures = [], []
    for parser in config.PARSERS:
        for dataset in config.DATASETS:
            label = "{0:7s} x {1}".format(parser, dataset)
            try:
                rows = run_one(parser, dataset)
                all_rows.extend(rows)
                m = rows[0]
                print("[OK]  {0:22s} GA={1:.4f} PA={2:.4f} FGA={3:.4f} "
                      "time={4:.3f}s mem={5:.1f}MB tmpl={6}/{7}".format(
                          label, m["GA"], m["PA"], m["FGA"],
                          float(np.mean([r["parse_time_s"] for r in rows])),
                          m["peak_mem_mb"], m["n_templates"], m["gt_templates"]))
            except Exception as e:  # noqa: BLE001
                failures.append((parser, dataset, str(e)))
                print("[ERR] {0:22s} {1}".format(label, e))
                traceback.print_exc()

    df = pd.DataFrame(all_rows)
    out = os.path.join(config.RESULTS_DIR, "results_long.csv")
    df.to_csv(out, index=False, float_format="%.6f")
    print("\nDisimpan: {0} ({1} baris)".format(out, len(df)))
    if failures:
        print("Gagal: {0}".format(failures))


if __name__ == "__main__":
    run()
