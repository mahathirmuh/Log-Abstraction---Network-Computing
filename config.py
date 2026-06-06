"""Konfigurasi eksperimen: path, daftar parser/dataset, setting per parser,
dan factory pembuat instance parser.

Ground truth memakai dataset loghub_2k_corrected (versi terkoreksi ICSE 2022)
sebagai satu-satunya sumber kebenaran untuk seluruh metrik.
Toolkit `logparser` di-import dari paket PyPI (pip install logparser3).
"""

import os

# Aktifkan patch robustness Logram (menangani baris non-format tanpa crash).
try:
    import logram_patch  # noqa: F401
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))

DATA_DIR = os.path.join(HERE, "data", "loghub_2k_corrected")
RESULTS_DIR = os.path.join(HERE, "results")
FIGURES_DIR = os.path.join(HERE, "figures")
PARSED_DIR = os.path.join(HERE, "parsed")
REPORT_DIR = os.path.join(HERE, "report")
for _d in (RESULTS_DIR, FIGURES_DIR, PARSED_DIR, REPORT_DIR):
    os.makedirs(_d, exist_ok=True)

SEED = 42
N_RUNS = 3

DATASETS = [
    "HDFS", "Hadoop", "Spark", "Zookeeper", "BGL", "HPC", "Thunderbird",
    "Windows", "Linux", "Android", "HealthApp", "Apache", "Proxifier",
    "OpenSSH", "OpenStack", "Mac",
]

PARSERS = ["Drain", "Spell", "IPLoM", "Logram", "Brain"]

PARSER_FAMILY = {
    "Drain": "Tree-based",
    "Brain": "Tree-based",
    "Spell": "Streaming (LCS)",
    "Logram": "N-gram",
    "IPLoM": "Clustering",
}

# Format field log per dataset (identik antar-parser).
LOG_FORMAT = {
    "HDFS": "<Date> <Time> <Pid> <Level> <Component>: <Content>",
    "Hadoop": "<Date> <Time> <Level> \\[<Process>\\] <Component>: <Content>",
    "Spark": "<Date> <Time> <Level> <Component>: <Content>",
    "Zookeeper": "<Date> <Time> - <Level>  \\[<Node>:<Component>@<Id>\\] - <Content>",
    "BGL": "<Label> <Timestamp> <Date> <Node> <Time> <NodeRepeat> <Type> <Component> <Level> <Content>",
    "HPC": "<LogId> <Node> <Component> <State> <Time> <Flag> <Content>",
    "Thunderbird": "<Label> <Timestamp> <Date> <User> <Month> <Day> <Time> <Location> <Component>(\\[<PID>\\])?: <Content>",
    "Windows": "<Date> <Time>, <Level>                  <Component>    <Content>",
    "Linux": "<Month> <Date> <Time> <Level> <Component>(\\[<PID>\\])?: <Content>",
    "Android": "<Date> <Time>  <Pid>  <Tid> <Level> <Component>: <Content>",
    "HealthApp": "<Time>\\|<Component>\\|<Pid>\\|<Content>",
    "Apache": "\\[<Time>\\] \\[<Level>\\] <Content>",
    "Proxifier": "\\[<Time>\\] <Program> - <Content>",
    "OpenSSH": "<Date> <Day> <Time> <Component> sshd\\[<Pid>\\]: <Content>",
    "OpenStack": "<Logrecord> <Date> <Time> <Pid> <Level> <Component> \\[<ADDR>\\] <Content>",
    "Mac": "<Month>  <Date> <Time> <User> <Component>\\[<PID>\\]( \\(<Address>\\))?: <Content>",
}


def dataset_paths(dataset):
    """Kembalikan (indir, log_file, groundtruth_corrected) untuk satu dataset."""
    base = "{0}_2k.log".format(dataset)
    indir = os.path.join(DATA_DIR, dataset)
    groundtruth = os.path.join(indir, base + "_structured_corrected.csv")
    return indir, base, groundtruth


