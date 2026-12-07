// Builds IndiaMART R&S Summer Internship Report (.docx) from content/*.md + survey.json
// Usage: node build_report.js [pages.json]   (pages.json = TOC page numbers from pass 1)
const fs = require("fs"), path = require("path");
const D = require("docx");
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, WidthType, AlignmentType,
  HeadingLevel, ImageRun, PageBreak, Footer, PageNumber, NumberFormat, ShadingType, BorderStyle,
  TabStopType, LevelFormat, VerticalAlign } = D;
const DIR = __dirname;
const S = JSON.parse(fs.readFileSync(path.join(DIR, "survey.json")));
const PAGES = process.argv[2] && fs.existsSync(process.argv[2]) ? JSON.parse(fs.readFileSync(process.argv[2])) : {};
const F = "Times New Roman", W = 8505; // content width in DXA (A4 minus 35mm + 25mm margins)
const DS = { line: 360 }; const IND = 709; let NOIND = false, SS = { line: 276 };

// ---------- placeholders the student must fill ----------
const P = {
  name: "[YOUR FULL NAME]", roll: "[ROLL NO.]", spec: "Human Resource Management & [Second Specialization]",
  guide: "[NAME OF FACULTY GUIDE]", hod: "[NAME OF HEAD OF DEPARTMENT]", mentor: "[NAME & DESIGNATION OF INDUSTRY MENTOR]",
  session: "Session 2025-27", title: "AN ANALYSIS OF THE RECRUITMENT AND SELECTION PROCESS AT INDIAMART",
  titleCase: "An Analysis of the Recruitment and Selection Process at IndiaMART",
};

// ---------- inline **bold** / *italic* parsing ----------
function runs(text, o = {}) {
  const out = []; const re = /(\*\*[^*]+\*\*|\*[^*]+\*)/g; let last = 0, m;
  while ((m = re.exec(text))) {
    if (m.index > last) out.push(new TextRun({ text: text.slice(last, m.index), font: F, ...o }));
    const b = m[0].startsWith("**");
    out.push(new TextRun({ text: m[0].replace(/^\*+|\*+$/g, ""), font: F, bold: b || o.bold, italics: !b || o.italics, size: o.size, highlight: o.highlight }));
    last = m.index + m[0].length;
  }
  if (last < text.length) out.push(new TextRun({ text: text.slice(last), font: F, ...o }));
  return out;
}
const para = (t, o = {}) => new Paragraph({ children: runs(t, o.run || {}), alignment: o.align || AlignmentType.JUSTIFIED,
  spacing: { ...(o.sp || DS), before: o.before || 0, after: o.after ?? 120 }, indent: o.indent || (o.noIndent || NOIND ? undefined : { left: IND }), keepNext: o.keepNext, keepLines: o.keepLines });
const center = (t, size = 24, o = {}) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { line: 276, before: o.before || 0, after: o.after ?? 120 },
  children: runs(t, { size, bold: o.bold, italics: o.italics, allCaps: o.caps, highlight: o.hl }) });
const blank = (n = 1) => Array.from({ length: n }, () => new Paragraph({ children: [], spacing: { line: 276, after: 0 } }));
const pb = () => new Paragraph({ children: [new PageBreak()] });

// ---------- tables ----------
const border = { style: BorderStyle.SINGLE, size: 4, color: "000000" };
const borders = { top: border, bottom: border, left: border, right: border };
function table(rows, widths, o = {}) {
  const total = widths.reduce((a, b) => a + b, 0);
  return new Table({ width: { size: total, type: WidthType.DXA }, columnWidths: widths, alignment: AlignmentType.CENTER,
    rows: rows.map((r, i) => new TableRow({ tableHeader: i === 0, cantSplit: true, children: r.map((c, j) => new TableCell({
      borders, width: { size: widths[j], type: WidthType.DXA }, verticalAlign: VerticalAlign.CENTER,
      shading: i === 0 ? { fill: "D9E2F3", type: ShadingType.CLEAR, color: "auto" } : undefined,
      margins: { top: 50, bottom: 50, left: 90, right: 90 },
      children: String(c).split("<br>").map(line => new Paragraph({ keepNext: !!o.keep, spacing: { line: 240, after: 0 },
        alignment: (j === 0 && !o.centerFirst) || o.left ? AlignmentType.LEFT : AlignmentType.CENTER,
        children: runs(line, { size: o.size || 22, bold: i === 0 || (o.boldLast && i === rows.length - 1) }) })) })) })) });
}
function autoWidths(n, firstShare) {
  if (n === 1) return [W];
  const first = Math.round(W * (firstShare || (n === 2 ? 0.6 : n === 3 ? 0.5 : 0.36)));
  const rest = Math.floor((W - first) / (n - 1)); const ws = [first, ...Array(n - 1).fill(rest)];
  ws[0] += W - ws.reduce((a, b) => a + b, 0); return ws;
}

