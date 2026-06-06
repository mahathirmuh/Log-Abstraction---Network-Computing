"""Visualisasi hasil benchmark. Membaca CSV di results/ dan menulis PNG ke
figures/. Setiap chart dibungkus try/except agar satu input yang hilang tidak
menggagalkan chart lainnya.
"""

import os
import warnings
import numpy as np
import pandas as pd

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

import config

warnings.filterwarnings("ignore")
sns.set_theme(style="whitegrid")
R, F = config.RESULTS_DIR, config.FIGURES_DIR


def _save(fig, name):
    fig.savefig(os.path.join(F, name), dpi=130, bbox_inches="tight")
    plt.close(fig)
    print("  figur:", name)


def _minmax(x):
    x = np.asarray(x, dtype=float)
    lo, hi = np.nanmin(x), np.nanmax(x)
    return np.ones_like(x) if hi - lo < 1e-12 else (x - lo) / (hi - lo)


def heatmaps(summary):
    for metric, cmap in [("GA", "YlGnBu"), ("PA", "YlOrRd"), ("FGA", "BuPu")]:
        piv = summary.pivot(index="dataset", columns="parser", values=metric)
        piv = piv.reindex(index=config.DATASETS, columns=config.PARSERS)
        fig, ax = plt.subplots(figsize=(7, 8))
        sns.heatmap(piv, annot=True, fmt=".3f", cmap=cmap, vmin=0, vmax=1,
                    cbar_kws={"label": metric}, ax=ax)
        ax.set_title("Heatmap {0} (parser x dataset)".format(metric))
        ax.set_xlabel("Parser"); ax.set_ylabel("Dataset")
        _save(fig, "heatmap_{0}.png".format(metric))


def bar_ranking(summary):
    g = summary.groupby("parser")["GA"].agg(["mean", "std"]).reindex(config.PARSERS).sort_values("mean", ascending=False)
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.bar(g.index, g["mean"], yerr=g["std"], capsize=5, color=sns.color_palette("viridis", len(g)))
    ax.set_ylim(0, 1.05); ax.set_ylabel("Rata-rata GA (16 dataset)")
    ax.set_title("Ranking Parser berdasarkan rata-rata GA (error bar = std antar-dataset)")
    for i, v in enumerate(g["mean"]):
        ax.text(i, v + 0.02, "{0:.3f}".format(v), ha="center", fontsize=9)
    _save(fig, "bar_ranking_GA.png")


def scatter_pareto(summary):
    g = summary.groupby("parser").agg(GA=("GA", "mean"), t=("parse_time_s", "mean")).reindex(config.PARSERS)
    fig, ax = plt.subplots(figsize=(7, 5))
    for p in g.index:
        ax.scatter(g.loc[p, "t"], g.loc[p, "GA"], s=120)
        ax.annotate(p, (g.loc[p, "t"], g.loc[p, "GA"]), xytext=(6, 4), textcoords="offset points")
    ax.set_xscale("log"); ax.set_xlabel("Rata-rata Parsing Time (s, log scale)")
    ax.set_ylabel("Rata-rata GA"); ax.set_title("Trade-off Akurasi vs Kecepatan (kiri-atas terbaik)")
    pts = g.reset_index().sort_values("t")
    pareto, best = [], -1
    for _, r in pts.iterrows():
        if r["GA"] > best:
            pareto.append((r["t"], r["GA"])); best = r["GA"]
    if pareto:
        px, py = zip(*pareto)
        ax.plot(px, py, "r--", alpha=0.6, label="Pareto front"); ax.legend()
    _save(fig, "scatter_pareto.png")


