#!/usr/bin/env python3
"""Figures (colour only in the bars) and LaTeX tables of the paper, straight from the result CSVs.
   python3 scripts/paper/make_figures_tables.py      -> paper/figs/*.pdf, paper/tables/*.tex, paper/numbers_used_in_paper.txt"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

R, P = "data/results", "paper"
X = f"{R}/3_cross_circuit"
os.makedirs(f"{P}/figs", exist_ok=True)
os.makedirs(f"{P}/tables", exist_ok=True)
plt.rcParams.update({"font.family": "serif", "font.size": 8, "axes.linewidth": 0.6, "axes.edgecolor": "black",
                     "xtick.color": "black", "ytick.color": "black", "axes.labelcolor": "black",
                     "legend.frameon": False, "pdf.fonttype": 42})
COL = ["#4c72b0", "#dd8452", "#55a868", "#c44e52", "#8172b3", "#937860"]
AES_ORDER = ["AES-T100", "AES-T700", "AES-T800", "AES-T900", "AES-T1100", "AES-T1200", "AES-T600", "AES-T1600",
             "AES-T1700", "AES-T500", "AES-T1800", "AES-T1900", "AES-T300"]
RSA = ["BasicRSA-T100", "BasicRSA-T200", "BasicRSA-T300", "BasicRSA-T400"]
UART = ["RS232-T100", "RS232-T200", "RS232-T500", "RS232-T600", "RS232-T800", "RS232-T901"]
short = lambda d: d
NUM = []                                                    # numbers quoted in the text, for checking


def bars(ax, groups, series, labels, err=None, width=0.8):
    n = len(series)
    w = width / n
    x = np.arange(len(groups))
    for i, (s, lab) in enumerate(zip(series, labels)):
        ax.bar(x - width / 2 + w * (i + 0.5), s, w, color=COL[i % len(COL)], label=lab, edgecolor="black",
               linewidth=0.3, yerr=None if err is None or err[i] is None else err[i], error_kw=dict(lw=0.5, capsize=1))
    ax.set_xticks(x)
    ax.set_xticklabels(groups, rotation=45, ha="right")
    ax.spines[["top", "right"]].set_visible(False)


def group_axis(ax, designs, y=-0.30):
    """Short tick labels (T100 ...) with the host circuit written once below each group (avoids crowded labels)."""
    ax.set_xticklabels([d.split("-")[-1] for d in designs], rotation=90, ha="center", fontsize=6.5)
    hosts = [d.rsplit("-", 1)[0] for d in designs]
    start = 0
    for i in range(1, len(hosts) + 1):
        if i == len(hosts) or hosts[i] != hosts[start]:
            ax.text((start + i - 1) / 2, y, hosts[start], transform=ax.get_xaxis_transform(), ha="center", va="top",
                    fontsize=7.5)
            if i < len(hosts):
                ax.axvline(i - 0.5, color="0.6", lw=0.5, ls="--")
            start = i


def tex(name, body):
    open(f"{P}/tables/{name}.tex", "w").write(body)


f3 = lambda v: "--" if pd.isna(v) else f"{v:.3f}"
pm = lambda s: f"{s.mean():.3f}$\\pm${s.std(ddof=0):.3f}"

# ------------------------------------------------------------------ AES leave-one-family-out ablation
a0 = pd.read_csv(f"{R}/1_AES_13trojans/leave_family_out_all_sets_seed0.csv")
a12 = pd.read_csv(f"{R}/1_AES_13trojans/leave_family_out_A_vs_Aall_seeds1-2.csv")
aes = pd.concat([a0, a12])
aes = aes[aes.features != "B"]                              # B (toggle percentile) dropped from the paper
SETS = [("A", "Structural only"), ("A+sym", "+ Symmetry"), ("A+flow", "+ Asset flow"),
        ("A+con", "+ Contrast"), ("A+all", "+ All three (SAFE)")]
rows = []
for k, lab in SETS:
    g = aes[aes.features == k]
    per_seed = g.groupby("seed")[["P", "R", "F1", "PR_AUC", "R_at_budget"]].mean()
    m = per_seed.mean()
    rows.append(f"{lab} & {g.seed.nunique()} & {m.P:.3f} & {m.R:.3f} & {m.F1:.3f} & {m.PR_AUC:.3f} & {m.R_at_budget:.3f} \\\\")
    NUM.append(f"AES family-out {k}: P {m.P:.3f} R {m.R:.3f} PR-AUC {m.PR_AUC:.3f}")
tex("aes_ablation", "\\begin{tabular}{lcccccc}\n\\toprule\nFeatures & Seeds & P & R & F1 & PR-AUC & R@1\\% \\\\\n\\midrule\n"
    + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")
fig, ax = plt.subplots(figsize=(7.0, 2.1))
ser = [[aes[(aes.features == k) & (aes.held_out == d)].R.mean() for d in AES_ORDER] for k, _ in SETS]
bars(ax, [d.replace("AES-", "") for d in AES_ORDER], ser, [l for _, l in SETS])
ax.set_ylabel("Recall (held-out family)")
ax.set_ylim(0, 1.05)
ax.legend(ncol=5, loc="lower center", bbox_to_anchor=(0.5, 1.0), fontsize=7)
fig.tight_layout()
fig.savefig(f"{P}/figs/fig_aes_ablation.pdf")
plt.close(fig)

# leave-one-design-out (earlier protocol), for one sentence
dd = pd.read_csv(f"{R}/1_AES_13trojans/leave_design_out_paper_protocol.csv")
for k in ["A", "A+all"]:
    g = dd[dd.features == k]
    NUM.append(f"AES design-out {k}: R {g.R.mean():.3f} PR-AUC {g.PR_AUC.mean():.3f} P {g.P.mean():.3f}")

# ------------------------------------------------------------------ label-free scores (no training)
lf = pd.read_csv(f"{X}/label_free_scores_all_circuits.csv")
IDEAS = [("1 symmetry mean", "Symmetry"), ("2 asset orphan", "Asset orphan"),
         ("3 key-vs-plaintext contrast", "Contrast"), ("4 rare signal", "Rare signal")]
designs = AES_ORDER + RSA + UART
fig, ax = plt.subplots(figsize=(7.0, 2.4))
ser = []
for k, _ in IDEAS:
    s = lf[lf.idea == k].set_index("design").PR_AUC
    ser.append([s.get(d, np.nan) for d in designs])
ser.append([lf[lf.design == d].base_rate.iloc[0] for d in designs])
bars(ax, [short(d) for d in designs], ser, [l for _, l in IDEAS] + ["Chance"])
group_axis(ax, designs)
ax.set_ylabel("PR-AUC, no training")
ax.set_ylim(0, 1.05)
ax.legend(ncol=5, loc="lower center", bbox_to_anchor=(0.5, 1.0), fontsize=7)
fig.tight_layout()
fig.savefig(f"{P}/figs/fig_label_free.pdf")
plt.close(fig)

# ------------------------------------------------------------------ cross-circuit
def load(c, suf):
    f = f"{X}/{c}{suf}"
    return pd.read_csv(f) if os.path.exists(f) else None


M = {"m1": "__1_old_method.csv", "m2": "__2_design_relative.csv",
     "m3": "__3_proposed_seeds012.csv"}
CIRCS = [("UART_RS232", "RS232 (validation)", UART), ("RSA_BasicRSA", "BasicRSA (test)", RSA)]
rows = []
for c, lab, ds in CIRCS + [("AES", "AES", AES_ORDER)]:
    cells, chance = [], None
    for key in ["m1", "m2", "m3"]:
        d = load(c, M[key])
        if c == "AES" and key == "m1":                  # AES family-out: pooled A+all from Table aes_ablation
            src = aes[aes.features == "A+all"]
            d = src.assign(chance=np.nan) if len(src) else None
        if d is None:
            cells.append("[pending] & & ")
            continue
        chance = d.chance.mean() if "chance" in d and d.chance.notna().any() else chance
        ps = d.groupby("seed")[["PR_AUC", "R", "P"]].mean()
        if len(ps) > 1:
            cells.append(" & ".join(pm(ps[k]) for k in ["PR_AUC", "R", "P"]))
        else:
            cells.append(" & ".join(f3(ps[k].iloc[0]) for k in ["PR_AUC", "R", "P"]))
        NUM.append(f"cross {c} {key}: seeds {len(ps)} PR-AUC {ps.PR_AUC.mean():.3f} R {ps.R.mean():.3f} P {ps.P.mean():.3f}"
                   + (f" flagged {d.TP.add(d.FP).mean():.0f}" if "TP" in d else ""))
    rows.append((lab, chance, cells))
body = ["\\begin{tabular}{llccc}", "\\toprule", "Held-out circuit & Method & PR-AUC & Recall & Precision \\\\", "\\midrule"]
names = ["SAFE features, standard norm.", "+ design-relative norm. + group dropout", "\\textbf{+ signal probability (full SAFE)}"]
for lab, chance, cells in rows:
    body.append(f"\\multirow{{3}}{{*}}{{\\shortstack[l]{{{lab}\\\\(chance {f3(chance) if chance is not None else '--'})}}}}")
    for nm, cl in zip(names, cells):
        body.append(f" & {nm} & {cl} \\\\")
    body.append("\\midrule")
body[-1] = "\\bottomrule"
body.append("\\end{tabular}")
tex("cross_circuit", "\n".join(body) + "\n")

# per-Trojan figure: chance, method 1, proposed (mean +- std over seeds)
ds_all = RSA + UART
ser, err, labs = [], [], []
chance = {}
for key, lab in [("m1", "Standard normalization"), ("m3", "Full SAFE")]:
    vals, es = [], []
    for dname in ds_all:
        c = "RSA_BasicRSA" if dname.startswith("Basic") else "UART_RS232"
        d = load(c, M[key])
        if d is None:
            vals.append(np.nan); es.append(0); continue
        g = d[d.held_out == dname]
        chance[dname] = g.chance.mean()
        vals.append(g.PR_AUC.mean()); es.append(g.PR_AUC.std(ddof=0) if len(g) > 1 else 0)
    ser.append(vals); err.append(es); labs.append(lab)
ser.insert(0, [chance.get(d, np.nan) for d in ds_all]); err.insert(0, None); labs.insert(0, "Chance")
fig, ax = plt.subplots(figsize=(3.5, 2.6))
bars(ax, [short(d) for d in ds_all], ser, labs, err=err)
group_axis(ax, ds_all, y=-0.36)
ax.set_ylabel("PR-AUC (circuit never seen)")
ax.set_ylim(0, 1.05)
ax.legend(ncol=2, loc="lower center", bbox_to_anchor=(0.5, 1.0), fontsize=6.5)
fig.tight_layout()
fig.savefig(f"{P}/figs/fig_cross_circuit.pdf")
plt.close(fig)

# ------------------------------------------------------------------ design level
dl = f"{R}/4_design_level/design_level_rows.csv"
if os.path.exists(dl):
    t = pd.read_csv(dl)
    body = ["\\begin{tabular}{lcccccc}", "\\toprule",
            " & \\multicolumn{2}{c}{Any gate $>0.5$} & \\multicolumn{2}{c}{Calibrated, raw} & \\multicolumn{2}{c}{Calibrated, smoothed$^\\dagger$} \\\\",
            "\\cmidrule(lr){2-3}\\cmidrule(lr){4-5}\\cmidrule(lr){6-7}",
            "Circuit & Inf. & Clean & Inf. & Clean & Inf. & Clean \\\\", "\\midrule"]
    pc = lambda s: f"{int(s.sum())}/{len(s)}"
    COLS = [("fix_inf", "fix_clean"), ("cal_inf", "cal_clean"), ("cal_inf_s", "cal_clean_s")]
    bar_groups, bar_series, bar_labels = ["Infected\ndetected", "Clean\ncalled clean"], [], []
    for meth, g0 in t.groupby("method", sort=False):
        for c, g in list(g0.groupby("circuit")) + [("All", g0)]:
            nm = {"AES": "AES", "RSA_BasicRSA": "BasicRSA", "UART_RS232": "RS232", "All": "\\textbf{All}"}[c]
            body.append(f"{nm} & " + " & ".join(f"{pc(g[i])} & {pc(g[k])}" for i, k in COLS) + " \\\\")
            NUM.append(f"design {meth} {c}: " + " | ".join(f"{i} {pc(g[i])} {k} {pc(g[k])}" for i, k in COLS))
        body.append("\\midrule")
        for (i, k), lab in zip(COLS, ["Any gate > 0.5", "Calibrated, raw", "Calibrated, smoothed"]):
            bar_series.append([100 * g0[i].mean(), 100 * g0[k].mean()]); bar_labels.append(lab)
    body[-1] = "\\bottomrule"
    body.append("\\end{tabular}")
    tex("design_level", "\n".join(body) + "\n")
    fig, ax = plt.subplots(figsize=(3.5, 1.9))
    bars(ax, bar_groups, bar_series, bar_labels, width=0.7)
    ax.axhline(84, color="black", lw=0.6, ls="--", label="Yasaei et al.: 84% recall")
    w = 0.7 / len(bar_series)                       # write "0" on empty bars so they are not mistaken for missing
    for i, ser in enumerate(bar_series):
        for j, v in enumerate(ser):
            if v == 0:
                ax.text(j - 0.35 + w * (i + 0.5), 2, "0", fontsize=6, ha="center")
    ax.set_xticklabels(ax.get_xticklabels(), rotation=0, ha="center")
    ax.set_ylabel("% of chips")
    ax.set_ylim(0, 105)
    ax.legend(ncol=2, loc="lower center", bbox_to_anchor=(0.5, 1.0), fontsize=6.5)
    fig.tight_layout()
    fig.savefig(f"{P}/figs/fig_design_level.pdf")
    plt.close(fig)

# ------------------------------------------------------------------ TrojanSAINT comparison
TS = f"{R}/6_trojansaint_comparison"
ts_rows = []
for c, lab, h in [("UART_RS232", "RS232", "uart"), ("RSA_BasicRSA", "BasicRSA", "rsa"), ("AES", "AES", "aes")]:
    f = f"{TS}/trojansaint_heldout_{h}.csv"
    d = load(c, M["m3"])
    if not os.path.exists(f) or d is None:
        continue
    t = pd.read_csv(f)
    if "selected" not in t:                                  # run not finished
        continue
    t = t[t.selected]
    neg = (d.TP + d.FN) / d.chance - (d.TP + d.FN)           # Trojan-free gates of each design
    d = d.assign(TNR=1 - d.FP / neg)
    ps = d.groupby("seed")[["PR_AUC", "R", "TNR", "P"]].mean()
    ts_rows.append(f"\\multirow{{2}}{{*}}{{{lab}}} & TrojanSAINT~\\cite{{lashen2023}} & {t.PR_AUC.mean():.3f} & "
                   f"{t.TPR.mean():.3f} & {t.TNR.mean():.3f} & {t.P.mean():.3f} \\\\")
    ts_rows.append(f" & \\textbf{{SAFE}} & {pm(ps.PR_AUC)} & {pm(ps.R)} & {pm(ps.TNR)} & {pm(ps.P)} \\\\")
    ts_rows.append("\\midrule")
    NUM.append(f"TrojanSAINT {lab}: PR-AUC {t.PR_AUC.mean():.3f} TPR {t.TPR.mean():.3f} TNR {t.TNR.mean():.3f} "
               f"P {t.P.mean():.3f} | SAFE PR-AUC {ps.PR_AUC.mean():.3f} TPR {ps.R.mean():.3f} TNR {ps.TNR.mean():.3f} "
               f"P {ps.P.mean():.3f}")
if ts_rows:
    ts_rows[-1] = "\\bottomrule"
    tex("trojansaint", "\\begin{tabular}{llcccc}\n\\toprule\nHeld-out circuit & Method & PR-AUC & TPR (recall) & TNR "
        "& Precision \\\\\n\\midrule\n" + "\n".join(ts_rows) + "\n\\end{tabular}\n")

# ------------------------------------------------------------------ sanity checks
sh = pd.read_csv(f"{R}/2_sanity_checks/check1_shuffled_labels.csv")
im = pd.read_csv(f"{R}/2_sanity_checks/check2_feature_importance.csv")
lfo = lf[lf.idea == "2 asset orphan"].set_index("design").PR_AUC
rows = []
for d in AES_ORDER:
    s = sh[sh.held_out == d].iloc[0]
    i = im[im.held_out == d].iloc[0]
    rows.append(f"{d.replace('AES-', '')} & {s.chance:.3f} & {s.PR_AUC:.3f} & {lfo[d]:.3f} & "
                + " & ".join(f"{max(i[f'd_PR_AUC_{k}'], 0):.3f}" for k in ["struct", "sym", "flow", "con"]) + " \\\\")
rows.append("\\midrule\nMean & " + f"{sh.chance.mean():.3f} & {sh.PR_AUC.mean():.3f} & {lfo[AES_ORDER].mean():.3f} & "
            + " & ".join(f"{max(im[f'd_PR_AUC_{k}'].mean(), 0):.3f}" for k in ["struct", "sym", "flow", "con"]) + " \\\\")
tex("sanity", "\\begin{tabular}{lccccccc}\n\\toprule\n & & \\multicolumn{2}{c}{Shuffled labels} & \\multicolumn{4}{c}{PR-AUC drop, group permuted} \\\\\n"
    "\\cmidrule(lr){3-4}\\cmidrule(lr){5-8}\nTrojan & Chance & PR-AUC & Orphan rule & Struct. & Sym. & Flow & Contr. \\\\\n\\midrule\n"
    + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")
NUM.append(f"shuffled near chance (<0.1): {int((sh.PR_AUC < 0.1).sum())}/13; importance flow mean dPR {im.d_PR_AUC_flow.mean():.3f} dR {im.d_R_flow.mean():.3f}")

open(f"{P}/numbers_used_in_paper.txt", "w").write("\n".join(NUM) + "\n")
print("\n".join(NUM))