// ---------- image helper ----------
function pngSize(file) { const b = fs.readFileSync(file); return [b.readUInt32BE(16), b.readUInt32BE(20)]; }
function image(file, wpx = 540) {
  const [w, h] = pngSize(file);
  return new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 120, after: 60 },
    children: [new ImageRun({ type: "png", data: fs.readFileSync(file), transformation: { width: wpx, height: Math.round(wpx * h / w) } })] });
}

// ---------- numbering / lists of tables & figures / TOC ----------
let chap = 0, tCount = 0, fCount = 0; const LOT = [], LOF = [], TOC = [];
const tableCaption = (cap) => { tCount++; const id = `Table ${chap}.${tCount}`; LOT.push([id, cap]);
  return new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 200, after: 100, line: 240 },
    children: [new TextRun({ text: `${id}: ${cap}`, font: F, bold: true, size: 24 })] }); };
const figCaption = (cap) => { fCount++; const id = `Figure ${chap}.${fCount}`; LOF.push([id, cap]);
  return new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 60, after: 240, line: 240 },
    children: [new TextRun({ text: `${id}: ${cap}`, font: F, bold: true, size: 24 })] }); };
const source = (t, keep) => new Paragraph({ keepNext: !!keep, alignment: AlignmentType.LEFT, spacing: { before: 60, after: 200, line: 240 },
  children: [new TextRun({ text: t, font: F, italics: true, size: 20 })] });

// ---------- survey blocks ----------
const pct = v => (v / S.N * 100).toFixed(2);
function qBlock(key) {
  const q = S.questions[key]; const out = [];
  out.push(tableCaption(q.title));
  const rows = [["Response", "No. of Respondents", "Percentage (%)"], ...q.labels.map((l, i) => [l, q.values[i], pct(q.values[i])]), ["Total", S.N, "100.00"]];
  out.push(table(rows, autoWidths(3, 0.5), { boldLast: true, keep: true }));
  out.push(source("Source: Primary data collected through questionnaire", true));
  out.push(image(path.join(DIR, "charts", key + ".png"), 500));
  out.push(figCaption(q.title));
  return out;
}
function hBlock(h) {
  const r = S.hyp[h]; const out = [];
  out.push(tableCaption(`Observed Frequencies: ${r.var} vs. Overall Satisfaction`));
  const tot = r.obs.map(x => x.reduce((a, b) => a + b, 0));
  const colT = r.cols.map((_, j) => r.obs.reduce((a, x) => a + x[j], 0));
  out.push(table([[r.var, ...r.cols, "Total"], ...r.rows.map((n, i) => [n, ...r.obs[i], tot[i]]), ["Total", ...colT, S.N]], autoWidths(5, 0.32), { boldLast: true }));
  out.push(source("Source: Primary data (cross-tabulation of questionnaire responses)"));
  out.push(tableCaption(`Expected Frequencies: ${r.var} vs. Overall Satisfaction`));
  out.push(table([[r.var, ...r.cols], ...r.rows.map((n, i) => [n, ...r.exp[i].map(x => x.toFixed(2))])], autoWidths(4, 0.4)));
  out.push(source("Expected frequency = (Row total × Column total) / Grand total"));
  const crit = { 2: 5.991, 6: 12.592, 4: 9.488, 3: 7.815 }[r.dof];
  out.push(tableCaption(`Chi-Square Test Result for ${h}`));
  out.push(table([["Statistic", "Value"], ["Calculated χ² value", r.chi.toFixed(3)], ["Degrees of freedom (r-1)(c-1)", r.dof],
    ["Table value of χ² at 5% level", crit], ["p-value", r.p < 0.001 ? "< 0.001" : r.p.toFixed(4)],
    ["Decision", r.p < 0.05 ? "Reject H0 (significant)" : "Fail to reject H0 (not significant)"]], autoWidths(2, 0.6)));
  out.push(source("Source: Computed by the researcher (Pearson's chi-square test of independence)"));
  return out;
}
function xBlock(k) {
  const r = S.x[k]; const out = [];
  out.push(tableCaption(r.title));
  const rows = [[r.var, ...r.cols, "Total"]];
  r.rows.forEach((n, i) => { const t = r.obs[i].reduce((a, b) => a + b, 0);
    rows.push([n, ...r.obs[i].map(v => `${v} (${(v / t * 100).toFixed(1)}%)`), t]); });
  const ct = r.cols.map((_, j) => r.obs.reduce((a, x) => a + x[j], 0));
  rows.push(["Total", ...ct.map(v => `${v} (${(v / S.N * 100).toFixed(1)}%)`), S.N]);
  out.push(table(rows, autoWidths(r.cols.length + 2, 0.3), { boldLast: true, keep: true }));
  out.push(source("Source: Primary data; figures in brackets are row percentages", true));
  out.push(image(path.join(DIR, "charts", k + ".png"), 500)); out.push(figCaption(r.title));
  return out;
}
function likertTable() {
  const keys = ["q9", "q10", "q11", "q12", "q19", "q15", "q16"]; const out = [];
  out.push(tableCaption("Weighted Mean Scores of Perception Statements"));
  const rows = [["Statement", "SA/HS (5)", "A/S (4)", "N (3)", "D (2)", "SD/HD (1)", "Mean", "Rank"]];
  const ranked = [...keys].sort((a, b) => S.likert[b] - S.likert[a]);
  keys.forEach(k => { const q = S.questions[k]; rows.push([q.title, ...q.values, S.likert[k].toFixed(2), ranked.indexOf(k) + 1]); });
  out.push(table(rows, [2805, 750, 750, 750, 750, 750, 1000, 950], { size: 20 }));
  out.push(source("Weighted mean = Σ(f × w) / N, where w = 5 for Strongly Agree/Highly Satisfied … 1 for Strongly Disagree/Highly Dissatisfied"));
  out.push(image(path.join(DIR, "charts", "likert_summary.png"), 540));
  out.push(figCaption("Distribution of Responses on Perception Statements"));
  return out;
}

