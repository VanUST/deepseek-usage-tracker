#!/usr/bin/env python3
"""
PURPOSE: Generate infographic of DeepSeek API token usage per API key from
         the platform's monthly CSV export (amount-YYYY-M.csv).
INPUTS:  Path to amount CSV file (or auto-detect in ~/Downloads for current month)
OUTPUTS: PNG infographic saved alongside the CSV file.
KEYWORDS: deepseek, usage, cost, api-key, infographic, tracking
"""

import argparse
import csv
import os
from collections import defaultdict
from datetime import datetime

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

DEFAULT_DOWNLOADS = os.path.expanduser("~/Downloads")

MODEL_LABELS = {
    "deepseek-v4-pro": "v4-Pro",
    "deepseek-v4-flash": "v4-Flash",
    "deepseek-chat": "v4-Chat",
    "deepseek-reasoner": "v4-Reasoner",
}

COLORS_MODEL = {
    "deepseek-v4-pro": "#4C72B0",
    "deepseek-v4-flash": "#55A868",
    "deepseek-chat": "#C44E52",
    "deepseek-reasoner": "#8172B2",
}


def parse_amount_csv(path):
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    groups = defaultdict(lambda: defaultdict(int))

    for r in rows:
        name = r["api_key_name"].strip()
        key_id = r["api_key"].strip()
        model = r["model"].strip()
        typ = r["type"].strip()
        amount = int(r["amount"]) if r["amount"].strip() else 0
        price = float(r["price"]) if r["price"].strip() else 0.0

        gk = (name, key_id, model)
        groups[gk][typ] += amount
        if typ != "request_count":
            groups[gk][typ + "_cost"] += amount * price

    result = []
    for (name, key_id, model), d in groups.items():
        result.append({
            "key_name": name,
            "key_id": key_id,
            "model": model,
            "cache_hit": d.get("input_cache_hit_tokens", 0),
            "cache_miss": d.get("input_cache_miss_tokens", 0),
            "output": d.get("output_tokens", 0),
            "requests": d.get("request_count", 0),
            "cost": d.get("input_cache_hit_tokens_cost", 0)
                    + d.get("input_cache_miss_tokens_cost", 0)
                    + d.get("output_tokens_cost", 0),
        })
    return result


def build_report(records):
    key_total = defaultdict(lambda: {"cost": 0.0, "requests": 0,
                                      "cache_hit": 0, "cache_miss": 0, "output": 0,
                                      "models": set()})
    key_model_total = defaultdict(lambda: {"cost": 0.0, "requests": 0,
                                            "cache_hit": 0, "cache_miss": 0, "output": 0})
    for r in records:
        kn = r["key_name"]
        key_total[kn]["cost"] += r["cost"]
        key_total[kn]["requests"] += r["requests"]
        key_total[kn]["cache_hit"] += r["cache_hit"]
        key_total[kn]["cache_miss"] += r["cache_miss"]
        key_total[kn]["output"] += r["output"]
        key_total[kn]["models"].add(r["model"])

        km = (kn, r["model"])
        key_model_total[km]["cost"] += r["cost"]
        key_model_total[km]["requests"] += r["requests"]
        key_model_total[km]["cache_hit"] += r["cache_hit"]
        key_model_total[km]["cache_miss"] += r["cache_miss"]
        key_model_total[km]["output"] += r["output"]

    return key_total, key_model_total


