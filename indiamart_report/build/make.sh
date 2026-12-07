#!/bin/bash
# Rebuild the report: charts -> docx (pass 1) -> PDF -> page numbers -> docx (pass 2) -> PDF
set -e
cd "$(dirname "$0")"
OUTDIR=../pdf_preview; mkdir -p "$OUTDIR"
SOFFICE=/root/.claude/skills/synced/36d17392-765f-4099-8c44-f362d8861ce5_440ae77d-f05e-41b0-86cd-51ca7507d30c/docx/scripts/office/soffice.py
DOCX=../IndiaMART_Recruitment_Selection_SIP_Report.docx
python3 survey_data.py >/dev/null && python3 company_charts.py
render() { zip -d "$DOCX" '*/' >/dev/null 2>&1 || true; python3 "$SOFFICE" --headless --convert-to pdf --outdir "$OUTDIR" "$DOCX" >/dev/null 2>&1; }
node build_report.js && render && python3 pages.py "$OUTDIR/IndiaMART_Recruitment_Selection_SIP_Report.pdf"
node build_report.js pages.json && render && python3 pages.py "$OUTDIR/IndiaMART_Recruitment_Selection_SIP_Report.pdf"
node build_report.js pages.json && render
pdfinfo "$OUTDIR/IndiaMART_Recruitment_Selection_SIP_Report.pdf" | grep Pages
