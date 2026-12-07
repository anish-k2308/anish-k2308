"""Reorganise content_v1/*.md into the reference report's 7-chapter structure (content/*.md)."""
import re, os, glob
src = "\n".join(open(f).read() for f in sorted(glob.glob("content_v1/*.md")))
# split into blocks keyed by heading text (without number)
blocks, key, buf = {}, "_start", []
for line in src.split("\n"):
    m = re.match(r"^(@CHAPTER \d+\|.*|@UNNUM .*|#{2,3} [\d.]* ?(.*))$", line)
    if m:
        blocks[key] = "\n".join(buf).strip("\n"); buf = []
        key = line.split(" ", 1)[1] if line.startswith("@") else re.sub(r"^#{2,3} [\d.]+ ?", "", line).replace("## ", "").replace("### ", "")
    else: buf.append(line)
blocks[key] = "\n".join(buf).strip("\n")
used = set()
def B(k):
    used.add(k.replace("CHAPTER ", "")); return blocks.get(k, blocks.get(k.replace("CHAPTER ", ""), ""))
def demote(text):  # nothing nested inside these bodies except #### which stay
    return text
out = []
def ch(n, t): out.append(f"@CHAPTER {n}|{t}")
def h2(n, t, body=""): out.append(f"## {n} {t}"); body and out.append(body)
def h3(n, t, body=""): out.append(f"### {n} {t}"); body and out.append(body)

# ---------------- Chapter 1 ----------------
ch(1, "INTRODUCTION")
h2("1.1", "Introduction to the Study", """Human resources are the most valuable asset of any organisation, and the quality of its people is decided at the very first step of the employment relationship: recruitment and selection. Recruitment attracts a pool of suitable candidates, while selection chooses the most appropriate among them. When these processes work well, organisations gain employees who fit the job and the culture, perform better and stay longer. When they work poorly, organisations bear the cost of wrong hires, early attrition, repeated hiring and lost business.
IndiaMART InterMESH Limited is India’s largest online business-to-business (B2B) marketplace. Its business model depends on a large, customer-facing workforce of field sales executives, tele-sales and client servicing executives and customer support staff who acquire and retain paying suppliers. Because these roles are target-driven and hired in large numbers every year across many cities, the effectiveness of recruitment and selection has a direct impact on the company’s revenue, customer experience and costs.
This summer internship project report is based on the researcher’s internship with the Human Resource (Talent Acquisition) team of IndiaMART. The report studies the existing recruitment and selection process of the company, examines how employees who were hired through it perceive its clarity, speed, fairness and relevance, and identifies the challenges faced by candidates. Primary data was collected from employees through a structured questionnaire, and the results were analysed using percentage analysis, weighted mean scores and the chi-square test.
The study seeks to answer questions such as:
1. “How effective is the current recruitment and selection process at IndiaMART from the employees’ point of view?”
2. “Which stages of the process work well, and which create difficulties for candidates?”
3. “What improvements can make the process faster, more transparent and better at retaining new employees?”
The report helps in understanding how the theoretical concepts of human resource management are applied in a large, fast-growing Indian internet company.""")
h2("1.2", "Company Profile", B("Introduction to the Company"))
order = [("Company Origin and Foundation",)*2, ("Mission",)*2, ("Vision",)*2, ("Company Objectives",)*2, ("Company Products and Services", "Products and Services"),
         ("Financial Performance",)*2, ("Organisational Structure",)*2, ("Human Resource Department at IndiaMART",)*2,
         ("Key Job Roles Recruited at IndiaMART",)*2, ("HR Policies Relevant to Recruitment",)*2, ("SWOT Analysis of IndiaMART",)*2, ("Problems Faced by the Organisation",)*2]
for i, (k, t) in enumerate(order, 1): h3(f"1.2.{i}", t, B(k))
h2("1.3", "Industry Overview", B("Industry Overview"))
for i, k in enumerate(["Historical Industry Trend", "Current Industry Trends", "Economic State of the Industry", "Competitiveness of the Industry"], 1): h3(f"1.3.{i}", k, B(k))
h2("1.4", "Importance of the Study", B("Importance of the Study"))
h2("1.5", "Recruitment", "This section explains the concept of recruitment, its importance, the sources from which candidates are attracted, the factors that affect recruitment, and the role of technology and theory in understanding how candidates choose employers.")
for i, (k, t) in enumerate([("Meaning of Recruitment", "Concept of Recruitment"), ("Importance of Recruitment and Selection",)*2, ("Sources of Recruitment",)*2,
        ("Factors Affecting Recruitment and Selection",)*2, ("E-Recruitment and Artificial Intelligence in Hiring",)*2, ("Theories Related to Recruitment and Selection",)*2], 1): h3(f"1.5.{i}", t, B(k))
