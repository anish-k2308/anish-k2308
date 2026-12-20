"""Survey data, charts and chi-square tests for the IndiaMART R&S report.
REPLACE the numbers below with your own questionnaire responses, then re-run:
    python3 survey_data.py && node build_report.js
"""
import json, os, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import chi2_contingency

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "charts")
N = 120
LIK = ["Strongly Agree", "Agree", "Neutral", "Disagree", "Strongly Disagree"]
Q = {
 "q1": ("Gender of Respondents", ["Male", "Female"], [74, 46]),
 "q2": ("Age Group of Respondents", ["18-22 years", "23-27 years", "28-32 years", "33 years & above"], [22, 61, 25, 12]),
 "q3": ("Educational Qualification", ["Graduate", "Post-Graduate (MBA/PGDM/M.Com)", "Diploma / 12th", "Others"], [58, 44, 10, 8]),
 "q4": ("Department / Function", ["Field Sales", "Client Servicing / Tele-sales", "Customer Support", "Technology / Product", "Corporate (HR, Finance, Mktg.)"], [46, 34, 16, 12, 12]),
 "q5": ("Length of Service at IndiaMART", ["Less than 6 months", "6-12 months", "1-2 years", "More than 2 years"], [28, 36, 34, 22]),
 "q6": ("Source Through Which Respondents Learnt of the Vacancy", ["Job portals (Naukri, LinkedIn, Indeed)", "Employee referral", "Campus placement", "Placement consultancy", "IndiaMART careers page", "Walk-in drive"], [38, 30, 22, 14, 10, 6]),
 "q7": ("Time Taken from Application to Offer", ["Within 1 week", "1-2 weeks", "2-4 weeks", "More than 4 weeks"], [41, 46, 24, 9]),
 "q8": ("Number of Selection Rounds Faced", ["1-2 rounds", "3 rounds", "4 rounds", "5 or more rounds"], [13, 52, 41, 14]),
 "q9": ("The Job Description Shared Was Clear and Complete", LIK, [34, 48, 21, 12, 5]),
 "q10": ("HR Communication During the Process Was Timely", LIK, [29, 47, 24, 14, 6]),
 "q11": ("Interviewers Were Competent and Fair", LIK, [36, 52, 19, 9, 4]),
 "q12": ("Selection Tools (Tests, Role-play) Were Relevant to the Job", LIK, [31, 50, 23, 11, 5]),
 "q13": ("Selection Stage Perceived as Most Effective", ["Interview with Branch/Regional Manager", "Role-play / sales pitch", "HR interview", "Aptitude / online test", "Group discussion"], [44, 32, 18, 16, 10]),
 "q14": ("Actual Job Matched the Role Described at Hiring", ["Fully", "Mostly", "Partially", "Not at all"], [39, 45, 26, 10]),
 "q15": ("Satisfaction with Induction and Onboarding", ["Highly Satisfied", "Satisfied", "Neutral", "Dissatisfied", "Highly Dissatisfied"], [30, 50, 22, 13, 5]),
 "q16": ("Overall Satisfaction with the Recruitment and Selection Process", ["Highly Satisfied", "Satisfied", "Neutral", "Dissatisfied", "Highly Dissatisfied"], [28, 54, 21, 12, 5]),
 "q17": ("Main Challenge Faced During the Process", ["Delay in feedback / results", "Unclear salary & incentive structure", "Too many rounds / long process", "Unclear job role", "Rescheduling of interviews"], [34, 27, 22, 21, 16]),
 "q18": ("Willingness to Refer a Friend to IndiaMART", ["Yes, definitely", "Maybe", "No"], [52, 46, 22]),
 "q19": ("Online Tests / Video Interviews Improved the Experience", LIK, [27, 45, 30, 13, 5]),
 "q20": ("Most Needed Improvement Suggested by Respondents", ["Faster feedback after each round", "Transparent CTC & incentive discussion", "More realistic job preview", "Fewer selection rounds", "Stronger onboarding"], [36, 28, 22, 20, 14]),
}
# Cross-tabs for hypotheses (rows must add up to the marginals above)
SAT_COLS = ["Satisfied", "Neutral", "Dissatisfied"]
H = {
 "H1": ("Source of Recruitment", ["Job portals", "Employee referral", "Campus placement", "Others"],
        [[24, 8, 6], [25, 3, 2], [15, 4, 3], [18, 6, 6]]),
 "H2": ("Realistic Job Preview", ["Fully / Mostly matched", "Partially / Not matched"],
        [[68, 10, 6], [14, 11, 11]]),
 "H3": ("Gender", ["Male", "Female"], [[50, 13, 11], [32, 8, 6]]),
}

