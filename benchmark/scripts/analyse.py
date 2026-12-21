#!/usr/bin/env python3
"""Standard-library analysis for Humanise benchmark rating sheets.

Reads one or more of pairwise.csv, audit.csv, meaning.csv, voice.csv, and
rubric.csv (or their ratings-*.csv template names) from --input-dir and reports:

- blind pairwise preference rates, tie rates, severe-error counts, agreement,
  and item-clustered bootstrap intervals;
- seeded source-error catch rate and clean-control false-flag rate separately;
- meaning-error rates per 1,000 words including severe errors;
- blind voice-match accuracy with abstention handling;
- genre and voice rubric means with agreement and clustered intervals.

Every proportion includes a Wilson 95% interval and, where ratings cluster by
item, an item-clustered bootstrap interval (2,000 resamples, fixed seed). This
script reports what the sheets contain; it does not turn a pilot into
human-rated proof and it never computes or predicts a detector score.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
import statistics
from collections import Counter, defaultdict
from pathlib import Path

Z_95 = 1.959963984540054
BOOTSTRAP_ITERATIONS = 2000
BOOTSTRAP_SEED = 20261221
ABSTAIN_VALUES = {"cannot tell", "cannot_tell", "unsure", "abstain", "don't know", "dont know", "n/a"}


def wilson_interval(successes: int, total: int, z: float = Z_95):
    """Wilson score interval for a binomial proportion. Returns (low, high) or (None, None)."""
    if total <= 0:
        return (None, None)
    p = successes / total
    denom = 1.0 + z * z / total
    centre = (p + z * z / (2.0 * total)) / denom
    margin = z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * total)) / total) / denom
    return (round(max(0.0, centre - margin), 4), round(min(1.0, centre + margin), 4))


def _percentile(sorted_values, proportion):
    if not sorted_values:
        return None
    if len(sorted_values) == 1:
        return sorted_values[0]
    position = (len(sorted_values) - 1) * proportion
    lower = int(math.floor(position))
    upper = int(math.ceil(position))
    if lower == upper:
        return sorted_values[lower]
    weight = position - lower
    return sorted_values[lower] * (1 - weight) + sorted_values[upper] * weight


def cluster_bootstrap_ratio(item_counts, iterations: int = BOOTSTRAP_ITERATIONS, seed: int = BOOTSTRAP_SEED):
    """Item-clustered bootstrap CI for sum(numerator)/sum(denominator). item_counts is [(num, den), ...]."""
    counts = [(num, den) for num, den in item_counts if den > 0]
    if not counts:
        return [None, None]
    rng = random.Random(seed)
    values = []
    for _ in range(iterations):
        sample = [counts[rng.randrange(len(counts))] for _ in counts]
        numerator = sum(item[0] for item in sample)
        denominator = sum(item[1] for item in sample)
        if denominator > 0:
            values.append(numerator / denominator)
    if not values:
        return [None, None]
    values.sort()
    return [round(_percentile(values, 0.025), 4), round(_percentile(values, 0.975), 4)]


def cluster_bootstrap_mean(item_values, iterations: int = BOOTSTRAP_ITERATIONS, seed: int = BOOTSTRAP_SEED):
    """Item-clustered bootstrap CI for a mean. item_values is a list of numeric per-item summaries."""
    values = [float(value) for value in item_values]
    if not values:
        return [None, None]
    rng = random.Random(seed)
    means = []
    for _ in range(iterations):
        sample = [values[rng.randrange(len(values))] for _ in values]
        means.append(sum(sample) / len(sample))
    means.sort()
    return [round(_percentile(means, 0.025), 4), round(_percentile(means, 0.975), 4)]


def cohen_kappa(first, second):
    """Cohen's kappa for two raters on paired categorical labels."""
    if len(first) != len(second):
        raise ValueError("cohen_kappa needs paired lists of equal length")
    n = len(first)
    if n == 0:
        return None
    observed = sum(1 for a, b in zip(first, second) if a == b) / n
    counts_a = Counter(first)
    counts_b = Counter(second)
    expected = sum((counts_a[label] / n) * (counts_b[label] / n) for label in set(counts_a) | set(counts_b))
    if expected >= 1.0:
        return 1.0 if observed >= 1.0 else 0.0
    return round((observed - expected) / (1.0 - expected), 4)