// ---------- markdown-ish parser ----------
function parse(md) {
  const out = []; const lines = md.split("\n"); let i = 0;
  while (i < lines.length) {
    let l = lines[i];
    if (!l.trim() || l.startsWith("%%")) { i++; continue; }
    if (l.startsWith("@CHAPTER ")) {
      const [n, t] = l.slice(9).split("|"); chap = +n; tCount = 0; fCount = 0; TOC.push([1, `CHAPTER ${n}: ${t}`, `CHAPTER ${n}`]);
      out.push(new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: true, alignment: AlignmentType.CENTER, spacing: { after: 360, line: 360 },
        children: [new TextRun({ text: `CHAPTER – ${n}`, font: F, bold: true, size: 32 }), new TextRun({ text: t, font: F, bold: true, size: 32, break: 1 })] }));
    } else if (l.startsWith("@UNNUM ")) { // unnumbered chapter-level heading (Bibliography, Appendices)
      const t = l.slice(7); TOC.push([1, t, t]);
      out.push(new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: true, alignment: AlignmentType.CENTER, spacing: { after: 360 },
        children: [new TextRun({ text: t, font: F, bold: true, size: 28 })] }));
    } else if (l.startsWith("### ")) { const t = l.slice(4); TOC.push([3, t, t]);
      const [num, ...rest] = t.split(" "); out.push(new Paragraph({ heading: HeadingLevel.HEADING_3, keepNext: true, spacing: { before: 240, after: 120, line: 276 }, indent: { left: IND, hanging: IND }, tabStops: [{ type: TabStopType.LEFT, position: IND }], children: [new TextRun({ text: num + "\t" + rest.join(" "), font: F, bold: true, size: 24 })] }));
    } else if (l.startsWith("## ")) { const t = l.slice(3); TOC.push([2, t, t]);
      const isNum = /^\d/.test(t); const [num, ...rest] = t.split(" "); out.push(new Paragraph({ heading: HeadingLevel.HEADING_2, keepNext: true, spacing: { before: 360, after: 120, line: 276 }, indent: isNum ? { left: IND, hanging: IND } : undefined, tabStops: [{ type: TabStopType.LEFT, position: IND }], children: [new TextRun({ text: isNum ? num + "\t" + rest.join(" ").toUpperCase() : t.toUpperCase(), font: F, bold: true, size: 24 })] }));
    } else if (l.startsWith("#### ")) {
      out.push(new Paragraph({ keepNext: true, indent: { left: IND }, spacing: { before: 200, after: 80, line: 276 }, children: runs(l.slice(5), { bold: true, italics: true }) }));
    } else if (l.startsWith("- ")) {
      out.push(new Paragraph({ numbering: { reference: "bul", level: 0 }, alignment: AlignmentType.JUSTIFIED, spacing: { line: 360, after: 60 }, children: runs(l.slice(2)) }));
    } else if (/^\d+\. /.test(l)) {
      const m = l.match(/^(\d+)\. (.*)$/);
      out.push(new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { line: 360, after: 60 }, indent: { left: IND + 567, hanging: 397 },
        tabStops: [{ type: TabStopType.LEFT, position: IND + 567 }], children: [new TextRun({ text: m[1] + ".\t", font: F }), ...runs(m[2])] }));
    } else if (l.startsWith("TABLE:")) {
      const spec = l.slice(6).split("||"); const cap = spec[0].trim(); const opts = spec[1] ? JSON.parse(spec[1]) : {};
      const rows = []; i++;
      while (i < lines.length && lines[i].startsWith("|")) { rows.push(lines[i].replace(/^\||\|$/g, "").split("|").map(s => s.trim())); i++; }
      out.push(tableCaption(cap)); out.push(table(rows, opts.w || autoWidths(rows[0].length, opts.first), opts));
      if (lines[i] && lines[i].startsWith("SOURCE:")) { out.push(source(lines[i].slice(7).trim())); i++; } else out.push(...blank());
      continue;
    } else if (l.startsWith("FIG:")) {
      const [file, cap, wpx] = l.slice(4).split("|"); out.push(image(path.join(DIR, file.trim()), +(wpx || 520))); out.push(figCaption(cap.trim()));
    } else if (l.startsWith("@Q ")) out.push(...qBlock(l.slice(3).trim()));
    else if (l.startsWith("@H ")) out.push(...hBlock(l.slice(3).trim()));
    else if (l.startsWith("@X ")) out.push(...xBlock(l.slice(3).trim()));
    else if (l.startsWith("@LIKERT")) out.push(...likertTable());
    else if (l.startsWith("@PB")) out.push(pb());
    else if (l.startsWith("> ")) out.push(para(l.slice(2), { indent: { left: 850, right: 850 }, sp: SS, run: { italics: true } }));
    else if (l.startsWith("INTERP:")) out.push(para("**Interpretation:** " + l.slice(7).trim()));
    else out.push(para(l));
    i++;
  }
  return out;
}

