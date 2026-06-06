"""Agregasi results_long.csv menjadi tabel-tabel ringkas.

Menghasilkan tabel GA/PA/FGA (parser x dataset), tabel performa komputasi,
tabel hyperparameter, ranking parser, dan ringkasan downstream. Versi CSV dan
markdown (results/tables.md) untuk laporan.
"""

import os
import numpy as np
import pandas as pd

import config

R = config.RESULTS_DIR


def _to_md(df, floatfmt="{:.4f}"):
    cols = [str(c) for c in df.columns]
    lines = ["| " + " | ".join(cols) + " |",
             "| " + " | ".join("---" for _ in cols) + " |"]
    for _, row in df.iterrows():
        cells = []
        for v in row:
            if isinstance(v, (float, np.floating)):
                cells.append(floatfmt.format(v) if pd.notna(v) else "-")
            elif isinstance(v, (int, np.integer)):
                cells.append(str(int(v)))
            else:
                cells.append(str(v))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def _summarize(df):
    s = df.groupby(["parser", "dataset"]).agg(
        GA=("GA", "mean"), PA=("PA", "mean"), FGA=("FGA", "mean"), F1=("F1", "mean"),
        parse_time_s=("parse_time_s", "mean"), peak_mem_mb=("peak_mem_mb", "mean"),
        throughput=("throughput", "mean"),
        n_templates=("n_templates", "mean"), n_templates_std=("n_templates", "std"),
        gt_templates=("gt_templates", "first"),
        over_rate=("over_rate", "mean"), under_rate=("under_rate", "mean"),
    ).reset_index()
    s["cv_templates"] = (s["n_templates_std"] / s["n_templates"]).fillna(0.0)
    return s


def _metric_table(summary, metric):
    piv = summary.pivot(index="dataset", columns="parser", values=metric)
    piv = piv.reindex(index=config.DATASETS, columns=config.PARSERS)
    piv.loc["Rata-rata"] = piv.mean(axis=0)
    return piv.reset_index().rename(columns={"dataset": "Dataset", "index": "Dataset"})


def run():
    df = pd.read_csv(os.path.join(R, "results_long.csv"))
    summary = _summarize(df)
    summary.to_csv(os.path.join(R, "summary.csv"), index=False, float_format="%.6f")

    md = ["# Tabel Hasil Benchmark (ground truth: loghub_2k_corrected)\n"]

    for metric, title in [("GA", "Group Accuracy (GA)"),
                          ("PA", "Parsing Accuracy (PA)"),
                          ("FGA", "Full-Group Accuracy (FGA)")]:
        t = _metric_table(summary, metric)
        t.to_csv(os.path.join(R, "table_{0}.csv".format(metric)), index=False, float_format="%.4f")
        md += ["\n## Tabel {0}\n".format(title), _to_md(t)]

    rank = summary.groupby("parser").agg(
        GA=("GA", "mean"), PA=("PA", "mean"), FGA=("FGA", "mean"),
        parse_time_s=("parse_time_s", "mean"), throughput=("throughput", "mean"),
        peak_mem_mb=("peak_mem_mb", "mean"),
    ).reindex(config.PARSERS)
    rank["family"] = [config.PARSER_FAMILY[p] for p in rank.index]
    rank = rank.sort_values("GA", ascending=False).reset_index().rename(columns={"parser": "Parser"})
    rank.to_csv(os.path.join(R, "table_ranking.csv"), index=False, float_format="%.4f")
    md += ["\n## Ranking Parser (rata-rata 16 dataset)\n", _to_md(rank)]

    def val(parser, dataset, col):
        r = summary[(summary.parser == parser) & (summary.dataset == dataset)]
        return float(r[col].iloc[0]) if len(r) else float("nan")

    def avg(parser, col):
        r = summary[summary.parser == parser]
        return float(r[col].mean()) if len(r) else float("nan")

    metrics_def = [
        ("Parsing Time - HDFS (s)", lambda p: val(p, "HDFS", "parse_time_s")),
        ("Parsing Time - Linux (s)", lambda p: val(p, "Linux", "parse_time_s")),
        ("Parsing Time - Hadoop (s)", lambda p: val(p, "Hadoop", "parse_time_s")),
        ("Peak Memory - HDFS (MB)", lambda p: val(p, "HDFS", "peak_mem_mb")),
        ("Peak Memory - Linux (MB)", lambda p: val(p, "Linux", "peak_mem_mb")),
        ("Throughput rata-rata (baris/dtk)", lambda p: avg(p, "throughput")),
        ("Jumlah Template - HDFS", lambda p: val(p, "HDFS", "n_templates")),
        ("Jumlah Template - Linux", lambda p: val(p, "Linux", "n_templates")),
        ("Over-abstraction Rate (%)", lambda p: avg(p, "over_rate")),
        ("Under-abstraction Rate (%)", lambda p: avg(p, "under_rate")),
        ("Template Stability CV", lambda p: avg(p, "cv_templates")),
    ]
    comp = pd.DataFrame([dict({"Metrik": name}, **{p: fn(p) for p in config.PARSERS})
                         for name, fn in metrics_def])
    comp.to_csv(os.path.join(R, "table_computation.csv"), index=False, float_format="%.4f")
    md += ["\n## Tabel Performa Komputasi\n", _to_md(comp, floatfmt="{:.3f}")]

    drain_path = os.path.join(R, "hyperparam_drain.csv")
    if os.path.exists(drain_path):
        hd = pd.read_csv(drain_path)
        for ds in hd["dataset"].unique():
            piv = hd[hd.dataset == ds].pivot(index="depth", columns="st", values="GA").reset_index()
            piv.columns = ["depth\\st"] + ["st={0}".format(c) for c in piv.columns[1:]]
            piv.to_csv(os.path.join(R, "table_hyperparam_drain_{0}.csv".format(ds)), index=False, float_format="%.4f")
            md += ["\n## Drain depth x st (GA) - {0}\n".format(ds), _to_md(piv)]

    brain_path = os.path.join(R, "hyperparam_brain.csv")
    if os.path.exists(brain_path):
        hb = pd.read_csv(brain_path)
        piv = hb.pivot(index="dataset", columns="threshold", values="GA").reset_index()
        piv.columns = ["Dataset"] + ["threshold={0}".format(c) for c in piv.columns[1:]]
        piv.to_csv(os.path.join(R, "table_hyperparam_brain.csv"), index=False, float_format="%.4f")
        md += ["\n## Brain threshold (GA)\n", _to_md(piv)]

    down_path = os.path.join(R, "downstream.csv")
    if os.path.exists(down_path):
        dd = pd.read_csv(down_path)
        agg = dd.groupby("parser").agg(
            anomaly_f1=("f1", "mean"), precision=("precision", "mean"), recall=("recall", "mean"),
            n_anomaly_parser=("n_anomaly_parser", "mean"), n_anomaly_gt=("n_anomaly_gt", "mean"),
        ).reindex(config.PARSERS).reset_index().rename(columns={"parser": "Parser"})
        agg.to_csv(os.path.join(R, "table_downstream.csv"), index=False, float_format="%.4f")
        md += ["\n## Downstream Anomaly Detection (rata-rata 16 dataset)\n", _to_md(agg, floatfmt="{:.3f}")]

    with open(os.path.join(R, "tables.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("Disimpan tabel ke", R)
    print(rank[["Parser", "GA", "PA", "FGA", "parse_time_s"]].to_string(index=False))


if __name__ == "__main__":
    run()