def fleiss_kappa(rows):
    """Fleiss' kappa for items x raters when every item has the same number of ratings (>=2)."""
    rows = [list(row) for row in rows if row]
    if not rows:
        return None
    m = len(rows[0])
    if m < 2 or any(len(row) != m for row in rows):
        return None
    categories = sorted({value for row in rows for value in row}, key=str)
    n = len(rows)
    p_items = []
    for row in rows:
        counts = Counter(row)
        p_items.append((sum(count * count for count in counts.values()) - m) / (m * (m - 1)))
    p_bar = sum(p_items) / n
    totals = Counter(value for row in rows for value in row)
    p_e = sum((totals[category] / (n * m)) ** 2 for category in categories)
    if p_e >= 1.0:
        return 1.0 if p_bar >= 1.0 else 0.0
    return round((p_bar - p_e) / (1.0 - p_e), 4)


def krippendorff_alpha(units, level: str = "nominal"):
    """Krippendorff's alpha for units x raters with missing values allowed.

    level: "nominal" for unordered categories, "interval" for numeric ordered scores.
    """
    pairs = []
    values = []
    for unit in units:
        vals = [value for value in unit if value is not None and value != ""]
        m = len(vals)
        if m < 2:
            continue
        for i in range(m):
            for j in range(m):
                if i == j:
                    continue
                pairs.append((vals[i], vals[j], 1.0 / (m - 1)))
        values.extend(vals)
    if not pairs or not values:
        return None
    if level == "interval":
        try:
            [float(value) for value in values]
        except (TypeError, ValueError) as exc:
            raise ValueError("interval alpha needs numeric ratings") from exc
        metric = lambda a, b: (float(a) - float(b)) ** 2
    else:
        metric = lambda a, b: 0.0 if a == b else 1.0
    coincidence = defaultdict(float)
    for value_a, value_b, weight in pairs:
        coincidence[(value_a, value_b)] += weight
    marginals = Counter()
    total = 0.0
    for (value_a, value_b), weight in coincidence.items():
        marginals[value_a] += weight
        total += weight
    if total == 0:
        return None
    observed = sum(weight * metric(a, b) for (a, b), weight in coincidence.items() if a != b) / total
    expected = 0.0
    keys = list(marginals)
    for a in keys:
        for b in keys:
            if a == b:
                continue
            expected += marginals[a] * marginals[b] * metric(a, b)
    expected /= total * (total - 1)
    if expected == 0:
        return 1.0 if observed == 0 else 0.0
    return round(1.0 - observed / expected, 4)


def raw_agreement(units):
    """Mean share of ratings in each unit's modal category. Unanimity is 1.0."""
    units = [[value for value in unit if value is not None and value != ""] for unit in units]
    units = [unit for unit in units if len(unit) >= 2]
    if not units:
        return None
    scores = []
    for unit in units:
        counts = Counter(unit)
        scores.append(max(counts.values()) / len(unit))
    return round(sum(scores) / len(scores), 4)


def agreement_stats(units, level: str = "nominal"):
    """Report raw agreement, Krippendorff's alpha, and Fleiss' kappa when the design is balanced."""
    units = [list(unit) for unit in units if unit]
    rows = [unit for unit in units if len(unit) >= 2]
    balanced = rows if rows and all(len(row) == len(rows[0]) for row in rows) else None
    return {
        "raw_agreement": raw_agreement(units),
        "krippendorff_alpha": krippendorff_alpha(units, level=level),
        "fleiss_kappa": fleiss_kappa(balanced) if balanced else None,
    }


def _truthy(value) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes", "y", "flagged", "flag"}


def _float(value, default=0.0):
    try:
        return float(str(value).strip())
    except (TypeError, ValueError):
        return default