# Hyperparameter per parser per dataset (nilai default dari benchmark resmi logparser).
DRAIN_SETTINGS = {
    "HDFS": {"regex": [r"blk_-?\d+", r"(\d+\.){3}\d+(:\d+)?"], "st": 0.5, "depth": 4},
    "Hadoop": {"regex": [r"(\d+\.){3}\d+"], "st": 0.5, "depth": 4},
    "Spark": {"regex": [r"(\d+\.){3}\d+", r"\b[KGTM]?B\b", r"([\w-]+\.){2,}[\w-]+"], "st": 0.5, "depth": 4},
    "Zookeeper": {"regex": [r"(/|)(\d+\.){3}\d+(:\d+)?"], "st": 0.5, "depth": 4},
    "BGL": {"regex": [r"core\.\d+"], "st": 0.5, "depth": 4},
    "HPC": {"regex": [r"=\d+"], "st": 0.5, "depth": 4},
    "Thunderbird": {"regex": [r"(\d+\.){3}\d+"], "st": 0.5, "depth": 4},
    "Windows": {"regex": [r"0x.*?\s"], "st": 0.7, "depth": 5},
    "Linux": {"regex": [r"(\d+\.){3}\d+", r"\d{2}:\d{2}:\d{2}"], "st": 0.39, "depth": 6},
    "Android": {"regex": [r"(/[\w-]+)+", r"([\w-]+\.){2,}[\w-]+", r"\b(\-?\+?\d+)\b|\b0[Xx][a-fA-F\d]+\b|\b[a-fA-F\d]{4,}\b"], "st": 0.2, "depth": 6},
    "HealthApp": {"regex": [], "st": 0.2, "depth": 4},
    "Apache": {"regex": [r"(\d+\.){3}\d+"], "st": 0.5, "depth": 4},
    "Proxifier": {"regex": [r"<\d+\ssec", r"([\w-]+\.)+[\w-]+(:\d+)?", r"\d{2}:\d{2}(:\d{2})*", r"[KGTM]B"], "st": 0.6, "depth": 3},
    "OpenSSH": {"regex": [r"(\d+\.){3}\d+", r"([\w-]+\.){2,}[\w-]+"], "st": 0.6, "depth": 5},
    "OpenStack": {"regex": [r"((\d+\.){3}\d+,?)+", r"/.+?\s", r"\d+"], "st": 0.5, "depth": 5},
    "Mac": {"regex": [r"([\w-]+\.){2,}[\w-]+"], "st": 0.7, "depth": 6},
}

SPELL_SETTINGS = {
    "HDFS": {"regex": [r"blk_-?\d+", r"(\d+\.){3}\d+(:\d+)?"], "tau": 0.7},
    "Hadoop": {"regex": [r"(\d+\.){3}\d+"], "tau": 0.7},
    "Spark": {"regex": [r"(\d+\.){3}\d+", r"\b[KGTM]?B\b", r"([\w-]+\.){2,}[\w-]+"], "tau": 0.55},
    "Zookeeper": {"regex": [r"(/|)(\d+\.){3}\d+(:\d+)?"], "tau": 0.7},
    "BGL": {"regex": [r"core\.\d+"], "tau": 0.75},
    "HPC": {"regex": [r"=\d+"], "tau": 0.65},
    "Thunderbird": {"regex": [r"(\d+\.){3}\d+"], "tau": 0.5},
    "Windows": {"regex": [r"0x.*?\s"], "tau": 0.7},
    "Linux": {"regex": [r"(\d+\.){3}\d+", r"\d{2}:\d{2}:\d{2}"], "tau": 0.55},
    "Android": {"regex": [r"(/[\w-]+)+", r"([\w-]+\.){2,}[\w-]+", r"\b(\-?\+?\d+)\b|\b0[Xx][a-fA-F\d]+\b|\b[a-fA-F\d]{4,}\b"], "tau": 0.95},
    "HealthApp": {"regex": [], "tau": 0.5},
    "Apache": {"regex": [r"(\d+\.){3}\d+"], "tau": 0.6},
    "Proxifier": {"regex": [r"<\d+\ssec", r"([\w-]+\.)+[\w-]+(:\d+)?", r"\d{2}:\d{2}(:\d{2})*", r"[KGTM]B"], "tau": 0.85},
    "OpenSSH": {"regex": [r"(\d+\.){3}\d+", r"([\w-]+\.){2,}[\w-]+"], "tau": 0.8},
    "OpenStack": {"regex": [r"((\d+\.){3}\d+,?)+", r"/.+?\s", r"\d+"], "tau": 0.9},
    "Mac": {"regex": [r"([\w-]+\.){2,}[\w-]+"], "tau": 0.6},
}

