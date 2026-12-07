"""Trim content/all.md to ~50 pages and renumber sections."""
import re
s = open("content_v2_all.md.bak").read()
lines = s.split("\n")
# --- split into sections at ## / ### / @ markers ---
secs = []; cur = {"h": None, "body": []}
for l in lines:
    if re.match(r"^(@CHAPTER|@UNNUM|## |### )", l): secs.append(cur); cur = {"h": l, "body": []}
    else: cur["body"].append(l)
secs.append(cur)
title = lambda h: re.sub(r"^#{2,3} [\d.]+ ", "", h or "")
DROP = {"Historical Industry Trend", "Current Industry Trends",
        "Economic State of the Industry", "Factors Affecting Recruitment and Selection", "E-Recruitment and Artificial Intelligence in Hiring",
        "Theories Related to Recruitment and Selection", "Types of Selection Tests", "Types of Interviews", "Measuring Recruitment Effectiveness",
        "Discussion of Results", "Appendix II: Internship Learning and Outcomes"}
secs = [x for x in secs if title(x["h"]) not in DROP]
def body(t): return next(x for x in secs if title(x["h"]) == t)
def setb(t, text): body(t)["body"] = text.strip("\n").split("\n")
def drop_table(t, cap_start):
    b = body(t)["body"]; i = next(i for i, l in enumerate(b) if l.startswith("TABLE: " + cap_start)); j = i + 1
    while j < len(b) and (b[j].startswith("|") or b[j].startswith("SOURCE:")): j += 1
    del b[i:j]
drop_table("Company Origin and Foundation", "Key Milestones")
drop_table("Organisational Structure", "Broad Organisational")
pass
pass
# Industry overview: short version keeping the competitor table
ind = body("Competitiveness of the Industry")["body"]
tbl = ind[ind.index(next(l for l in ind if l.startswith("TABLE:"))):]
tbl = tbl[:next(i for i, l in enumerate(tbl) if l.startswith("SOURCE:")) + 1]
setb("Industry Overview", """IndiaMART operates in the **online B2B marketplace and SaaS industry for small businesses**, in which buyers and suppliers (manufacturers, wholesalers, traders and service providers) find each other through digital platforms. The industry is closely linked to India’s more than six crore MSMEs, which have traditionally relied on personal networks, trade fairs and printed directories to find customers.
The industry has passed through four phases: online directories for exporters (1995–2005), lead-generation marketplaces with large field-sales forces (2005–2014), mobile-first growth driven by cheap data and GST (2015–2019), and, after the pandemic, a shift towards software, payments and credit for MSMEs. According to IBEF, the Indian e-commerce market is expected to grow to over US$ 300 billion by 2030, and the online penetration of B2B trade is still low, leaving considerable room for growth.
Competition is strong, both for paying suppliers and for talent. IndiaMART follows a discovery and lead-generation model without holding inventory, while players such as Udaan, Moglix and OfBusiness follow transaction or inventory-led models.
""" + "\n".join(tbl) + """
From a human-resource perspective, the industry is people-intensive at the customer-facing end. Field sales, tele-sales and client servicing roles are hired in large volumes, involve demanding targets and show higher attrition than corporate roles, and competitors frequently recruit trained sales staff from one another. Effective recruitment and selection is therefore a source of competitive advantage in this industry.""")
secs = [x for x in secs if title(x["h"]) != "Competitiveness of the Industry"]
# Chapter 3 compressions
setb("Sample Design", """The population consists of employees of IndiaMART who were recruited through its recruitment and selection process, particularly those who joined within the last three years. The sample frame comprised employees at the Noida corporate office and the nearby Delhi-NCR sales and servicing teams who were accessible during the internship. A sample of **120 employees** was selected using **convenience sampling**, a non-probability technique, while taking care to include employees from different departments, age groups and lengths of service.""")
setb("Questionnaire Design", """A **structured, non-disguised questionnaire** of 20 questions was designed after studying the recruitment process during the internship and reviewing the literature (Appendix). Section A (Q1–Q5) covers the demographic profile; Section B (Q6–Q14, Q19) covers the recruitment and selection process, including source, time to offer, number of rounds, clarity of the job description, HR communication, interviewer fairness, relevance of tools and realistic job preview; Section C (Q15–Q18, Q20) covers onboarding, overall satisfaction, challenges, referral intention and suggestions. Multiple-choice questions and five-point Likert scales were used. The questionnaire was pre-tested with 10 employees and ambiguous wording was simplified before final distribution.""")
dc = body("Data Collection Procedure")["body"]
body("Data Collection Procedure")["body"] = [l for l in dc[:next(i for i, l in enumerate(dc) if l.startswith("TABLE:"))]]
# Chapter 4: demographics combined
q = {}
out = []
s2 = "\n".join(("\n".join([x["h"]] + x["body"]) if x["h"] else "\n".join(x["body"])) for x in secs)
demo = """@DEMO
INTERP: The respondents are predominantly young: 50.83 per cent are aged 23–27 years and only 10 per cent are 33 years or above, showing that IndiaMART relies heavily on fresh graduates and early-career professionals. 61.67 per cent are male, reflecting the travel-intensive nature of field sales, while 38.33 per cent are female. Graduates (48.33 per cent) and post-graduates (36.67 per cent) form the bulk of the sample. Field sales (38.33 per cent) and client servicing/tele-sales (28.33 per cent) together account for two-thirds of respondents, confirming that most hiring takes place in customer-facing roles. More than half of the respondents (53.33 per cent) joined within the last year, so their recollection of the recruitment process is recent and reliable."""
s2 = re.sub(r"#### Question 1: .*?(?=### [\d.]+ Part B)", demo + "\n", s2, flags=re.S)
for qn in [9, 10, 11, 12, 19]:
    s2 = re.sub(rf"#### Question {qn}: .*?\n@Q q{qn}\nINTERP: [^\n]*\n", "", s2)