// ---------- front matter (styled after the reference report) ----------
const hl = { highlight: "yellow" };
const logo = (txt, align = AlignmentType.CENTER) => new Paragraph({ alignment: align, spacing: { after: 200 },
  children: [new TextRun({ text: txt, font: F, italics: true, size: 20, highlight: "yellow" })] });
function cover() {
  return [
    logo("[College logo]"),
    center("G.L. BAJAJ INSTITUTE OF TECHNOLOGY AND MANAGEMENT", 26, { bold: true, after: 360 }),
    center("SUMMER INTERNSHIP PROJECT REPORT", 26, { bold: true, after: 240 }),
    center("On", 24, { after: 240 }),
    center(P.title, 28, { bold: true, after: 360 }),
    center("TOWARDS THE PARTIAL FULFILLMENT FOR THE AWARD OF DEGREE OF", 22, { bold: true, italics: true, after: 120 }),
    center("MASTER OF BUSINESS ADMINISTRATION (MBA)", 28, { bold: true, after: 60 }),
    center("(DR. APJ ABDUL KALAM TECHNICAL UNIVERSITY, Lucknow, Uttar Pradesh)", 20, { bold: true, italics: true, after: 360 }),
    logo("[AKTU logo]"),
    center("By", 24, { after: 200 }),
    center(P.name, 28, { bold: true, after: 120, hl: "yellow" }),
    center(`(${P.roll})`, 24, { bold: true, after: 120, hl: "yellow" }),
    center(P.session, 24, { bold: true, after: 240 }),
    center("Under the Supervision of", 24, { after: 120 }),
    center(P.guide, 24, { bold: true, hl: "yellow" }),
  ];
}
const field = (label, val) => new Paragraph({ spacing: { line: 360 }, tabStops: [{ type: TabStopType.LEFT, position: 2200 }],
  children: [new TextRun({ text: label + "\t: ", font: F }), new TextRun({ text: val, font: F, bold: true, ...hl })] });
