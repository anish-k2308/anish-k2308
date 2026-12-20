"""Generate a LaTeX version of the report (latex/main.tex) from the same sources as build_report.js.
Run:  python3 build_latex.py   then   cd ../latex && pdflatex main && pdflatex main
"""
import json, os, re, shutil, struct

DIR = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(DIR, "..", "latex")
S = json.load(open(os.path.join(DIR, "survey.json")))
P = dict(name="NANCY SINGH", nameCase="Nancy Singh", roll="2501920700275", spec="Human Resource and Management",
         guide="DR. SANTOSH LAL", hod="VINEET SENGER", mentor="SHUBHAM PANDEY",
         session="Session 2025-27", title="AN ANALYSIS OF THE RECRUITMENT AND SELECTION PROCESS AT INDIAMART",
         titleCase="An Analysis of the Recruitment and Selection Process at IndiaMART")
TW = 8505  # text width in twips (same as the Word file)
IND = "1.25cm"

# ---------------------------------------------------------------- text helpers
def esc(t):
    t = t.replace("\\", r"\textbackslash{}")
    for a, b in [("&", r"\&"), ("%", r"\%"), ("$", r"\$"), ("#", r"\#"), ("_", r"\_"), ("{", r"\{"), ("}", r"\}"),
                 ("~", r"\textasciitilde{}"), ("^", r"\textasciicircum{}")]:
        t = t.replace(a, b)
    return t.replace(r"\textbackslash\{\}", r"\textbackslash{}")

def inl(t):
    parts = re.split(r"(https?://\S+?)(?=[.,;)]?(?:\s|$))", t)
    if len(parts) > 1:
        return "".join(r"\url{%s}" % p if i % 2 else inl(p) for i, p in enumerate(parts))
    out, last = [], 0
    for m in re.finditer(r"(\*\*[^*]+\*\*|\*[^*]+\*)", t):
        out.append(esc(t[last:m.start()]))
        inner = esc(m.group(0).strip("*"))
        out.append(r"\textbf{%s}" % inner if m.group(0).startswith("**") else r"\textit{%s}" % inner)
        last = m.end()
    out.append(esc(t[last:]))
    return "".join(out)

hl = lambda t: esc(t)
size = lambda hp: r"\fontsize{%g}{%g}\selectfont " % (hp / 2, hp / 2 * 1.2)

# ---------------------------------------------------------------- numbering
chap = 0; tcount = 0; fcount = 0
def tcap(cap):
    global tcount; tcount += 1
    return r"{Table %s.%d: %s}" % (chap, tcount, inl(cap))
def fcap(cap):
    global fcount; fcount += 1
    return r"{Figure %s.%d: %s}" % (chap, fcount, inl(cap))
src = lambda t: r"{%s}" % inl(t)

def png_w(path):
    with open(path, "rb") as f: f.read(16); w, h = struct.unpack(">II", f.read(8)); return w, h
def img(file, px):
    return (file, "%.2fin" % (px / 96))

# ---------------------------------------------------------------- tables
def table(rows, widths, size_hp=22, left=False, center_first=False, bold_last=False, shade=True):
    total = sum(widths); cols = []
    for j, w in enumerate(widths):
        kind = "L" if ((j == 0 and not center_first) or left) else "C"
        cols.append("%s{%.3f}" % (kind, int(w / total * 1000) / 1000))
    lines = [size_hp, r"\begin{tabular}{|" + "|".join(cols) + "|}", r"\hline"]
    for i, r in enumerate(rows):
        cells = []
        for c in r:
            cell = r"\newline ".join(inl(x) for x in str(c).split("<br>"))
            if i == 0 or (bold_last and i == len(rows) - 1): cell = r"\textbf{%s}" % cell
            cells.append(cell)
        lines.append((r"\rowcolor{headblue}" if i == 0 and shade else "") + " & ".join(cells) + r" \\ \hline")
    lines.append(r"\end{tabular}")
    return lines