s2 = re.sub(r"#### Cross-tabulation 2: .*?(?=### [\d.]+ Hypothesis Testing)", "", s2, flags=re.S)
s2 = s2.replace("Three cross-tabulations were prepared to understand where the gaps in the process are concentrated.", "The cross-tabulation below shows where the gap between the job described and the actual job is concentrated.")
s2 = s2.replace("#### Cross-tabulation 1: Department and realistic job preview\n", "")
s2 = s2.replace("### 4.2.5 Cross-Tabulation Analysis", "### 4.2.5 Department and Realistic Job Preview")
likert_interp = """INTERP: All seven statements have mean scores above the neutral value of 3, indicating an overall positive perception. The competence and fairness of interviewers is the highest-rated aspect (mean 3.89; 73.33 per cent agree), followed by the clarity of the job description (3.78; 68.33 per cent agree, though one in three did not find it fully clear) and the relevance of selection tools such as role-plays (3.76; 67.5 per cent agree). The lowest-rated aspects are the timeliness of HR communication (3.66; 16.67 per cent disagree) and the contribution of online tests and video interviews (3.63; 25 per cent neutral). IndiaMART’s strength therefore lies in assessing candidates, while its weaker areas relate to communication and the candidate experience during the process."""
s2 = re.sub(r"(@LIKERT\n)INTERP: [^\n]*", lambda m: m.group(1) + likert_interp, s2)
# Literature: keep 14 studies
for a in ["Allal-Chérif", "Uggerslev, Fassina", "Holm (2012)", "Parry and Tyson", "Ployhart (2006)", "Ryan and Ployhart", "Breaugh and Starke", "Huselid (1995)"]:
    s2 = re.sub(rf"\*\*{re.escape(a)}[^\n]*\n", "", s2)
for a in ["Allal-Chérif", "Uggerslev, K. L.", "Holm, A. B.", "Parry, E.", "Ployhart, R. E. (2006)", "Ryan, A. M.", "Breaugh, J. A., & Starke", "Huselid, M. A.", "Barber, A. E.", "Flippo, E. B.", "Wanous, J. P. (1992)"]:
    s2 = re.sub(rf"^\d+\. {re.escape(a)}[^\n]*\n", "", s2, flags=re.M)
# renumber reference list
n = 0
def ren(m):
    global n; n += 1; return f"{n}. "
ref_start = s2.index("@CHAPTER 7"); app = s2.index("@UNNUM APPENDIX")
s2 = s2[:ref_start] + re.sub(r"^\d+\. ", ren, s2[ref_start:app], flags=re.M) + s2[app:]
s2 = s2.replace("Edwin B. Flippo defined recruitment as", "Recruitment has been classically defined as")
# renumber ## / ### within chapters
ch = 0; c2 = 0; c3 = 0; outl = []
for l in s2.split("\n"):
    m = re.match(r"@CHAPTER (\d+)", l)
    if m: ch = int(m.group(1)); c2 = 0
    if re.match(r"^## \d", l): c2 += 1; c3 = 0; l = re.sub(r"^## [\d.]+", f"## {ch}.{c2}", l)
    elif re.match(r"^### \d", l): c3 += 1; l = re.sub(r"^### [\d.]+", f"### {ch}.{c2}.{c3}", l)
    outl.append(l)
open("content/all.md", "w").write("\n".join(outl))
print(len(s2.split()), "words")
s3 = open("content/all.md").read()
s3 = re.sub(r"## Appendix II: Internship Learning and Outcomes.*?(?=## Appendix III)", "", s3, flags=re.S).replace("## Appendix III: Plagiarism Report", "## Appendix II: Plagiarism Report")
open("content/all.md", "w").write(s3)