def radar(summary):
    g = summary.groupby("parser").agg(
        GA=("GA", "mean"), PA=("PA", "mean"), t=("parse_time_s", "mean"),
        mem=("peak_mem_mb", "mean"), over=("over_rate", "mean"), under=("under_rate", "mean"),
    ).reindex(config.PARSERS)
    data = pd.DataFrame(index=g.index)
    data["GA"], data["PA"] = g["GA"], g["PA"]
    data["Speed"] = _minmax(1.0 / g["t"])
    data["MemEff"] = _minmax(1.0 / g["mem"])
    data["TmplQuality"] = 1.0 - (g["over"] + g["under"]) / 200.0
    labels = list(data.columns)
    angles = np.linspace(0, 2 * np.pi, len(labels), endpoint=False).tolist()
    angles += angles[:1]
    fig, ax = plt.subplots(figsize=(7, 7), subplot_kw=dict(polar=True))
    for p in data.index:
        vals = data.loc[p].tolist(); vals += vals[:1]
        ax.plot(angles, vals, label=p); ax.fill(angles, vals, alpha=0.08)
    ax.set_xticks(angles[:-1]); ax.set_xticklabels(labels)
    ax.set_ylim(0, 1); ax.set_title("Radar Multi-Metrik 5 Parser")
    ax.legend(loc="upper right", bbox_to_anchor=(1.3, 1.1))
    _save(fig, "radar_multimetric.png")


def boxplot_family(summary):
    s = summary.copy()
    s["family"] = s["parser"].map(config.PARSER_FAMILY)
    fig, ax = plt.subplots(figsize=(7, 4.5))
    sns.boxplot(data=s, x="family", y="GA", ax=ax)
    sns.stripplot(data=s, x="family", y="GA", color="black", size=3, alpha=0.5, ax=ax)
    ax.set_title("Distribusi GA per Family Parser"); ax.set_xlabel("Family"); ax.set_ylabel("GA")
    plt.setp(ax.get_xticklabels(), rotation=15)
    _save(fig, "boxplot_family.png")


def template_quality(summary):
    g = summary.groupby("parser").agg(parsed=("n_templates", "mean"), gt=("gt_templates", "mean")).reindex(config.PARSERS)
    x = np.arange(len(g)); w = 0.38
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.bar(x - w / 2, g["parsed"], w, label="Template parser (rata-rata)")
    ax.bar(x + w / 2, g["gt"], w, label="Template ground truth (rata-rata)")
    ax.set_xticks(x); ax.set_xticklabels(g.index); ax.set_ylabel("Jumlah template (rata-rata)")
    ax.set_title("Kualitas Template: jumlah parser vs ground truth"); ax.legend()
    _save(fig, "template_quality.png")


def hyperparam_heatmaps():
    drain_path = os.path.join(R, "hyperparam_drain.csv")
    if os.path.exists(drain_path):
        hd = pd.read_csv(drain_path)
        dsets = list(hd["dataset"].unique())
        fig, axes = plt.subplots(1, len(dsets), figsize=(5 * len(dsets), 4))
        axes = np.atleast_1d(axes)
        for ax, ds in zip(axes, dsets):
            piv = hd[hd.dataset == ds].pivot(index="depth", columns="st", values="GA")
            sns.heatmap(piv, annot=True, fmt=".3f", cmap="viridis", ax=ax, cbar_kws={"label": "GA"})
            ax.set_title("Drain depth x st - {0}".format(ds))
        fig.suptitle("Hyperparameter Sensitivity Drain (GA)")
        _save(fig, "hyperparam_drain.png")

    brain_path = os.path.join(R, "hyperparam_brain.csv")
    if os.path.exists(brain_path):
        piv = pd.read_csv(brain_path).pivot(index="dataset", columns="threshold", values="GA")
        fig, ax = plt.subplots(figsize=(6, 4))
        sns.heatmap(piv, annot=True, fmt=".3f", cmap="magma", ax=ax, cbar_kws={"label": "GA"})
        ax.set_title("Brain threshold sensitivity (GA)")
        ax.set_xlabel("threshold"); ax.set_ylabel("Dataset")
        _save(fig, "hyperparam_brain.png")