def wrap_block(caption_line, table_lines, source_line=None):
    size_hp = table_lines[0]
    cap = caption_line or "{}"
    srcs = source_line or "{}"
    return ["", r"\begin{reporttable}%s%s{%g}" % (cap, srcs, size_hp / 2)] + table_lines[1:] + [r"\end{reporttable}", ""]

def auto_widths(n, first=None):
    if n == 1: return [TW]
    f = round(TW * (first or (0.6 if n == 2 else 0.5 if n == 3 else 0.36)))
    rest = (TW - f) // (n - 1); ws = [f] + [rest] * (n - 1); ws[0] += TW - sum(ws); return ws

# ---------------------------------------------------------------- survey blocks
pct = lambda v: "%.2f" % (v / S["N"] * 100)
def figure(file, px, capline):
    f, w = img(file, px)
    return ["", r"\reportfigure{%s}{%s}%s" % (f, w, capline), ""]

QW = int(os.environ.get("QW", 360))
LIKERT_KEYS = {"q9", "q10", "q11", "q12", "q19", "q15", "q16"}
def q_block(key):
    q = S["questions"][key]
    if key in LIKERT_KEYS:  # counts for these appear in the weighted mean table (Table 4.x)
        return figure("charts/%s.png" % key, QW, fcap(q["title"]))
    rows = [["Response", "No. of Respondents", "Percentage (%)"]]
    rows += [[l, v, pct(v)] for l, v in zip(q["labels"], q["values"])] + [["Total", S["N"], "100.00"]]
    out = wrap_block(tcap(q["title"]), table(rows, [4305, 2100, 2100], bold_last=True),
                     src("Source: Primary data collected through questionnaire (N = 120)"))
    return out + figure("charts/%s.png" % key, QW, fcap(q["title"]))

def h_block(h):
    r = S["hyp"][h]; out = []
    tot = [sum(x) for x in r["obs"]]; colT = [sum(x[j] for x in r["obs"]) for j in range(len(r["cols"]))]
    rows = [[r["var"]] + r["cols"] + ["Total"]] + [[n] + r["obs"][i] + [tot[i]] for i, n in enumerate(r["rows"])] + [["Total"] + colT + [S["N"]]]
    out += wrap_block(tcap("Observed Frequencies: %s vs. Overall Satisfaction" % r["var"]), table(rows, auto_widths(5, 0.32), bold_last=True),
                      src("Source: Primary data (cross-tabulation of questionnaire responses)"))
    crit = {2: 5.991, 6: 12.592, 4: 9.488, 3: 7.815}[r["dof"]]
    rows = [["Statistic", "Value"], ["Calculated χ² value", "%.3f" % r["chi"]], ["Degrees of freedom (r-1)(c-1)", r["dof"]],
            ["Table value of χ² at 5% level", crit], ["p-value", "< 0.001" if r["p"] < 0.001 else "%.4f" % r["p"]],
            ["Decision", "Reject H0 (significant)" if r["p"] < 0.05 else "Fail to reject H0 (not significant)"]]
    out += wrap_block(tcap("Chi-Square Test Result for %s" % h), table(rows, auto_widths(2, 0.6)),
                      src("Source: Computed by the researcher (Pearson's chi-square test of independence)"))
    return out

def x_block(k):
    r = S["x"][k]; rows = [[r["var"]] + r["cols"] + ["Total"]]
    for i, n in enumerate(r["rows"]):
        t = sum(r["obs"][i]); rows.append([n] + ["%d (%.1f%%)" % (v, v / t * 100) for v in r["obs"][i]] + [t])
    ct = [sum(x[j] for x in r["obs"]) for j in range(len(r["cols"]))]
    rows.append(["Total"] + ["%d (%.1f%%)" % (v, v / S["N"] * 100) for v in ct] + [S["N"]])
    out = wrap_block(tcap(r["title"]), table(rows, auto_widths(len(r["cols"]) + 2, 0.3), bold_last=True),
                     src("Source: Primary data; figures in brackets are row percentages"))
    out += figure("charts/%s.png" % k, 420, fcap(r["title"]))
    return out

