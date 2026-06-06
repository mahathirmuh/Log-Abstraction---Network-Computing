"""Metrik akurasi dan kualitas template.

  GA  (Group Accuracy)      : proporsi pesan yang dikelompokkan ke template benar.
  PA  (Parsing Accuracy)    : proporsi pesan yang string template-nya identik
                              dengan ground truth (message-level template equality).
  FGA (Full-Group Accuracy) : F1 di level template; sebuah template benar bila
                              himpunan pesan anggotanya identik dengan satu GT template.
  + jumlah template, over-abstraction rate, under-abstraction rate.

GA & F1 memakai evaluator resmi logparser; PA, FGA, dan statistik template
dihitung di sini. Ground truth = loghub_2k_corrected.
"""

import re
import pandas as pd

from logparser.utils import evaluator as _official


def _normalize(template):
    return re.sub(r"\s+", " ", str(template)).strip()


def _wildcard_ratio(template):
    toks = str(template).split()
    if not toks:
        return 0.0
    return sum(1 for t in toks if "<*>" in t) / len(toks)


def group_accuracy(gt_eventid, parsed_eventid):
    _, _, f1, ga = _official.get_accuracy(gt_eventid, parsed_eventid)
    return ga, f1


def parsing_accuracy(parsed_templates, gt_templates):
    p = parsed_templates.map(_normalize).reset_index(drop=True)
    g = gt_templates.map(_normalize).reset_index(drop=True)
    return float((p == g).mean())


def full_group_accuracy(gt_eventid, parsed_eventid):
    """F1 template-level berdasarkan kecocokan himpunan anggota tiap template."""
    gt_groups = gt_eventid.groupby(gt_eventid).groups
    parsed_groups = parsed_eventid.groupby(parsed_eventid).groups
    gt_sets = {frozenset(idx) for idx in gt_groups.values()}
    correct = sum(1 for idx in parsed_groups.values() if frozenset(idx) in gt_sets)
    n_parsed, n_gt = len(parsed_groups), len(gt_groups)
    precision = correct / n_parsed if n_parsed else 0.0
    recall = correct / n_gt if n_gt else 0.0
    fga = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return fga, precision, recall


def under_abstraction_rate(gt_eventid, parsed_eventid):
    """Persentase GT template yang terpecah menjadi >=2 template parser."""
    df = pd.DataFrame({"gt": gt_eventid.values, "parsed": parsed_eventid.values})
    fragments = df.groupby("gt")["parsed"].nunique()
    return 100.0 * (fragments > 1).sum() / len(fragments) if len(fragments) else 0.0


def over_abstraction_rate(parsed_eventid, parsed_templates):
    """Persentase template parser dengan rasio token <*> melebihi 50%."""
    df = pd.DataFrame({"eid": parsed_eventid.values, "tpl": parsed_templates.values})
    unique = df.drop_duplicates("eid")
    if unique.empty:
        return 0.0
    over = unique["tpl"].map(lambda t: _wildcard_ratio(t) > 0.5)
    return 100.0 * over.sum() / len(unique)


def evaluate_all(groundtruth, parsedresult):
    """Hitung seluruh metrik untuk satu pasangan (ground truth, hasil parser)."""
    gt = pd.read_csv(groundtruth)
    parsed = pd.read_csv(parsedresult)

    valid = gt[~gt["EventId"].isnull()].index
    gt = gt.loc[valid].reset_index(drop=True)
    parsed = parsed.loc[valid].reset_index(drop=True)
    gt["EventTemplate"] = gt["EventTemplate"].fillna("")
    parsed["EventTemplate"] = parsed["EventTemplate"].fillna("")

    ga, f1 = group_accuracy(gt["EventId"], parsed["EventId"])
    fga, pta, rta = full_group_accuracy(gt["EventId"], parsed["EventId"])
    pa = parsing_accuracy(parsed["EventTemplate"], gt["EventTemplate"])

    return {
        "GA": ga,
        "PA": pa,
        "FGA": fga,
        "PTA": pta,
        "RTA": rta,
        "F1": f1,
        "n_templates": int(parsed["EventTemplate"].nunique()),
        "gt_templates": int(gt["EventTemplate"].nunique()),
        "over_rate": over_abstraction_rate(parsed["EventId"], parsed["EventTemplate"]),
        "under_rate": under_abstraction_rate(gt["EventId"], parsed["EventId"]),
    }