def scalability():
    path = os.path.join(R, "scalability.csv")
    if not os.path.exists(path):
        return
    df = pd.read_csv(path)
    dsets = list(df["dataset"].unique())
    fig, axes = plt.subplots(1, len(dsets), figsize=(6 * len(dsets), 4.5), sharey=True)
    axes = np.atleast_1d(axes)
    for ax, ds in zip(axes, dsets):
        sub = df[df.dataset == ds]
        for p in config.PARSERS:
            d = sub[sub.parser == p].sort_values("volume")
            if len(d):
                ax.plot(d["volume"], d["parse_time_s"], marker="o", label=p)
        ax.set_xscale("log"); ax.set_yscale("log")
        ax.set_xlabel("Volume (baris, log)"); ax.set_ylabel("Parsing Time (s, log)")
        ax.set_title("Skalabilitas - {0}".format(ds)); ax.legend()
    fig.suptitle("Skalabilitas: Parsing Time vs Volume (data nyata; Logram dipatch - sangat lambat di Linux skala besar)")
    _save(fig, "scalability.png")


def downstream():
    path = os.path.join(R, "downstream.csv")
    if not os.path.exists(path):
        return
    dd = pd.read_csv(path)
    g = dd.groupby("parser").agg(f1=("f1", "mean"), parser_anom=("n_anomaly_parser", "mean"),
                                 gt_anom=("n_anomaly_gt", "mean")).reindex(config.PARSERS)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.5))
    ax1.bar(g.index, g["f1"], color=sns.color_palette("crest", len(g)))
    ax1.set_ylim(0, 1.05); ax1.set_ylabel("F1 deteksi anomali vs GT (rata-rata)")
    ax1.set_title("Kualitas Anomaly Detection per Parser")
    for i, v in enumerate(g["f1"]):
        ax1.text(i, v + 0.02, "{0:.2f}".format(v), ha="center", fontsize=9)
    x = np.arange(len(g)); w = 0.38
    ax2.bar(x - w / 2, g["parser_anom"], w, label="anomali oleh parser")
    ax2.bar(x + w / 2, g["gt_anom"], w, label="anomali ground truth")
    ax2.set_xticks(x); ax2.set_xticklabels(g.index); ax2.set_ylabel("Jumlah anomali (rata-rata)")
    ax2.set_title("Inflasi anomali akibat fragmentasi template"); ax2.legend()
    _save(fig, "downstream_impact.png")


def cd_diagram(summary):
    piv = summary.pivot(index="dataset", columns="parser", values="GA").reindex(columns=config.PARSERS).dropna()
    if piv.shape[0] < 2 or piv.shape[1] < 3:
        return
    from scipy.stats import friedmanchisquare
    stat, pval = friedmanchisquare(*[piv[c].values for c in piv.columns])
    ranks = piv.rank(axis=1, ascending=False).mean(axis=0)
    print("  Friedman: chi2={0:.3f}, p={1:.4g}".format(stat, pval))
    try:
        import scikit_posthocs as sp
        nem = sp.posthoc_nemenyi_friedman(piv.values)
        nem.index, nem.columns = piv.columns, piv.columns
        fig, ax = plt.subplots(figsize=(8, 2.6))
        sp.critical_difference_diagram(ranks, nem, ax=ax)
        ax.set_title("Critical Difference Diagram (Friedman p={0:.3g}, Nemenyi)".format(pval))
        _save(fig, "cd_diagram.png")
    except Exception as e:  # noqa: BLE001
        print("  [CD fallback]", e)
        fig, ax = plt.subplots(figsize=(7, 4))
        rs = ranks.sort_values()
        ax.barh(rs.index, rs.values, color=sns.color_palette("flare", len(rs)))
        ax.set_xlabel("Average rank (kecil = lebih baik)")
        ax.set_title("Average Rank GA (Friedman p={0:.3g})".format(pval))
        _save(fig, "cd_diagram.png")


def run():
    summary = pd.read_csv(os.path.join(R, "summary.csv"))
    for fn in (heatmaps, bar_ranking, scatter_pareto, radar, boxplot_family, template_quality, cd_diagram):
        try:
            fn(summary)
        except Exception as e:  # noqa: BLE001
            print("  [ERR]", fn.__name__, e)
    for fn in (hyperparam_heatmaps, scalability, downstream):
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            print("  [ERR]", fn.__name__, e)
    print("Figur tersimpan di", F)


if __name__ == "__main__":
    run()
