"""Company-level figures: revenue trend and R&S process flow."""
import os, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["savefig.dpi"] = 400
from matplotlib.patches import FancyBboxPatch
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "charts")
plt.rcParams.update({"font.family": "Liberation Serif", "font.size": 11})
# Consolidated revenue from operations, Rs crore (IndiaMART annual reports / investor releases)
yrs = ["FY20", "FY21", "FY22", "FY23", "FY24", "FY25"]; rev = [639, 670, 753, 985, 1197, 1388]
fig, ax = plt.subplots(figsize=(6.4, 3.4), dpi=200)
ax.bar(yrs, rev, color="#257de0", width=0.55)
for x, v in zip(yrs, rev): ax.text(x, v + 25, f"{v:,}", ha="center", fontsize=10, color="#191919")
ax.set_ylabel("Rs. crore", color="#666666"); ax.set_ylim(0, 1600)
for s in ["top", "right"]: ax.spines[s].set_visible(False)
ax.yaxis.grid(True, color="#eeeeee"); ax.set_axisbelow(True); ax.tick_params(colors="#666666")
fig.tight_layout(); fig.savefig(f"{OUT}/revenue.png"); plt.close(fig)

steps = [("1. Manpower Requisition", "Business head raises\nheadcount need"),
         ("2. Job Analysis & JD", "Role, targets, CTC band,\nlocation approved"),
         ("3. Sourcing", "Portals, referrals, campus,\nconsultants, walk-ins"),
         ("4. Screening", "CV shortlisting &\ntelephonic screening"),
         ("5. Assessment", "Aptitude / communication\ntest, role-play"),
         ("6. Interviews", "Team/Branch Manager,\nRegional Manager, HR"),
         ("7. Offer & Verification", "CTC discussion, documents,\nbackground check"),
         ("8. Induction & Onboarding", "Product training,\nbuddy, probation")]
fig, ax = plt.subplots(figsize=(6.6, 5.6), dpi=200); ax.set_xlim(0, 10); ax.set_ylim(0, 10); ax.axis("off")
pos = [(0.3, 7.6), (5.2, 7.6), (5.2, 5.2), (0.3, 5.2), (0.3, 2.8), (5.2, 2.8), (5.2, 0.4), (0.3, 0.4)]
for (t, d), (x, y) in zip(steps, pos):
    ax.add_patch(FancyBboxPatch((x, y), 4.5, 1.8, boxstyle="round,pad=0.05,rounding_size=0.2", fc="#e8f1fc", ec="#257de0", lw=1.2))
    ax.text(x + 2.25, y + 1.3, t, ha="center", va="center", fontsize=11, fontweight="bold", color="#191919")
    ax.text(x + 2.25, y + 0.6, d, ha="center", va="center", fontsize=9.5, color="#333333")
arrows = [((4.85, 8.5), (5.2, 8.5)), ((7.45, 7.6), (7.45, 7.05)), ((5.2, 6.1), (4.85, 6.1)), ((2.55, 5.2), (2.55, 4.65)),
          ((4.85, 3.7), (5.2, 3.7)), ((7.45, 2.8), (7.45, 2.25)), ((5.2, 1.3), (4.85, 1.3))]
for a, b in arrows: ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="-|>", color="#555555", lw=1.4))
fig.tight_layout(); fig.savefig(f"{OUT}/process_flow.png"); plt.close(fig)

# Conceptual framework
fig, ax = plt.subplots(figsize=(6.8, 4.6), dpi=200); ax.set_xlim(0, 10); ax.set_ylim(0, 10); ax.axis("off")
def box(x, y, w, h, title, body, fc="#e8f1fc", ec="#257de0"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05,rounding_size=0.2", fc=fc, ec=ec, lw=1.2))
    ax.text(x + w / 2, y + h - 0.45, title, ha="center", va="center", fontsize=10.5, fontweight="bold", color="#191919")
    ax.text(x + w / 2, y + (h - 0.7) / 2, body, ha="center", va="center", fontsize=9, color="#333333")
box(0.1, 6.9, 3.6, 2.9, "Recruitment-stage factors", "Source of recruitment\nClarity of job description\nRealistic job preview")
box(0.1, 3.6, 3.6, 2.9, "Selection-stage factors", "Number of rounds\nRelevance of tools\nInterviewer fairness\nUse of technology")
box(0.1, 0.3, 3.6, 2.9, "Process-experience factors", "Time to offer\nTimeliness of communication\nand feedback")
box(4.6, 3.9, 2.4, 2.3, "Overall satisfaction", "with the recruitment &\nselection process", fc="#fff1e8", ec="#f47230")
box(7.7, 5.3, 2.2, 1.9, "Onboarding\nsatisfaction", "", fc="#e8f7ef", ec="#008a17")
box(7.7, 2.9, 2.2, 1.9, "Willingness\nto refer", "", fc="#e8f7ef", ec="#008a17")
for y in [8.35, 5.05, 1.75]: ax.annotate("", xy=(4.6, 5.05), xytext=(3.75, y), arrowprops=dict(arrowstyle="-|>", color="#555555", lw=1.3))
for y in [6.25, 3.85]: ax.annotate("", xy=(7.7, y), xytext=(7.0, 5.05), arrowprops=dict(arrowstyle="-|>", color="#555555", lw=1.3))
ax.text(5.8, 3.05, "Control variables: gender, department,\nlength of service", ha="center", va="top", fontsize=8.5, style="italic", color="#666666")
fig.tight_layout(); fig.savefig(f"{OUT}/framework.png"); plt.close(fig)