function declaration() {
  return [
    center("DECLARATION", 28, { bold: true, after: 480 }),
    para(`I hereby declare that the internship report entitled “${P.titleCase}” is an original work carried out by me during my internship period at IndiaMART InterMESH Limited. This report has been prepared in partial fulfilment of the academic requirements of my course and has not been submitted to any other University or Institute for the award of any degree or diploma.`, { noIndent: true }),
    para("I affirm that the information, data, and analysis presented in this report are based on the knowledge and experience gained during my internship at IndiaMART InterMESH Limited. Wherever information has been obtained from secondary sources, due acknowledgment has been given. All the facts, figures, and interpretations are true to the best of my knowledge and have not been manipulated.", { noIndent: true }),
    para("I further declare that this report is free from plagiarism. In case of any discrepancy or issue regarding the originality of the work, I shall be solely responsible and answerable.", { noIndent: true }),
    ...blank(2), field("Name", P.name), field("Roll No.", P.roll), field("Specialization", P.spec),
    ...blank(4), new Paragraph({ children: [new TextRun({ text: "(Candidate Signature)", font: F, bold: true })] }),
  ];
}
function certificate() {
  const it = (t, b) => new TextRun({ text: t, font: F, italics: true, bold: b, size: 26 });
  const sig = (t, b) => new Paragraph({ indent: { left: 4300 }, spacing: { line: 300 }, children: [new TextRun({ text: t, font: F, bold: b })] });
  return [
    logo("[College logo]", AlignmentType.LEFT),
    new Paragraph({ indent: { left: 1700 }, spacing: { after: 0 }, children: [new TextRun({ text: "G.L. BAJAJ", font: F, bold: true, size: 32 })] }),
    new Paragraph({ indent: { left: 1700 }, spacing: { after: 480 }, children: [new TextRun({ text: "INSTITUTE OF TECHNOLOGY & MANAGEMENT", font: F, bold: true, italics: true, size: 24 })] }),
    center("CERTIFICATE", 28, { bold: true, after: 480 }),
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { line: 480 }, children: [
      it("This is to certify that "), new TextRun({ text: `${P.name} (Roll No: ${P.roll})`, font: F, italics: true, bold: true, size: 26, ...hl }),
      it(" has undertaken this project titled “"), it(P.title, true), it("” for the partial fulfilment of the award of "), it("Master of Business Administration", true),
      it(" degree from Dr. A P J Abdul Kalam Technical University, Lucknow (U. P.).")] }),
    new Paragraph({ spacing: { before: 240 }, children: [it("I wish him/her all the best for his/her bright future ahead.")] }),
    ...blank(1), new Paragraph({ children: [new TextRun({ text: "Date:", font: F, bold: true })] }),
    ...blank(3), sig("Project Supervisor", true), sig("Department of Management Studies", true),
    ...blank(4), sig("Dean of Department", true), sig("Department of Management Studies", true),
  ];
}
function companyCert() {
  return [
    center("COMPANY CERTIFICATE", 28, { bold: true, after: 480 }),
    center("[Attach the original internship completion certificate issued by IndiaMART InterMESH Limited on this page]", 24, { italics: true, hl: "yellow", after: 240 }),
  ];
}
function acknowledgement() {
  const p = (parts) => new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { line: 360, after: 200 },
    children: parts.map(x => typeof x === "string" ? new TextRun({ text: x, font: F }) : new TextRun({ text: x.t, font: F, bold: true, ...hl })) });
  return [
    center("ACKNOWLEDGEMENT", 28, { bold: true, after: 480 }),
    p(["I would like to thank G.L. Bajaj Institute of Technology and Management for introducing Summer Internship as a part of the curriculum. This has enabled the students to gain hands-on training in the field of their interest and also know about the company they have worked for."]),
    p(["I would like to express my sincere thanks to my faculty guide ", { t: P.guide }, " for giving me encouragement, enthusiasm and invaluable assistance in preparing the project."]),
    p(["I would also like to extend my sincere thanks to my industry guide ", { t: P.mentor }, " at IndiaMART InterMESH Limited for helping me gain an experience full of knowledge and valuable insights into recruitment and selection in the industry."]),
    p(["Last but not the least, I would like to express my sincere thanks to all the employees of IndiaMART who responded to my questionnaire and to all the other members who helped me in preparing this report and provided valuable insights related to the company."]),
    p(["I am using this opportunity to express my gratitude to ", { t: P.hod }, " (Head of Department) who supported me throughout the course and constantly reviewed my work and provided guidance for this MBA project."]),
    ...blank(2), new Paragraph({ children: [new TextRun({ text: P.name, font: F, bold: true, ...hl })] }),
  ];
}
function tocPage() {
  const chapters = []; let cur = null;
  TOC.forEach(([lvl, text, key]) => {
    if (lvl === 1) { cur = { title: text.replace(/^CHAPTER \d+: /, ""), key, subs: [] }; chapters.push(cur); }
    else if (lvl === 2 && cur && /^\d/.test(text)) cur.subs.push(text);
  });
  const titleCase = t => t.toLowerCase().replace(/(^|[\s&(])\w/g, c => c.toUpperCase()).replace(/ And /g, " and ");
  const ws = [900, 6105, 1500];
  const cell = (paras, w, al) => new TableCell({ borders, width: { size: w, type: WidthType.DXA }, verticalAlign: VerticalAlign.CENTER,
    margins: { top: 80, bottom: 80, left: 120, right: 120 }, children: paras.map(([t, b]) => new Paragraph({ alignment: al || AlignmentType.LEFT, spacing: { line: 276, after: 40 }, children: [new TextRun({ text: t, font: F, bold: b, size: 24 })] })) });
  const head = new TableRow({ tableHeader: true, children: [cell([["S. No.", true]], ws[0], AlignmentType.CENTER), cell([["Topics", true]], ws[1], AlignmentType.CENTER), cell([["Page No.", true]], ws[2], AlignmentType.CENTER)] });
  const rows = chapters.map((c, i) => new TableRow({ cantSplit: true, children: [
    cell([[`${i + 1}.`, true]], ws[0], AlignmentType.CENTER),
    cell([[titleCase(c.title), true], ...c.subs.map(t => ["      " + t, false])], ws[1]),
    cell([[PAGES["range:" + c.key] ?? "", true]], ws[2], AlignmentType.CENTER)] }));
  return [center("TABLE OF CONTENTS", 28, { bold: true, after: 360 }),
    new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: ws, alignment: AlignmentType.CENTER, rows: [head, ...rows] })];
}