# Additional descriptive cross-tabulations (rows must add up to the marginals above)
X = {
 "X1": ("Department vs. Realistic Job Preview", "Department", ["Field Sales", "Client Servicing / Tele-sales", "Customer Support", "Technology / Product", "Corporate"],
        ["Fully / Mostly matched", "Partially / Not matched"], [[28, 18], [23, 11], [13, 3], [10, 2], [10, 2]]),
 "X2": ("Source of Recruitment vs. Time to Offer", "Source", ["Job portals", "Employee referral", "Campus placement", "Others"],
        ["Within 2 weeks", "More than 2 weeks"], [[26, 12], [25, 5], [14, 8], [22, 8]]),
 "X3": ("Length of Service vs. Willingness to Refer", "Length of service", ["Less than 6 months", "6-12 months", "1-2 years", "More than 2 years"],
        ["Yes, definitely", "Maybe", "No"], [[14, 10, 4], [15, 14, 7], [13, 15, 6], [10, 7, 5]]),
}
def stacked(key, rows, cols, tab):
    colors = ["#1f5fae", "#7fb0e8", "#f2a27a"][:len(cols)]
    fig, ax = plt.subplots(figsize=(6.6, 0.6 * len(rows) + 1.3), dpi=200)
    for i, (r, vals) in enumerate(zip(rows[::-1], tab[::-1])):
        tot = sum(vals); left = 0
        for j, v in enumerate(vals):
            w = v / tot * 100
            ax.barh(i, w, left=left, color=colors[j], edgecolor="white", linewidth=1.5, height=0.6)
            if w > 7: ax.text(left + w / 2, i, f"{w:.0f}%", ha="center", va="center", fontsize=9, color="white" if j == 0 else INK)
            left += w
    ax.set_yticks(range(len(rows))); ax.set_yticklabels(rows[::-1], color=INK); ax.set_xlim(0, 100)
    ax.set_xlabel("% of respondents in each group", color=MUTED)
    from matplotlib.patches import Patch
    ax.legend([Patch(color=c) for c in colors], cols, ncol=len(cols), fontsize=9, loc="upper center", bbox_to_anchor=(0.4, -0.22), frameon=False)
    for sp in ["top", "right", "left"]: ax.spines[sp].set_visible(False)
    fig.tight_layout(); fig.savefig(f"{OUT}/{key}.png"); plt.close(fig)
BLUE = "#257de0"; INK = "#191919"; MUTED = "#666666"
plt.rcParams.update({"font.family": "Liberation Serif", "font.size": 12, "savefig.dpi": 400, "axes.linewidth": 1.0})

def bar(key, title, labels, vals):
    fig, ax = plt.subplots(figsize=(6.6, 0.55 * len(labels) + 1.0), dpi=200)
    y = range(len(labels))[::-1]
    ax.barh(list(y), vals, color=BLUE, height=0.6)
    for yi, v in zip(y, vals):
        ax.text(v + max(vals) * 0.015, yi, f"{v} ({v / N * 100:.1f}%)", va="center", color=INK, fontsize=11, fontweight="bold")
    ax.set_yticks(list(y)); ax.set_yticklabels(labels, color=INK, fontsize=12)
    ax.set_xlim(0, max(vals) * 1.3); ax.set_xlabel("Number of respondents", color=MUTED)
    for s in ["top", "right"]: ax.spines[s].set_visible(False)
    for s in ["left", "bottom"]: ax.spines[s].set_color("#bbbbbb")
    ax.tick_params(colors=MUTED); ax.tick_params(axis="y", labelcolor=INK); ax.xaxis.grid(True, color="#eeeeee"); ax.set_axisbelow(True)
    fig.tight_layout(); fig.savefig(f"{OUT}/{key}.png"); plt.close(fig)

def likert_summary(keys):
    cols = ["#1f5fae", "#7fb0e8", "#c8c8c8", "#f2a27a", "#c9502a"]
    fig, ax = plt.subplots(figsize=(6.8, 3.6), dpi=200)
    names = [Q[k][0] for k in keys]
    wrapped = ["\n".join(__import__("textwrap").wrap(n, 32)) for n in names]
    for i, k in enumerate(keys[::-1]):
        v = Q[k][2]; left = -(v[2] / 2 + v[3] + v[4])
        for j, seg in enumerate([v[4], v[3], v[2], v[1], v[0]]):
            ax.barh(i, seg / N * 100, left=left / N * 100, color=cols[4 - j], edgecolor="white", linewidth=1.5, height=0.6)
            left += seg
    ax.set_yticks(range(len(keys))); ax.set_yticklabels(wrapped[::-1], fontsize=9)
    ax.axvline(0, color="#888888", lw=0.8); ax.set_xlabel("% of respondents (left: disagree, right: agree)", color=MUTED)
    from matplotlib.patches import Patch
    ax.legend([Patch(color=c) for c in cols], LIK, ncol=5, fontsize=7.5, loc="upper center", bbox_to_anchor=(0.45, -0.18), frameon=False)
    for s in ["top", "right", "left"]: ax.spines[s].set_visible(False)
    fig.tight_layout(); fig.savefig(f"{OUT}/likert_summary.png"); plt.close(fig)

res = {"N": N, "questions": {}, "hyp": {}, "likert": {}}
for k, (t, l, v) in Q.items():
    assert sum(v) == N, (k, sum(v)); bar(k, t, l, v)
    res["questions"][k] = {"title": t, "labels": l, "values": v}
    if l == LIK or l[0] == "Highly Satisfied":
        mean = sum(x * w for x, w in zip(v, [5, 4, 3, 2, 1])) / N
        res["likert"][k] = round(mean, 2)
likert_summary(["q9", "q10", "q11", "q12", "q19"])
for h, (name, rows, tab) in H.items():
    chi, p, dof, exp = chi2_contingency(tab)
    res["hyp"][h] = {"var": name, "rows": rows, "cols": SAT_COLS, "obs": tab,
                     "exp": [[round(x, 2) for x in r] for r in exp], "chi": round(chi, 3), "p": round(p, 4), "dof": dof}
res["x"] = {}
for k, (t, var, rows, cols, tab) in X.items():
    assert sum(map(sum, tab)) == N, k; stacked(k, rows, cols, tab)
    res["x"][k] = {"title": t, "var": var, "rows": rows, "cols": cols, "obs": tab}
json.dump(res, open(os.path.join(os.path.dirname(OUT), "survey.json"), "w"), indent=1)
print(json.dumps({h: (r["chi"], r["p"], r["dof"]) for h, r in res["hyp"].items()}), res["likert"])