def likert_block():
    keys = ["q9", "q10", "q11", "q12", "q19", "q15", "q16"]
    ranked = sorted(keys, key=lambda k: -S["likert"][k])
    rows = [["Statement", "SA / HS (5)", "A / S (4)", "N (3)", "D (2)", "SD / HD (1)", "Mean", "Rank"]]
    for k in keys:
        q = S["questions"][k]; rows.append([q["title"]] + q["values"] + ["%.2f" % S["likert"][k], ranked.index(k) + 1])
    out = wrap_block(tcap("Weighted Mean Scores of Perception Statements"), table(rows, [2805, 750, 750, 750, 750, 750, 1000, 950], size_hp=20),
                     src("Weighted mean = Σ(f × w) / N, where w = 5 for Strongly Agree/Highly Satisfied … 1 for Strongly Disagree/Highly Dissatisfied"))
    out += figure("charts/likert_summary.png", 540, fcap("Distribution of Responses on Perception Statements"))
    return out

def demo_block():
    rows = [["Variable", "Category", "No. of Respondents", "Percentage (%)"]]
    for k, name in [("q1", "Gender"), ("q2", "Age"), ("q3", "Qualification"), ("q4", "Department"), ("q5", "Length of service")]:
        q = S["questions"][k]
        for i, l in enumerate(q["labels"]): rows.append([name if i == 0 else "", l, q["values"][i], pct(q["values"][i])])
    return wrap_block(tcap("Demographic Profile of Respondents"), table(rows, [1900, 3605, 1500, 1500], size_hp=20),
                      src("Source: Primary data collected through questionnaire (N = 120)"))