h2("1.6", "Selection", "Selection follows recruitment. This section explains the concept and steps of selection, the tests and interviews used, the process followed at IndiaMART, and how the effectiveness of recruitment and selection can be measured.")
for i, (k, t) in enumerate([("Meaning of Selection", "Concept of Selection"), ("Steps in the Selection Process",)*2, ("Types of Selection Tests",)*2, ("Types of Interviews",)*2,
        ("Recruitment and Selection Process at IndiaMART",)*2, ("Measuring Recruitment Effectiveness",)*2], 1): h3(f"1.6.{i}", t, B(k))
B("Introduction to the Study: Recruitment and Selection"); B("CHAPTER 1|INTRODUCTION"); B("_start")

# ---------------- Chapter 2 ----------------
ch(2, "LITERATURE REVIEW")
out.append(B("Introduction")); out.append(B("Review of Past Studies"))
h2("2.1", "Research Gap", B("Research Gap"))
for k in ["Summary of Literature in Tabular Form", "Conceptual Framework of the Study", "CHAPTER 2|LITERATURE REVIEW"]: B(k)

# ---------------- Chapter 3 ----------------
ch(3, "RESEARCH OBJECTIVE & METHODOLOGY AND LIMITATIONS")
h2("3.1", "Objective of the Study")
h3("3.1.1", "Research Problem", B("Define Research Problem"))
h3("3.1.2", "Objectives", B("Objectives of the Study"))
h2("3.2", "Research Design", B("Research Design"))
sd = "\n".join(f"#### {k}\n{B(k)}" for k in ["Population", "Sample Frame", "Sample Size", "Sampling Technique"])
h3("3.2.1", "Sample Design", sd); B("Sample Design")
h3("3.2.2", "Hypotheses of the Study", B("Formulation of Hypotheses"))
h3("3.2.3", "Tools and Techniques of Analysis", B("Tools and Techniques of Analysis"))
h2("3.3", "Data Collection Methods", "Both primary and secondary data were used in this study.")
h3("3.3.1", "Primary Data", B("Primary Data"))
h3("3.3.2", "Secondary Data", B("Secondary Data"))
q = B("Types of Questionnaire Used") + "\n" + "\n".join(f"#### {k}\n{B(k)}" for k in ["Design of the Questionnaire", "Types of Questions", "Pilot Testing", "Variables Studied"])
h3("3.3.3", "Questionnaire Design", q)
h3("3.3.4", "Data Collection Procedure", B("Data Collection Methodology"))
B("Types of Source of Data"); B("CHAPTER 3|RESEARCH METHODOLOGY"); B("CHAPTER 4|DEVELOPMENT OF QUESTIONNAIRE AND DATA COLLECTION")
h2("3.4", "Scope of Study", B("Scope of the Study"))
lim = B("Limitations of the Study") + "\n- Some respondents may have given socially desirable answers since the survey was conducted within the organisation."
h2("3.5", "Limitations", "Every research study has certain limitations. The major limitations of this study are:\n" + lim); B("Limitations of the Methodology")

# ---------------- Chapter 4 ----------------
ch(4, "DATA ANALYSIS & INTERPRETATIONS")
h2("4.1", "Data Analysis Tools", B("Data Analysis Tool"))
h2("4.2", "Data Analysis and Interpretation", B("Data Interpretation (Results and Findings)"))
for i, k in enumerate(["Part A: Demographic Profile of Respondents", "Part B: Analysis of the Recruitment and Selection Process", "Part C: Outcomes, Challenges and Suggestions",
                       "Weighted Mean Analysis of Perception Statements", "Cross-Tabulation Analysis", "Hypothesis Testing"], 1): h3(f"4.2.{i}", k, B(k))
B("CHAPTER 5|DATA ANALYSIS AND INTERPRETATION")

# ---------------- Chapter 5 ----------------
ch(5, "FINDINGS & RECOMMENDATIONS")
h2("5.1", "Findings", B("Findings of the Study"))
h2("5.2", "Recommendations", B("Recommendations"))
h2("5.3", "Suggestions", B("Suggestions"))
h2("5.4", "Managerial Implications", B("Managerial Implications"))
# ---------------- Chapter 6 ----------------
ch(6, "CONCLUSION")
out.append(B("Conclusion"))
h2("6.1", "Discussion of Results", B("Discussion"))
h2("6.2", "Future Scope of the Study", B("Future Scope of the Study"))
B("CHAPTER 6|FINAL CHAPTER")
# ---------------- Chapter 7 / Appendix ----------------
ch(7, "REFERENCES"); out.append(B("BIBLIOGRAPHY"))
out.append("@UNNUM APPENDIX"); B("APPENDICES")
for k in ["Appendix I: Questionnaire", "Appendix II: Internship Learning and Outcomes", "Appendix III: Plagiarism Report"]: out.append("## " + k); out.append(B(k))
missing = [k for k, v in blocks.items() if k not in used and v.strip() and not k.startswith(("1|","2|","3|","4|","5|","6|"))]
print("UNUSED:", missing)
text = "\n".join(out).replace("the recommendations in Chapter 6", "the recommendations in Chapter 5")
for f in glob.glob("content/*.md"): os.remove(f)
open("content/all.md", "w").write(text + "\n")
print(len(text.split()), "words")