def plot_infographic(records, key_total, key_model_total, output_path, title_prefix=""):
    keys = sorted(key_total.keys())
    models_all = sorted({r["model"] for r in records})

    fig, axes = plt.subplots(2, 2, figsize=(14, 10),
                             gridspec_kw={"height_ratios": [1.1, 0.9]})
    fig.suptitle(f"DeepSeek API Usage Report{f' - {title_prefix}' if title_prefix else ''}",
                 fontsize=18, fontweight="bold", y=0.98)

    colors = plt.cm.Set2(np.linspace(0, 1, max(len(keys), 1)))

    ax1 = axes[0, 0]
    costs = [key_total[k]["cost"] for k in keys]
    bars1 = ax1.bar(range(len(keys)), costs, color=colors, edgecolor="grey", linewidth=0.6)
    ax1.set_xticks(range(len(keys)))
    ax1.set_xticklabels(keys, fontsize=11)
    ax1.set_ylabel("Cost (CNY)", fontsize=12)
    ax1.set_title("Total Cost per API Key", fontsize=13, fontweight="bold")
    for bar, val in zip(bars1, costs):
        ax1.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + max(costs) * 0.01,
                 f"¥{val:.2f}", ha="center", va="bottom", fontsize=9, fontweight="bold")
    ax1.yaxis.set_major_formatter(mticker.FormatStrFormatter("¥%.2f"))

    ax2 = axes[0, 1]
    x = np.arange(len(keys))
    width = 0.5
    bottoms = np.zeros(len(keys))
    for m in models_all:
        vals = [key_model_total.get((k, m), {}).get("cost", 0) for k in keys]
        ax2.bar(x, vals, width, bottom=bottoms,
                label=MODEL_LABELS.get(m, m),
                color=COLORS_MODEL.get(m, "#999999"),
                edgecolor="grey", linewidth=0.4)
        bottoms += vals
    ax2.set_xticks(x)
    ax2.set_xticklabels(keys, fontsize=11)
    ax2.set_ylabel("Cost (CNY)", fontsize=12)
    ax2.set_title("Cost per Key × Model", fontsize=13, fontweight="bold")
    ax2.legend(fontsize=9)
    ax2.yaxis.set_major_formatter(mticker.FormatStrFormatter("¥%.2f"))

    ax3 = axes[1, 0]
    x3 = np.arange(len(keys))
    width3 = 0.5
    bot = np.zeros(len(keys))
    type_data = [
        ("Cache Hit", "cache_hit", "#2CA02C"),
        ("Cache Miss", "cache_miss", "#FF7F0E"),
        ("Output", "output", "#D62728"),
    ]
    for label, key, color in type_data:
        vals = [key_total[k][key] for k in keys]
        ax3.bar(x3, vals, width3, bottom=bot, label=label, color=color,
                edgecolor="grey", linewidth=0.4)
        bot += vals
    ax3.set_xticks(x3)
    ax3.set_xticklabels(keys, fontsize=11)
    ax3.set_ylabel("Tokens", fontsize=12)
    ax3.set_title("Token Breakdown per Key", fontsize=13, fontweight="bold")
    ax3.legend(fontsize=9)
    ax3.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))

    ax4 = axes[1, 1]
    reqs = [key_total[k]["requests"] for k in keys]
    bars4 = ax4.bar(range(len(keys)), reqs, color=colors, edgecolor="grey", linewidth=0.6)
    ax4.set_xticks(range(len(keys)))
    ax4.set_xticklabels(keys, fontsize=11)
    ax4.set_ylabel("Requests", fontsize=12)
    ax4.set_title("Request Count per Key", fontsize=13, fontweight="bold")
    for bar, val in zip(bars4, reqs):
        ax4.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + max(reqs) * 0.01,
                 f"{val:,}", ha="center", va="bottom", fontsize=9, fontweight="bold")

    info_lines = []
    for k in keys:
        r = key_total[k]
        avg = r["cost"] / r["requests"] if r["requests"] else 0
        info_lines.append(
            f" {k}: ¥{r['cost']:.2f} total, {r['requests']:,} reqs, "
            f"¥{avg:.4f}/req avg"
        )
    ax4.text(0.02, -0.35, "\n".join(info_lines), transform=ax4.transAxes,
             fontsize=8.5, fontfamily="monospace", verticalalignment="top",
             bbox=dict(boxstyle="round,pad=0.5", facecolor="#f9f9f9", edgecolor="#ccc"))

    plt.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(output_path, dpi=200, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    return output_path


def auto_detect_path():
    now = datetime.now()
    fname = f"amount-{now.year}-{now.month}.csv"
    path = os.path.join(DEFAULT_DOWNLOADS, fname)
    if os.path.exists(path):
        return path
    return None


def run(args=None):
    parser = argparse.ArgumentParser(
        description="Generate DeepSeek API usage infographic per API key.")
    parser.add_argument("csv", nargs="?",
                        help="Path to amount-YYYY-M.csv (auto-detects ~/Downloads)")
    parser.add_argument("-o", "--output",
                        help="Output PNG path (default: alongside CSV)")
    parsed = parser.parse_args(args)

    path = parsed.csv
    if not path:
        path = auto_detect_path()
    if not path or not os.path.exists(path):
        parser.error(
            "Amount CSV not found. Provide path or place "
            f"amount-YYYY-M.csv in {DEFAULT_DOWNLOADS}"
        )

    records = parse_amount_csv(path)
    if not records:
        print("No records found.")
        return

    key_total, key_model_total = build_report(records)

    # Derive title prefix from filename
    base = os.path.splitext(os.path.basename(path))[0]
    title_prefix = base.replace("amount-", "").replace("-", "/")

    out = parsed.output
    if not out:
        out = f"{os.path.splitext(path)[0]}_report.png"

    result_path = plot_infographic(records, key_total, key_model_total, out, title_prefix)
    print(f"Report saved to: {result_path}")

    total_sum = sum(v["cost"] for v in key_total.values())
    total_req = sum(v["requests"] for v in key_total.values())
    print(f"\n{'─' * 65}")
    print(f"{'Key Name':<14} {'Cost (CNY)':<14} {'Requests':<12} {'Avg ¥/req':<12}")
    print(f"{'─' * 65}")
    for k in sorted(key_total.keys()):
        v = key_total[k]
        avg = v["cost"] / v["requests"] if v["requests"] else 0
        print(f"{k:<14} ¥{v['cost']:<10.2f} {v['requests']:<12,} ¥{avg:<10.4f}")
    print(f"{'─' * 65}")
    print(f"{'TOTAL':<14} ¥{total_sum:<10.2f} {total_req:<12,}")
    print(f"{'─' * 65}")


if __name__ == "__main__":
    run()