# ---------------------------------------------------------------- markdown -> latex
TOC = []
def parse(md, noind=False):
    global chap, tcount, fcount
    out = []; lines = md.split("\n"); i = 0
    def flush_list(kind, items):
        if kind == "bul":
            out.append(r"\begin{itemize}" + "\n" + "\n".join(r"\item " + x for x in items) + "\n" + r"\end{itemize}")
        else:
            out.append(r"\begin{enumerate}" + "\n" + "\n".join(r"\item[%s.] %s" % (n, x) for n, x in items) + "\n" + r"\end{enumerate}")
    while i < len(lines):
        l = lines[i]
        if not l.strip() or l.startswith("%%"): i += 1; continue
        if l.startswith("- "):
            items = []
            while i < len(lines) and lines[i].startswith("- "): items.append(inl(lines[i][2:])); i += 1
            flush_list("bul", items); continue
        if re.match(r"^\d+\. ", l):
            items = []
            while i < len(lines) and re.match(r"^\d+\. ", lines[i]):
                m = re.match(r"^(\d+)\. (.*)$", lines[i]); items.append((m.group(1), inl(m.group(2)))); i += 1
            flush_list("num", items); continue
        if l.startswith("@CHAPTER "):
            n, t = l[9:].split("|"); chap = int(n); tcount = fcount = 0; TOC.append([1, t, "ch%s" % n])
            out += ["", "%% " + "=" * 70, "%%  CHAPTER %s: %s" % (n, t), "%% " + "=" * 70, r"\mychapter{%s}{%s}{ch%s}" % (n, inl(t), n), ""]
        elif l.startswith("@UNNUM "):
            t = l[7:]; TOC.append([1, t, "ch" + re.sub(r"\W", "", t)]); chap = "A"; tcount = fcount = 0
            out += ["", "%% " + "=" * 70, "%%  " + t, "%% " + "=" * 70, r"\myunnum{%s}{ch%s}" % (inl(t), re.sub(r"\W", "", t)), ""]
        elif l.startswith("### "):
            num, rest = l[4:].split(" ", 1); TOC.append([3, l[4:], ""])
            out += ["", r"\mysubsection{%s}{%s}" % (num, inl(rest))]
        elif l.startswith("## "):
            t = l[3:]; TOC.append([2, t, ""])
            if re.match(r"^\d", t): num, rest = t.split(" ", 1); out.append(r"\mysection{%s}{%s}" % (num, inl(rest.upper())))
            else: out.append(r"\mysectionun{%s}" % inl(t.upper()))
        elif l.startswith("#### "):
            out.append(r"\myminor{%s}" % inl(l[5:]))
        elif l.startswith("TABLE:"):
            spec = l[6:].split("||"); cap = spec[0].strip(); o = json.loads(spec[1]) if len(spec) > 1 else {}
            rows = []; i += 1
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in re.sub(r"^\||\|$", "", lines[i]).split("|")]); i += 1
            sline = None
            if i < len(lines) and lines[i].startswith("SOURCE:"): sline = src(lines[i][7:].strip()); i += 1
            ws = o.get("w") or auto_widths(len(rows[0]), o.get("first"))
            blk = wrap_block(tcap(cap), table(rows, ws, size_hp=o.get("size", 22), left=o.get("left", False)), sline)
            prev_is_heading = bool(out) and out[-1].lstrip().startswith((r"\mysection", r"\mysubsection", r"\myminor", r"\mychapter"))
            if o.get("float", not prev_is_heading) and not o.get("inline"):
                blk = ["", r"\begin{table}[!htbp]"] + blk[1:-1] + [r"\end{table}", ""]
            out += blk
            continue
        elif l.startswith("FIG:"):
            f, cap, *wpx = l[4:].split("|")
            blk = figure(f.strip(), int(wpx[0]) if wpx else 520, fcap(cap.strip()))
            if len(wpx) > 1 and wpx[1].strip() == "float": blk = ["", r"\begin{figure}[!htbp]"] + blk[1:-1] + [r"\end{figure}", ""]
            out += blk
        elif l.startswith("@Q "): out += q_block(l[3:].strip())
        elif l.startswith("@H "): out += h_block(l[3:].strip())
        elif l.startswith("@X "): out += x_block(l[3:].strip())
        elif l.startswith("@LIKERT"): out += likert_block()
        elif l.startswith("@DEMO"): out += demo_block()
        elif l.startswith("@PB"): out.append(r"\clearpage")
        elif l.startswith("> "): out.append(r"\myquote{%s}" % inl(l[2:]))
        elif l.startswith("INTERP:"): out.append(r"\interp{" + inl(l[7:].strip()) + "}\n")
        else: out.append(inl(l) + "\n")
        i += 1
    return out

# ---------------------------------------------------------------- front matter
def center(t, hp, bold=False, italic=False, after=6, hlt=False):
    s = inl(t) if not hlt else hl(t)
    if bold: s = r"\textbf{%s}" % s
    if italic: s = r"\textit{%s}" % s
    return r"{\centering %s%s\par}\vspace{%gpt}" % (size(hp), s, after)

