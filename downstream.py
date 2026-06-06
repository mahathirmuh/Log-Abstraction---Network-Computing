"""Downstream use-case: anomaly detection berbasis frekuensi.

Pesan yang template-nya langka (frekuensi <= RARE_THRESHOLD dari 2.000 baris)
ditandai sebagai kandidat anomali. Ground truth memberi himpunan anomali ideal;
tiap parser dinilai precision/recall/F1 terhadap himpunan tersebut. Parser yang
memfragmentasi template akan meng-inflasi anomali palsu (presisi turun).
Membutuhkan output parsing dari benchmark.py (parsed/<parser>/).
Output: results/downstream.csv.
"""

import os
import pandas as pd

import config

RARE_THRESHOLD = 5


def _rare_lineids(df):
    freq = df.groupby("EventId")["LineId"].transform("size")
    return set(df.loc[freq <= RARE_THRESHOLD, "LineId"].tolist())


def _prf(predicted, truth):
    if not predicted:
        precision = 1.0 if not truth else 0.0
    else:
        precision = len(predicted & truth) / len(predicted)
    recall = 1.0 if not truth else len(predicted & truth) / len(truth)
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return precision, recall, f1


def run():
    rows = []
    for dataset in config.DATASETS:
        _, log_file, groundtruth = config.dataset_paths(dataset)
        gt = pd.read_csv(groundtruth)
        gt = gt[~gt["EventId"].isnull()]
        gt_anomaly = _rare_lineids(gt)

        for parser in config.PARSERS:
            parsed_path = os.path.join(config.PARSED_DIR, parser, log_file + "_structured.csv")
            if not os.path.exists(parsed_path):
                print("[skip] {0} x {1}: output parser belum ada".format(parser, dataset))
                continue
            parsed_anomaly = _rare_lineids(pd.read_csv(parsed_path))
            precision, recall, f1 = _prf(parsed_anomaly, gt_anomaly)
            rows.append({"dataset": dataset, "parser": parser,
                         "n_anomaly_gt": len(gt_anomaly), "n_anomaly_parser": len(parsed_anomaly),
                         "precision": precision, "recall": recall, "f1": f1})
            print("[OK] {0:7s} {1:10s} gt={2:4d} parser={3:4d} P={4:.3f} R={5:.3f} F1={6:.3f}".format(
                parser, dataset, len(gt_anomaly), len(parsed_anomaly), precision, recall, f1))

    pd.DataFrame(rows).to_csv(os.path.join(config.RESULTS_DIR, "downstream.csv"),
                              index=False, float_format="%.6f")
    print("Disimpan: downstream.csv")


if __name__ == "__main__":
    run()