IPLOM_SETTINGS = {
    "HDFS": {"CT": 0.35, "lowerBound": 0.25, "regex": [r"blk_-?\d+", r"(\d+\.){3}\d+(:\d+)?"]},
    "Hadoop": {"CT": 0.4, "lowerBound": 0.2, "regex": [r"(\d+\.){3}\d+"]},
    "Spark": {"CT": 0.35, "lowerBound": 0.3, "regex": [r"(\d+\.){3}\d+", r"\b[KGTM]?B\b", r"([\w-]+\.){2,}[\w-]+"]},
    "Zookeeper": {"CT": 0.4, "lowerBound": 0.7, "regex": [r"(/|)(\d+\.){3}\d+(:\d+)?"]},
    "BGL": {"CT": 0.4, "lowerBound": 0.01, "regex": [r"core\.\d+"]},
    "HPC": {"CT": 0.58, "lowerBound": 0.25, "regex": [r"=\d+"]},
    "Thunderbird": {"CT": 0.3, "lowerBound": 0.2, "regex": [r"(\d+\.){3}\d+"]},
    "Windows": {"CT": 0.3, "lowerBound": 0.25, "regex": [r"0x.*?\s"]},
    "Linux": {"CT": 0.3, "lowerBound": 0.3, "regex": [r"(\d+\.){3}\d+", r"\d{2}:\d{2}:\d{2}"]},
    "Android": {"CT": 0.25, "lowerBound": 0.3, "regex": [r"(/[\w-]+)+", r"([\w-]+\.){2,}[\w-]+", r"\b(\-?\+?\d+)\b|\b0[Xx][a-fA-F\d]+\b|\b[a-fA-F\d]{4,}\b"]},
    "HealthApp": {"CT": 0.25, "lowerBound": 0.3, "regex": []},
    "Apache": {"CT": 0.3, "lowerBound": 0.4, "regex": [r"(\d+\.){3}\d+"]},
    "Proxifier": {"CT": 0.9, "lowerBound": 0.25, "regex": [r"<\d+\ssec", r"([\w-]+\.)+[\w-]+(:\d+)?", r"\d{2}:\d{2}(:\d{2})*", r"[KGTM]B"]},
    "OpenSSH": {"CT": 0.78, "lowerBound": 0.25, "regex": [r"(\d+\.){3}\d+", r"([\w-]+\.){2,}[\w-]+"]},
    "OpenStack": {"CT": 0.9, "lowerBound": 0.25, "regex": [r"((\d+\.){3}\d+,?)+", r"/.+?\s", r"\d+"]},
    "Mac": {"CT": 0.3, "lowerBound": 0.25, "regex": [r"([\w-]+\.){2,}[\w-]+"]},
}

LOGRAM_SETTINGS = {
    "HDFS": {"regex": [r"blk_(|-)[0-9]+", r"(/|)([0-9]+\.){3}[0-9]+(:[0-9]+|)(:|)", r"(?<=[^A-Za-z0-9])(\-?\+?\d+)(?=[^A-Za-z0-9])|[0-9]+$"], "doubleThreshold": 15, "triThreshold": 10},
    "Hadoop": {"regex": [r"(\d+\.){3}\d+"], "doubleThreshold": 9, "triThreshold": 10},
    "Spark": {"regex": [r"(\d+\.){3}\d+", r"\b[KGTM]?B\b", r"([\w-]+\.){2,}[\w-]+"], "doubleThreshold": 15, "triThreshold": 10},
    "Zookeeper": {"regex": [r"(/|)(\d+\.){3}\d+(:\d+)?"], "doubleThreshold": 15, "triThreshold": 10},
    "BGL": {"regex": [r"core\.\d+"], "doubleThreshold": 92, "triThreshold": 4},
    "HPC": {"regex": [r"=\d+"], "doubleThreshold": 15, "triThreshold": 10},
    "Thunderbird": {"regex": [r"(\d+\.){3}\d+"], "doubleThreshold": 35, "triThreshold": 32},
    "Windows": {"regex": [r"0x.*?\s"], "doubleThreshold": 15, "triThreshold": 10},
    "Linux": {"regex": [r"(\d+\.){3}\d+", r"\d{2}:\d{2}:\d{2}"], "doubleThreshold": 120, "triThreshold": 100},
    "Android": {"regex": [r"(/[\w-]+)+", r"([\w-]+\.){2,}[\w-]+", r"\b(\-?\+?\d+)\b|\b0[Xx][a-fA-F\d]+\b|\b[a-fA-F\d]{4,}\b"], "doubleThreshold": 15, "triThreshold": 10},
    "HealthApp": {"regex": [], "doubleThreshold": 15, "triThreshold": 10},
    "Apache": {"regex": [r"(\d+\.){3}\d+"], "doubleThreshold": 15, "triThreshold": 10},
    "Proxifier": {"regex": [r"<\d+\ssec", r"([\w-]+\.)+[\w-]+(:\d+)?", r"\d{2}:\d{2}(:\d{2})*", r"[KGTM]B"], "doubleThreshold": 500, "triThreshold": 470},
    "OpenSSH": {"regex": [r"(\d+\.){3}\d+", r"([\w-]+\.){2,}[\w-]+"], "doubleThreshold": 88, "triThreshold": 81},
    "OpenStack": {"regex": [r"((\d+\.){3}\d+,?)+", r"/.+?\s", r"\d+"], "doubleThreshold": 30, "triThreshold": 25},
    "Mac": {"regex": [r"([\w-]+\.){2,}[\w-]+"], "doubleThreshold": 2, "triThreshold": 2},
}

