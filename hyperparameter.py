"""Analisis sensitivitas hyperparameter.

  Drain : grid depth {2,3,4,5} x st {0.3,0.4,0.5,0.6,0.7}.
  Brain : sweep threshold {2,3,4,5,6} (parameter integer Brain, bukan "tau").
Dataset uji: HDFS, Linux, OpenSSH. Metrik utama: GA.
Output: results/hyperparam_drain.csv, results/hyperparam_brain.csv.
"""

import os
import contextlib
import pandas as pd

import config
import metrics

HP_DATASETS = ["HDFS", "Linux", "OpenSSH"]
DRAIN_DEPTHS = [2, 3, 4, 5]
DRAIN_STS = [0.3, 0.4, 0.5, 0.6, 0.7]
BRAIN_THRESHOLDS = [2, 3, 4, 5, 6]


@contextlib.contextmanager
def _quiet():
    with open(os.devnull, "w") as devnull, contextlib.redirect_stdout(devnull):
        yield


def _eval(parser, dataset, overrides):
    indir, log_file, groundtruth = config.dataset_paths(dataset)
    outdir = os.path.join(config.PARSED_DIR, "_hp", parser)
    os.makedirs(outdir, exist_ok=True)
    p = config.make_parser(parser, dataset, indir, outdir, overrides=overrides)
    with _quiet():
        p.parse(log_file)
        return metrics.evaluate_all(groundtruth, os.path.join(outdir, log_file + "_structured.csv"))


def run():
    drain_rows = []
    for ds in HP_DATASETS:
        for depth in DRAIN_DEPTHS:
            for st in DRAIN_STS:
                m = _eval("Drain", ds, {"depth": depth, "st": st})
                drain_rows.append({"dataset": ds, "depth": depth, "st": st,
                                   "GA": m["GA"], "PA": m["PA"], "FGA": m["FGA"],
                                   "n_templates": m["n_templates"], "gt_templates": m["gt_templates"]})
                print("[Drain] {0:8s} depth={1} st={2} -> GA={3:.4f}".format(ds, depth, st, m["GA"]))
    pd.DataFrame(drain_rows).to_csv(os.path.join(config.RESULTS_DIR, "hyperparam_drain.csv"),
                                    index=False, float_format="%.6f")

    brain_rows = []
    for ds in HP_DATASETS:
        for th in BRAIN_THRESHOLDS:
            m = _eval("Brain", ds, {"threshold": th})
            brain_rows.append({"dataset": ds, "threshold": th,
                               "GA": m["GA"], "PA": m["PA"], "FGA": m["FGA"],
                               "n_templates": m["n_templates"], "gt_templates": m["gt_templates"]})
            print("[Brain] {0:8s} threshold={1} -> GA={2:.4f}".format(ds, th, m["GA"]))
    pd.DataFrame(brain_rows).to_csv(os.path.join(config.RESULTS_DIR, "hyperparam_brain.csv"),
                                    index=False, float_format="%.6f")
    print("Disimpan: hyperparam_drain.csv, hyperparam_brain.csv")


if __name__ == "__main__":
    run()