def front():
    L = []
    def logo(t, al="center"):
        f, w = ("gl_bajaj_logo", "32mm") if "College" in t else ("aktu_logo", "40mm")
        box = r"\IfFileExists{%s}{\includegraphics[width=%s]{%s}}{\fbox{\parbox[c][%s][c]{%s}{\centering\small\textit{%s}}}}" % (f + ".png", w, f, w, w, t)
        return (r"{\centering " if al == "center" else r"{\raggedright ") + box + r"\par}\vspace{10pt}"
    # cover
    L += [r"\begin{titlepagebody}", logo("[College logo]"),
          center("G.L. BAJAJ INSTITUTE OF TECHNOLOGY AND MANAGEMENT", 26, bold=True, after=18),
          center("SUMMER INTERNSHIP PROJECT REPORT", 26, bold=True, after=12), center("On", 24, after=12),
          center(P["title"], 28, bold=True, after=18),
          center("TOWARDS THE PARTIAL FULFILLMENT FOR THE AWARD OF DEGREE OF", 22, bold=True, italic=True, after=6),
          center("MASTER OF BUSINESS ADMINISTRATION (MBA)", 28, bold=True, after=3),
          center("(DR. APJ ABDUL KALAM TECHNICAL UNIVERSITY, Lucknow, Uttar Pradesh)", 20, bold=True, italic=True, after=18),
          logo("[AKTU logo]"), center("By", 24, after=10),
          r"{\centering %s\textbf{%s}\par}\vspace{6pt}" % (size(28), hl(P["name"])),
          r"{\centering %s\textbf{%s}\par}\vspace{6pt}" % (size(24), esc(P["roll"])),
          center(P["session"], 24, bold=True, after=12), center("Under the Supervision of", 24, after=6),
          r"{\centering %s\textbf{%s}\par}" % (size(24), hl(P["guide"])), r"\end{titlepagebody}", r"\clearpage"]
    # declaration
    L += [center("DECLARATION", 28, bold=True, after=24),
          inl("I hereby declare that the internship report entitled “%s” is an original work carried out by me during my internship period at IndiaMART. This report has been prepared in partial fulfilment of the academic requirements of my course and has not been submitted to any other University or Institute for the award of any degree or diploma." % P["titleCase"]) + r"\par",
          inl("I affirm that the information, data, and analysis presented in this report are based on the knowledge and experience gained during my internship at IndiaMART. Wherever information has been obtained from secondary sources, due acknowledgment has been given. All the facts, figures, and interpretations are true to the best of my knowledge and have not been manipulated.") + r"\par",
          inl("I further declare that this report is free from plagiarism. In case of any discrepancy or issue regarding the originality of the work, I shall be solely responsible and answerable.") + r"\par",
          r"\vspace{24pt}{\setlength{\parskip}{0pt}\noindent Name: \textbf{%s}\par\noindent Roll No. \textbf{%s}\par\noindent Specialization: \textbf{%s}\par}" % (esc(P["nameCase"]), esc(P["roll"]), esc(P["spec"])),
          r"\vspace{48pt}\noindent\textbf{(Candidate Signature)}\par", r"\clearpage"]
    # certificate
    it = lambda t, b=False: (r"\textit{\textbf{%s}}" if b else r"\textit{%s}") % inl(t)
    L += [logo("[College logo]", "left"),
          r"{\leftskip=3cm\noindent{\fontsize{16}{19}\selectfont\textbf{G.L. BAJAJ}}\par\noindent\textbf{\textit{INSTITUTE OF TECHNOLOGY \& MANAGEMENT}}\par}\vspace{24pt}",
          center("CERTIFICATE", 28, bold=True, after=24),
          r"{\centering\fontsize{13}{26}\selectfont " + it("This is to certify that ") + r"\textit{\textbf{%s (Roll No: %s)}}" % (esc(P["name"]), esc(P["roll"]))
          + it(" has undertaken this project titled “") + it(P["title"], True) + it("” for the partial fulfilment of the award of ")
          + it("Master of Business Administration", True) + it(" degree from Dr. A P J Abdul Kalam Technical University, Lucknow (U. P.).") + r"\par}",
          r"\vspace{12pt}\noindent{\fontsize{13}{16}\selectfont " + it("I wish him/her all the best for his/her bright future ahead.") + r"}\par",
          r"\vspace{12pt}\noindent\textbf{Date:}\par\vspace{48pt}",
          r"{\leftskip=7.6cm\noindent\textbf{Project Supervisor}\par\noindent\textbf{Department of Management Studies}\par\vspace{60pt}\noindent\textbf{Dean of Department}\par\noindent\textbf{Department of Management Studies}\par}",
          r"\clearpage"]
    # company certificate
    # acknowledgement
    ack = [["I would like to thank G.L. Bajaj Institute of Technology and Management for introducing Summer Internship as a part of the curriculum. This has enabled the students to gain hands-on training in the field of their interest and also know about the company they have worked for."],
           ["I would like to express my sincere thanks to my faculty guide ", {"t": P["guide"]}, " for giving me encouragement, enthusiasm and invaluable assistance in preparing the project."],
           ["I would also like to extend my sincere thanks to my industry guide ", {"t": P["mentor"]}, " at IndiaMART for helping me gain an experience full of knowledge and valuable insights into recruitment and selection in the industry."],
           ["Last but not the least, I would like to express my sincere thanks to all the employees of IndiaMART who responded to my questionnaire and to all the other members who helped me in preparing this report and provided valuable insights related to the company."],
           ["I am using this opportunity to express my gratitude to ", {"t": P["hod"]}, " (Head of Department) who supported me throughout the course and constantly reviewed my work and provided guidance for this MBA project."]]
    L += [center("ACKNOWLEDGEMENT", 28, bold=True, after=24)]
    for p in ack: L.append("".join(inl(x) if isinstance(x, str) else r"\textbf{%s}" % hl(x["t"]) for x in p) + r"\par")
    L += [r"\vspace{24pt}\noindent\textbf{%s}\par" % hl(P["name"]), r"\clearpage"]
    return L