def _read_csv(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def analyse_pairwise(rows: list[dict]) -> dict:
    """Compute per-system-pair blind preference rates, ties, severe errors, agreement, and clustered intervals.

    Convention: choice is x, y, or tie, naming system_x and system_y directly.
    presentation_order is recorded for audit and does not invert choice.
    """
    by_pair = defaultdict(list)
    invalid_rows = 0
    for row in rows:
        sx = (row.get("system_x") or "").strip()
        sy = (row.get("system_y") or "").strip()
        choice = (row.get("choice") or "").strip().lower()
        if not sx or not sy or sx == sy or choice not in {"x", "y", "tie"}:
            invalid_rows += 1
            continue
        winner = sx if choice == "x" else sy if choice == "y" else "tie"
        pair = tuple(sorted((sx, sy)))
        by_pair[pair].append({
            "item_id": row.get("item_id", ""),
            "rater_id": row.get("rater_id", ""),
            "systems": (sx, sy),
            "winner": winner,
            "severe_x": _truthy(row.get("severe_error_x", "")),
            "severe_y": _truthy(row.get("severe_error_y", "")),
        })
    pairs_out = []
    for pair, entries in sorted(by_pair.items()):
        s1, s2 = pair
        wins = {s1: 0, s2: 0}
        ties = 0
        severe = {s1: 0, s2: 0}
        item_choices = defaultdict(list)
        item_wins = defaultdict(lambda: {s1: 0, s2: 0})
        for entry in entries:
            winner = entry["winner"]
            if winner == "tie":
                ties += 1
                item_choices[entry["item_id"]].append("tie")
            else:
                wins[winner] += 1
                item_choices[entry["item_id"]].append(winner)
                item_wins[entry["item_id"]][winner] += 1
            sx, sy = entry["systems"]
            if entry["severe_x"]:
                severe[sx] += 1
            if entry["severe_y"]:
                severe[sy] += 1
        non_ties = wins[s1] + wins[s2]
        total = len(entries)
        win_rates = {}
        win_cis = {}
        cluster_cis = {}
        for system in pair:
            rate = (wins[system] / non_ties) if non_ties else None
            win_rates[system] = round(rate, 4) if rate is not None else None
            win_cis[system] = list(wilson_interval(wins[system], non_ties))
        for item_id in sorted(item_choices):
            non_tie_item = item_wins[item_id][s1] + item_wins[item_id][s2]
            for system in pair:
                cluster_cis.setdefault(system, []).append((item_wins[item_id][system], non_tie_item))
        cluster_output = {system: cluster_bootstrap_ratio(counts) for system, counts in cluster_cis.items()}
        agreement = agreement_stats(list(item_choices.values()), level="nominal")
        pairs_out.append({
            "systems": [s1, s2],
            "n_ratings": total,
            "n_items": len(item_choices),
            "n_raters": len({entry["rater_id"] for entry in entries}),
            "wins": wins,
            "ties": ties,
            "tie_rate": round(ties / total, 4) if total else None,
            "win_rate_excluding_ties": win_rates,
            "win_rate_ci95": win_cis,
            "win_rate_cluster_bootstrap_ci95": cluster_output,
            "severe_error_counts": severe,
            "raw_agreement": agreement["raw_agreement"],
            "agreement_alpha_nominal": agreement["krippendorff_alpha"],
            "agreement_fleiss_kappa": agreement["fleiss_kappa"],
        })
    return {"pairs": pairs_out, "invalid_rows": invalid_rows}


def analyse_audit(rows: list[dict]) -> dict:
    """Compute seeded-error catch rate and clean-control false-flag rate separately."""
    seeded_total = seeded_flagged = clean_total = clean_flagged = invalid_rows = 0
    by_type = defaultdict(lambda: {"total": 0, "flagged": 0})
    groups = defaultdict(list)
    item_counts = defaultdict(lambda: {"seeded_total": 0, "seeded_flagged": 0, "clean_total": 0, "clean_flagged": 0})
    for row in rows:
        label = (row.get("label") or "").strip().lower()
        if label not in {"seeded", "clean"}:
            invalid_rows += 1
            continue
        flagged = _truthy(row.get("flagged", ""))
        target_id = (row.get("target_id") or "").strip()
        if not target_id:
            invalid_rows += 1
            continue
        item_id = row.get("item_id", "")
        groups[(item_id, target_id)].append("flagged" if flagged else "not_flagged")
        if label == "seeded":
            seeded_total += 1
            item_counts[item_id]["seeded_total"] += 1
            error_type = (row.get("error_type") or "unspecified").strip() or "unspecified"
            by_type[error_type]["total"] += 1
            if flagged:
                seeded_flagged += 1
                item_counts[item_id]["seeded_flagged"] += 1
                by_type[error_type]["flagged"] += 1
        else:
            clean_total += 1
            item_counts[item_id]["clean_total"] += 1
            if flagged:
                clean_flagged += 1
                item_counts[item_id]["clean_flagged"] += 1
    catch_rate = round(seeded_flagged / seeded_total, 4) if seeded_total else None
    false_flag_rate = round(clean_flagged / clean_total, 4) if clean_total else None
    by_type_out = {}
    for error_type, counts in sorted(by_type.items()):
        rate = counts["flagged"] / counts["total"] if counts["total"] else None
        by_type_out[error_type] = {
            "flagged": counts["flagged"],
            "total": counts["total"],
            "catch_rate": round(rate, 4) if rate is not None else None,
            "catch_rate_ci95": list(wilson_interval(counts["flagged"], counts["total"])),
        }
    agreement = agreement_stats(list(groups.values()), level="nominal")
    return {
        "seeded_errors_flagged": seeded_flagged,
        "seeded_errors_total": seeded_total,
        "catch_rate": catch_rate,
        "catch_rate_ci95": list(wilson_interval(seeded_flagged, seeded_total)),
        "catch_rate_cluster_bootstrap_ci95": cluster_bootstrap_ratio(
            [(value["seeded_flagged"], value["seeded_total"]) for value in item_counts.values()]
        ),
        "clean_controls_flagged": clean_flagged,
        "clean_controls_total": clean_total,
        "false_flag_rate": false_flag_rate,
        "false_flag_rate_ci95": list(wilson_interval(clean_flagged, clean_total)),
        "false_flag_rate_cluster_bootstrap_ci95": cluster_bootstrap_ratio(
            [(value["clean_flagged"], value["clean_total"]) for value in item_counts.values()]
        ),
        "catch_by_error_type": by_type_out,
        "raw_agreement": agreement["raw_agreement"],
        "agreement_alpha_nominal": agreement["krippendorff_alpha"],
        "agreement_fleiss_kappa": agreement["fleiss_kappa"],
        "invalid_rows": invalid_rows,
    }


def analyse_meaning(rows: list[dict]) -> dict:
    """Compute total and non-severe meaning-error rates per 1,000 words plus severe counts."""
    minor = major = severe = words = invalid_rows = 0
    item_severe = defaultdict(int)
    raters = set()
    for row in rows:
        item = row.get("item_id", "")
        m = _float(row.get("errors_minor"), None)
        g = _float(row.get("errors_major"), None)
        s = _float(row.get("severe_errors"), None)
        w = _float(row.get("words"), None)
        if any(value is None for value in (m, g, s, w)) or min(m, g, s) < 0 or w <= 0 or any(value != int(value) for value in (m, g, s, w)):
            invalid_rows += 1
            continue
        m, g, s, w = int(m), int(g), int(s), int(w)
        raters.add(row.get("rater_id", ""))
        minor += m
        major += g
        severe += s
        words += w
        item_severe[item] += s
    total_errors = minor + major + severe
    non_severe = minor + major
    items = len(item_severe)
    items_with_severe = sum(1 for value in item_severe.values() if value > 0)
    return {
        "ratings": len(rows) - invalid_rows,
        "invalid_rows": invalid_rows,
        "n_raters": len([r for r in raters if r]),
        "n_items": items,
        "total_words": words,
        "errors_minor": minor,
        "errors_major": major,
        "severe_errors": severe,
        "errors_per_1000_words": round(total_errors / words * 1000, 3) if words else None,
        "non_severe_errors_per_1000_words": round(non_severe / words * 1000, 3) if words else None,
        "severe_errors_per_1000_words": round(severe / words * 1000, 3) if words else None,
        "items_with_any_severe_error": items_with_severe,
        "item_severe_error_rate": round(items_with_severe / items, 4) if items else None,
        "item_severe_error_rate_ci95": list(wilson_interval(items_with_severe, items)),
    }


def analyse_voice(rows: list[dict]) -> dict:
    """Compute blind voice-match accuracy per system, with abstention handling and agreement."""
    stats = defaultdict(lambda: {"correct": 0, "total": 0, "abstain": 0})
    groups = defaultdict(list)
    item_counts = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    invalid_rows = 0
    for row in rows:
        system = (row.get("system") or "").strip()
        correct = (row.get("correct_writer") or "").strip()
        chosen_raw = (row.get("chosen_writer") or "").strip()
        if not system or not correct or not chosen_raw:
            invalid_rows += 1
            continue
        abstain = chosen_raw.lower() in ABSTAIN_VALUES
        stats[system]["total"] += 1
        item_counts[system][row.get("item_id", "")][1] += 1
        if abstain:
            stats[system]["abstain"] += 1
            groups[(row.get("item_id", ""), system)].append("abstain")
        else:
            groups[(row.get("item_id", ""), system)].append(chosen_raw)
            if chosen_raw == correct:
                stats[system]["correct"] += 1
                item_counts[system][row.get("item_id", "")][0] += 1
    out = {}
    for system, values in sorted(stats.items()):
        total = values["total"]
        correct = values["correct"]
        abstain = values["abstain"]
        answered = total - abstain
        accuracy_wrong = round(correct / total, 4) if total else None
        accuracy_excluded = round(correct / answered, 4) if answered else None
        units = [chosen for (_, item_system), chosen in groups.items() if item_system == system]
        agreement = agreement_stats(units, level="nominal")
        out[system] = {
            "correct": correct,
            "total": total,
            "abstain": abstain,
            "abstention_rate": round(abstain / total, 4) if total else None,
            "accuracy": accuracy_wrong,
            "accuracy_ci95": list(wilson_interval(correct, total)),
            "accuracy_abstain_excluded": accuracy_excluded,
            "accuracy_abstain_excluded_ci95": list(wilson_interval(correct, answered)),
            "accuracy_cluster_bootstrap_ci95": cluster_bootstrap_ratio(
                [tuple(counts) for counts in item_counts[system].values()]
            ),
            "raw_agreement": agreement["raw_agreement"],
            "agreement_alpha_nominal": agreement["krippendorff_alpha"],
            "agreement_fleiss_kappa": agreement["fleiss_kappa"],
        }
    return {"systems": out, "invalid_rows": invalid_rows}


def analyse_rubric(rows: list[dict]) -> dict:
    """Compute rubric means and SD per system and dimension, with interval agreement and clustered intervals."""
    scores = defaultdict(list)
    units = defaultdict(lambda: defaultdict(list))
    item_scores = defaultdict(lambda: defaultdict(list))
    invalid_rows = 0
    for row in rows:
        system = (row.get("system") or "").strip()
        dimension = (row.get("dimension") or "").strip()
        score = _float(row.get("score"), None)
        if not system or not dimension or score is None or not (1 <= score <= 5):
            invalid_rows += 1
            continue
        scores[(system, dimension)].append(score)
        units[dimension][(row.get("item_id", ""), system)].append(score)
        item_scores[(system, dimension)][row.get("item_id", "")].append(score)
    out = {"systems": {}, "invalid_rows": invalid_rows}
    for (system, dimension), values in sorted(scores.items()):
        mean = statistics.mean(values)
        sd = statistics.pstdev(values) if len(values) > 1 else 0.0
        unit_rows = [group for (_, unit_system), group in units[dimension].items() if unit_system == system]
        agreement = agreement_stats(unit_rows, level="interval")
        per_item_means = [statistics.mean(item_values) for item_values in item_scores[(system, dimension)].values()]
        out["systems"].setdefault(system, {})[dimension] = {
            "n": len(values),
            "mean": round(mean, 3),
            "sd": round(sd, 3),
            "mean_cluster_bootstrap_ci95": cluster_bootstrap_mean(per_item_means),
            "raw_agreement": agreement["raw_agreement"],
            "agreement_alpha_interval": agreement["krippendorff_alpha"],
            "agreement_fleiss_kappa": agreement["fleiss_kappa"],
        }
    return out


def _find_sheet(input_dir: Path, names: tuple[str, ...]):
    for name in names:
        path = input_dir / name
        if path.is_file():
            return path
    return None


def analyse_directory(input_dir: Path) -> dict:
    """Load known CSV files from input_dir and return one report dictionary."""
    files = {
        "pairwise": (("pairwise.csv", "ratings-pairwise.csv"), analyse_pairwise),
        "audit": (("audit.csv", "ratings-audit.csv"), analyse_audit),
        "meaning": (("meaning.csv", "ratings-meaning.csv"), analyse_meaning),
        "voice": (("voice.csv", "ratings-voice.csv"), analyse_voice),
        "rubric": (("rubric.csv", "ratings-rubric.csv"), analyse_rubric),
    }
    report = {"input_dir": str(input_dir), "analyses": {}}
    for key, (filenames, analyser) in files.items():
        path = _find_sheet(input_dir, filenames)
        if path is not None:
            report["analyses"][key] = analyser(_read_csv(path))
    if not report["analyses"]:
        raise FileNotFoundError(
            "No rating sheets found. Add at least one of pairwise.csv, audit.csv, meaning.csv, voice.csv, rubric.csv "
            "or the matching ratings-*.csv template name."
        )
    return report


def _fmt_rate(rate, ci) -> str:
    if rate is None:
        return "n/a"
    low, high = ci
    return f"{rate:.3f} (95% CI {low:.3f} to {high:.3f})"


def _fmt_ci(ci) -> str:
    if not ci or ci[0] is None or ci[1] is None:
        return "not available"
    return f"{ci[0]:.3f} to {ci[1]:.3f}"


def render_markdown(report: dict) -> str:
    input_dir_label = Path(report["input_dir"]).as_posix()
    lines = ["# Benchmark analysis", "", f"Input directory: `{input_dir_label}`", ""]
    lines.append("Pilot or development analysis only unless real human ratings are documented in the report. No detector score is computed.")
    analyses = report["analyses"]
    if "pairwise" in analyses:
        lines += ["", "## Blind pairwise preference", ""]
        if not analyses["pairwise"]["pairs"]:
            lines.append("No valid pairwise rows.")
        for pair in analyses["pairwise"]["pairs"]:
            s1, s2 = pair["systems"]
            lines.append(f"### {s1} versus {s2}")
            rater_word = "rater" if pair["n_raters"] == 1 else "raters"
            lines.append(f"- Ratings: {pair['n_ratings']} across {pair['n_items']} items and {pair['n_raters']} {rater_word}.")
            lines.append(f"- Invalid rows skipped: {analyses['pairwise'].get('invalid_rows', 0)}.")
            lines.append(f"- Ties: {pair['ties']} ({pair['tie_rate']:.3f}).")
            for system in (s1, s2):
                lines.append(
                    f"- {system} win rate excluding ties: {_fmt_rate(pair['win_rate_excluding_ties'][system], pair['win_rate_ci95'][system])}; "
                    f"item-clustered bootstrap 95% CI {_fmt_ci(pair['win_rate_cluster_bootstrap_ci95'].get(system))}."
                )
            lines.append(f"- Severe-error counts: {pair['severe_error_counts']}.")
            lines.append(
                f"- Agreement: raw {pair['raw_agreement']}; Krippendorff alpha {pair['agreement_alpha_nominal']}; "
                f"Fleiss kappa {pair['agreement_fleiss_kappa']}."
            )
    if "audit" in analyses:
        audit = analyses["audit"]
        lines += ["", "## Source-integrity audit", ""]
        lines.append(f"- Catch rate on seeded errors: {audit['seeded_errors_flagged']}/{audit['seeded_errors_total']} = {_fmt_rate(audit['catch_rate'], audit['catch_rate_ci95'])}; item-clustered bootstrap 95% CI {_fmt_ci(audit['catch_rate_cluster_bootstrap_ci95'])}.")
        lines.append(f"- False-flag rate on clean controls: {audit['clean_controls_flagged']}/{audit['clean_controls_total']} = {_fmt_rate(audit['false_flag_rate'], audit['false_flag_rate_ci95'])}; item-clustered bootstrap 95% CI {_fmt_ci(audit['false_flag_rate_cluster_bootstrap_ci95'])}.")
        lines.append(f"- Agreement on flags: raw {audit['raw_agreement']}; Krippendorff alpha {audit['agreement_alpha_nominal']}; Fleiss kappa {audit['agreement_fleiss_kappa']}.")
        lines.append(f"- Invalid rows skipped: {audit.get('invalid_rows', 0)}.")
    if "meaning" in analyses:
        meaning = analyses["meaning"]
        lines += ["", "## Meaning preservation", ""]
        lines.append(f"- {meaning['errors_minor']} minor, {meaning['errors_major']} major, and {meaning['severe_errors']} severe errors across {meaning['total_words']} rated words.")
        lines.append(f"- Total errors per 1,000 words: {meaning['errors_per_1000_words']}; non-severe errors per 1,000 words: {meaning['non_severe_errors_per_1000_words']}; severe errors per 1,000 words: {meaning['severe_errors_per_1000_words']}.")
        lines.append(f"- Item severe-error rate (any rater flags a severe error; adjudicate before claiming): {_fmt_rate(meaning['item_severe_error_rate'], meaning['item_severe_error_rate_ci95'])}.")
        lines.append(f"- Invalid rows skipped: {meaning.get('invalid_rows', 0)}.")
    if "voice" in analyses:
        lines += ["", "## Blind voice match", ""]
        for system, values in analyses["voice"]["systems"].items():
            lines.append(
                f"- {system}: {values['correct']}/{values['total']} correct when abstentions count as wrong = "
                f"{_fmt_rate(values['accuracy'], values['accuracy_ci95'])}; abstentions {values['abstain']} ({values['abstention_rate']:.3f}); "
                f"accuracy excluding abstentions = {_fmt_rate(values['accuracy_abstain_excluded'], values['accuracy_abstain_excluded_ci95'])}; "
                f"raw agreement {values['raw_agreement']}; alpha {values['agreement_alpha_nominal']}."
            )
    if "rubric" in analyses:
        lines += ["", "## Rubric scores", ""]
        for system, dimensions in analyses["rubric"]["systems"].items():
            lines.append(f"### {system}")
            for dimension, values in dimensions.items():
                lines.append(
                    f"- {dimension}: mean {values['mean']}, SD {values['sd']}, n {values['n']}, "
                    f"item-clustered bootstrap 95% CI {_fmt_ci(values['mean_cluster_bootstrap_ci95'])}, "
                    f"raw agreement {values['raw_agreement']}, interval alpha {values['agreement_alpha_interval']}, Fleiss kappa {values['agreement_fleiss_kappa']}."
                )
    lines += ["", "Report limitations, failures, rater training, and agreement beside any headline number. Do not quote pilot numbers as proof.", ""]
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Analyse Humanise benchmark rating sheets (standard library only).")
    parser.add_argument("--input-dir", required=True, help="Directory with pairwise.csv, audit.csv, meaning.csv, voice.csv, or rubric.csv (or ratings-*.csv names)")
    parser.add_argument("--json", action="store_true", help="Print JSON instead of Markdown")
    args = parser.parse_args(argv)
    input_dir = Path(args.input_dir)
    if not input_dir.is_dir():
        print(f"analyse.py: not a directory: {args.input_dir}")
        return 2
    try:
        report = analyse_directory(input_dir)
    except FileNotFoundError as exc:
        print(f"analyse.py: {exc}")
        return 2
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(render_markdown(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