// ---------- assemble ----------
const md = fs.readdirSync(path.join(DIR, "content")).filter(f => f.endsWith(".md")).sort()
  .map(f => fs.readFileSync(path.join(DIR, "content", f), "utf8")).join("\n");
NOIND = true; const execSummary = parse(fs.readFileSync(path.join(DIR, "front", "executive_summary.md"), "utf8")); NOIND = false;
const body = parse(md);
const pb_ = { style: BorderStyle.SINGLE, size: 12, color: "000000", space: 20 };
const pageProps = { size: { width: 11906, height: 16838 }, margin: { top: 1417, bottom: 1417, left: 1984, right: 1417, footer: 850 },
  borders: { pageBorders: { display: "allPages", offsetFrom: "text", zOrder: "front" }, pageBorderTop: pb_, pageBorderBottom: pb_, pageBorderLeft: pb_, pageBorderRight: pb_ } };
const footer = () => ({ default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.LEFT,
  children: [new TextRun({ text: "|  ", font: F, bold: true, size: 28, color: "2E75B6" }), new TextRun({ children: [PageNumber.CURRENT], font: F, size: 20 })] })] }) });

const doc = new Document({
  creator: "Student", title: P.titleCase,
  styles: { default: { document: { run: { font: F, size: 24 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: F, size: 32, bold: true }, paragraph: { spacing: { before: 0, after: 360 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: F, size: 24, bold: true }, paragraph: { spacing: { before: 360, after: 120 }, keepNext: true, outlineLevel: 1 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: F, size: 24, bold: true }, paragraph: { spacing: { before: 240, after: 120 }, keepNext: true, outlineLevel: 2 } },
    ] },
  numbering: { config: [{ reference: "bul", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 709 + 567, hanging: 360 } } } }] }] },
  sections: [
    { properties: { page: { ...pageProps, pageNumbers: { start: 1, formatType: NumberFormat.DECIMAL } } }, footers: footer(),
      children: [...cover(), pb(), ...declaration(), pb(), ...certificate(), pb(), ...companyCert(), pb(), ...acknowledgement(), pb(),
        ...tocPage(), pb(), center("EXECUTIVE SUMMARY", 28, { bold: true, after: 360 }), ...execSummary, ...body] },
  ],
});
fs.writeFileSync(path.join(DIR, "index.json"), JSON.stringify({ toc: TOC, lot: LOT, lof: LOF }, null, 1));
Packer.toBuffer(doc).then(b => { const o = path.join(DIR, "..", "IndiaMART_Recruitment_Selection_SIP_Report.docx"); fs.writeFileSync(o, b); console.log("wrote", o); });