def toc_block():
    chapters = []
    for lvl, text, key in TOC:
        if lvl == 1: chapters.append({"title": re.sub(r"^CHAPTER \d+: ", "", text), "key": key, "subs": []})
        elif lvl == 2 and chapters and re.match(r"^\d", text): chapters[-1]["subs"].append(text)
    tc = lambda t: re.sub(r"(^|[\s&(])\w", lambda m: m.group(0).upper(), t.lower()).replace(" And ", " and ")
    L = [center("TABLE OF CONTENTS", 28, bold=True, after=18), r"{\renewcommand{\arraystretch}{1.15}\fontsize{12}{14}\selectfont",
         r"\begin{tabular}{|>{\centering\arraybackslash}m{1.2cm}|>{\raggedright\arraybackslash}m{9.3cm}|>{\centering\arraybackslash}m{2.3cm}|}\hline",
         r"\textbf{S. No.} & \multicolumn{1}{c|}{\textbf{Topics}} & \textbf{Page No.} \\ \hline"]
    keys = [c["key"] for c in chapters]
    for i, c in enumerate(chapters):
        subs = "".join(r"\newline\hspace*{0.5cm}" + inl(s) for s in c["subs"])
        end = r"\getpagerefnumber{%s}-1" % keys[i + 1] if i + 1 < len(keys) else r"\getpagerefnumber{LastPage}"
        rng = r"\pagerange{\getpagerefnumber{%s}}{\numexpr %s\relax}" % (c["key"], end)
        L.append(r"\textbf{%d.} & \vspace{3pt}\textbf{%s}%s\vspace{3pt} & \textbf{%s} \\ \hline" % (i + 1, inl(tc(c["title"])), subs, rng))
    L += [r"\end{tabular}}", r"\clearpage"]
    return L

# ---------------------------------------------------------------- assemble
md = open(os.path.join(DIR, os.environ.get("SRC", "content_82/all.md"))).read()
exec_sum = parse(open(os.path.join(DIR, "front", "executive_summary_82.md")).read())
body = parse(md)