# Brain memakai parameter integer `threshold` (bukan "tau") dan argumen `delimeter`.
BRAIN_SETTINGS = {
    "HDFS": {"regex": [r"blk_-?\d+", r"(\d+\.){3}\d+(:\d+)?"], "delimiter": [""], "threshold": 2},
    "Hadoop": {"regex": [r"(\d+\.){3}\d+"], "delimiter": [], "threshold": 6},
    "Spark": {"regex": [r"(\d+\.){3}\d+", r"\b[KGTM]?B\b", r"([\w-]+\.){2,}[\w-]+"], "delimiter": [], "threshold": 4},
    "Zookeeper": {"regex": [r"(/|)(\d+\.){3}\d+(:\d+)?"], "delimiter": [], "threshold": 3},
    "BGL": {"regex": [r"core\.\d+"], "delimiter": [], "threshold": 6},
    "HPC": {"regex": [], "delimiter": [], "threshold": 5},
    "Thunderbird": {"regex": [r"(\d+\.){3}\d+"], "delimiter": [], "threshold": 3},
    "Windows": {"regex": [r"0x.*?\s"], "delimiter": [], "threshold": 3},
    "Linux": {"regex": [r"(\d+\.){3}\d+", r"\d{2}:\d{2}:\d{2}", r"J([a-z]{2})"], "delimiter": [r""], "threshold": 4},
    "Android": {"regex": [r"(/[\w-]+)+", r"([\w-]+\.){2,}[\w-]+", r"\b(\-?\+?\d+)\b|\b0[Xx][a-fA-F\d]+\b|\b[a-fA-F\d]{4,}\b"], "delimiter": [r""], "threshold": 5},
    "HealthApp": {"regex": [], "delimiter": [r""], "threshold": 4},
    "Apache": {"regex": [r"(\d+\.){3}\d+"], "delimiter": [], "threshold": 4},
    "Proxifier": {"regex": [r"<\d+\ssec", r"([\w-]+\.)+[\w-]+(:\d+)?", r"\d{2}:\d{2}(:\d{2})*", r"[KGTM]B"], "delimiter": [r"\(.*?\)"], "threshold": 3},
    "OpenSSH": {"regex": [r"(\d+\.){3}\d+", r"([\w-]+\.){2,}[\w-]+"], "delimiter": [], "threshold": 6},
    "OpenStack": {"regex": [r"((\d+\.){3}\d+,?)+", r"/.+?\s ", r"\d+"], "delimiter": [], "threshold": 5},
    "Mac": {"regex": [r"([\w-]+\.){2,}[\w-]+"], "delimiter": [], "threshold": 5},
}

SETTINGS = {
    "Drain": DRAIN_SETTINGS,
    "Spell": SPELL_SETTINGS,
    "IPLoM": IPLOM_SETTINGS,
    "Logram": LOGRAM_SETTINGS,
    "Brain": BRAIN_SETTINGS,
}


def make_parser(parser, dataset, indir, outdir, overrides=None):
    """Buat instance LogParser sesuai parser & dataset.

    overrides: dict opsional untuk menimpa hyperparameter (dipakai saat sweep),
    mis. {"depth": 3, "st": 0.4} untuk Drain.
    """
    s = dict(SETTINGS[parser][dataset])
    if overrides:
        s.update(overrides)
    log_format = LOG_FORMAT[dataset]

    if parser == "Drain":
        from logparser.Drain import LogParser
        return LogParser(log_format=log_format, indir=indir, outdir=outdir,
                         rex=s["regex"], depth=s["depth"], st=s["st"])
    if parser == "Spell":
        from logparser.Spell import LogParser
        return LogParser(log_format=log_format, indir=indir, outdir=outdir,
                         rex=s["regex"], tau=s["tau"])
    if parser == "IPLoM":
        from logparser.IPLoM import LogParser
        return LogParser(log_format=log_format, indir=indir, outdir=outdir,
                         CT=s["CT"], lowerBound=s["lowerBound"], rex=s["regex"])
    if parser == "Logram":
        from logparser.Logram import LogParser
        return LogParser(log_format=log_format, indir=indir, outdir=outdir,
                         rex=s["regex"], doubleThreshold=s["doubleThreshold"],
                         triThreshold=s["triThreshold"])
    if parser == "Brain":
        from logparser import Brain
        return Brain.LogParser(log_format=log_format, indir=indir, outdir=outdir,
                               rex=s["regex"], delimeter=s["delimiter"],
                               threshold=s["threshold"], logname=dataset)
    raise ValueError("Parser tak dikenal: {}".format(parser))