PREAMBLE = r"""\documentclass[12pt,a4paper]{article}
% ---------------------------------------------------------------------------
% Summer Internship Project Report -- An Analysis of the Recruitment and
% Selection Process at IndiaMART.
%
% HOW TO EDIT (Overleaf)
%  * Upload main.tex together with the charts/ folder (all figures are PNGs there).
%  * Compiler: pdfLaTeX. Recompile twice so the Table of Contents page ranges update.
%  * Logos: upload gl_bajaj_logo.png and aktu_logo.png (same folder as main.tex).
%    Until they are uploaded, an empty box is shown in their place.
%  * Headings:  \mychapter{n}{TITLE}{label}, \mysection{1.1}{TITLE}, \mysubsection{1.1.1}{Title}
%  * Tables:    \begin{reporttable}{caption}{source}{font size} \begin{tabular}{|L{0.35}|C{0.65}|} ...
%               L{x}/C{x} = left/centred column taking fraction x of the width.
%  * Figures:   \reportfigure{charts/q6.png}{4.17in}{Figure 4.2: caption}
%  * Each chart's analysis paragraph: \interp{text}
% ---------------------------------------------------------------------------
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage{mathptmx}                 % Times for maths symbols
\usepackage{tgtermes}                 % Times New Roman (TeX Gyre Termes) for all text
\usepackage[top=25mm,bottom=25mm,left=35mm,right=25mm,footskip=10mm]{geometry}
\usepackage{graphicx,array,colortbl,xcolor,setspace,enumitem,fancyhdr,eso-pic,refcount,lastpage,amssymb,newunicodechar,ragged2e,soul,xurl}
\urlstyle{same}
\emergencystretch=3em
\definecolor{headblue}{HTML}{D9E2F3}
\definecolor{barblue}{HTML}{2E75B6}
\newunicodechar{☐}{$\square$}
\newunicodechar{✓}{\checkmark}
\newunicodechar{×}{\ensuremath{\times}}
\newunicodechar{÷}{\ensuremath{\div}}
\newunicodechar{²}{\textsuperscript{2}}
\newunicodechar{₁}{\textsubscript{1}}
\newunicodechar{₂}{\textsubscript{2}}
\newunicodechar{₃}{\textsubscript{3}}
\newunicodechar{χ}{\ensuremath{\chi}}
\newunicodechar{Σ}{\ensuremath{\Sigma}}
\newunicodechar{−}{\ensuremath{-}}
\newunicodechar{…}{\ldots}
% Indian rupee sign drawn from an R with two bars (pdfLaTeX fonts have no glyph for it)
\newunicodechar{₹}{\mbox{\rlap{\raisebox{0.62ex}{\rule{0.55em}{0.07ex}}}\rlap{\raisebox{0.40ex}{\rule{0.55em}{0.07ex}}}\kern0.12em\raisebox{-0.02ex}{\scalebox{0.9}[1]{R}}}}

% ---- page border around the text area (as in the reference report) ----
\AddToShipoutPictureBG{\AtPageLowerLeft{%
  \setlength{\unitlength}{1mm}%
  \linethickness{0.6pt}%
  \put(28,12){\framebox(164,267){}}}}

% ---- footer: page number in the middle ----
\pagestyle{fancy}\fancyhf{}
\renewcommand{\headrulewidth}{0pt}
\fancyfoot[C]{\thepage}
\fancypagestyle{plain}{\fancyhf{}\fancyfoot[C]{\thepage}}

\setlength{\parindent}{0pt}
\setlength{\JustifyingParindent}{0pt}   % no first-line indent in justified paragraphs
\setlength{\parskip}{6pt}
\onehalfspacing
\justifying
% lists line up with the indented body text of each chapter
\setlist{before={\endgraf\setlength{\leftmargin}{\dimexpr\leftskip+1cm\relax}\leftskip=0pt}}
\setlist[itemize]{itemsep=2pt,topsep=4pt,label=\textbullet}
\setlist[enumerate]{itemsep=2pt,topsep=4pt}

% ---- headings ----
\newcommand{\mychapter}[3]{\clearpage\label{#3}{\leftskip=0pt\centering\fontsize{16}{20}\selectfont\textbf{CHAPTER -- #1}\\\textbf{#2}\par}\vspace{18pt}\setlength{\leftskip}{\bodyindent}}
\newcommand{\myunnum}[2]{\clearpage\label{#2}{\leftskip=0pt\centering\fontsize{14}{18}\selectfont\textbf{#1}\par}\vspace{18pt}\setlength{\leftskip}{0pt}}
\newcommand{\mysection}[2]{\par\addvspace{12pt}{\singlespacing\noindent\hspace*{-\bodyindent}\makebox[\bodyindent][l]{\textbf{#1}}\textbf{#2}\par}\nopagebreak\vspace{4pt}}
\newcommand{\mysectionun}[1]{\par\addvspace{12pt}{\singlespacing\noindent\textbf{#1}\par}\nopagebreak\vspace{4pt}}
\newcommand{\mysubsection}[2]{\par\addvspace{8pt}{\singlespacing\noindent\hspace*{-\bodyindent}\makebox[\bodyindent][l]{\textbf{#1}}\textbf{#2}\par}\nopagebreak\vspace{4pt}}
\newcommand{\myminor}[1]{\par\addvspace{6pt}{\singlespacing\noindent\textbf{\textit{#1}}\par}\nopagebreak}
\newcommand{\myquote}[1]{\par{\singlespacing\leftskip=\dimexpr\bodyindent+1.5cm\relax\rightskip=1.5cm\noindent\textit{#1}\par}}
\newlength{\bodyindent}\setlength{\bodyindent}{1.25cm}
% ---- captions & sources ----
\newcommand{\tcap}[1]{{\centering\singlespacing\textbf{#1}\par}\vspace{4pt}}
\newcommand{\fcap}[1]{{\centering\singlespacing\textbf{#1}\par}\vspace{8pt}}
\newcommand{\srcline}[1]{{\singlespacing\fontsize{10}{12}\selectfont\textit{#1}\par}}
% ---- page range helper for the table of contents ----
\newcommand{\twod}[1]{\ifnum#1<10 0\fi\number#1}
\newcommand{\pagerange}[2]{\ifnum\numexpr#2\relax>\numexpr#1\relax\twod{#1}\ --\ \twod{\numexpr#2\relax}\else\twod{#1}\fi}
% ---- column types for tables: L{fraction} = left aligned, C{fraction} = centred ----
\newcolumntype{L}[1]{>{\raggedright\arraybackslash}p{\dimexpr#1\linewidth-2\tabcolsep-1.3\arrayrulewidth\relax}}
\newcolumntype{C}[1]{>{\centering\arraybackslash}p{\dimexpr#1\linewidth-2\tabcolsep-1.3\arrayrulewidth\relax}}
% ---- \begin{reporttable}{caption}{source}{font size in pt} ... \end{reporttable} ----
\newenvironment{reporttable}[3]{\par\begingroup\leftskip=0pt\noindent\begin{minipage}{\textwidth}\centering
  \def\tablesource{#2}\tcap{#1}\fontsize{#3}{\dimexpr #3pt*6/5\relax}\selectfont\renewcommand{\arraystretch}{1.25}}
  {\par\raggedright\ifx\tablesource\empty\else\srcline{\tablesource}\fi\end{minipage}\par\endgroup\medskip}
% ---- \reportfigure{image file}{width}{caption} ----
\newcommand{\reportfigure}[3]{\par\begingroup\leftskip=0pt\noindent\begin{minipage}{\textwidth}\centering
  \includegraphics[width=#2]{#1}\par\fcap{#3}\end{minipage}\par\endgroup}
% ---- \interp{text}: "Interpretation:" paragraph under each chart ----
\newcommand{\interp}[1]{\textbf{Interpretation:} #1\par}
\newenvironment{titlepagebody}{\singlespacing\vspace*{0pt}}{}
\setlength{\fboxsep}{1.5pt}

\begin{document}
"""
L = [PREAMBLE] + front() + toc_block()
L += [r"{\centering\fontsize{14}{18}\selectfont\textbf{EXECUTIVE SUMMARY}\par}\vspace{18pt}"] + exec_sum
L += body + [r"\end{document}"]
os.makedirs(os.path.join(OUT, "charts"), exist_ok=True)
for f in os.listdir(os.path.join(DIR, "charts")):
    shutil.copy(os.path.join(DIR, "charts", f), os.path.join(OUT, "charts", f))
open(os.path.join(OUT, "main.tex"), "w").write("\n".join(L) + "\n")
print("wrote", os.path.join(OUT, "main.tex"))
