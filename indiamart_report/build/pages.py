"""Find chapter page ranges in the rendered PDF for the table of contents (cover = page 1)."""
import json, subprocess, sys, re
pdf, idx = sys.argv[1], json.load(open("index.json"))
n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout).group(1))
pages = [re.sub(r"\s+", " ", subprocess.run(["pdftotext", "-f", str(i), "-l", str(i), pdf, "-"], capture_output=True, text=True).stdout).strip().lower() for i in range(1, n + 1)]
toc_page = next(i for i, p in enumerate(pages) if p.startswith("table of contents"))
starts = []
for lvl, text, key in idx["toc"]:
    if lvl != 1: continue
    pat = key.lower().replace("chapter ", "chapter – ") if key.startswith("CHAPTER") else key.lower()
    i = next(i for i in range(toc_page + 1, n) if pages[i].startswith(pat))
    starts.append((key, i + 1))
P = {}
for j, (key, st) in enumerate(starts):
    end = starts[j + 1][1] - 1 if j + 1 < len(starts) else n
    P["range:" + key] = f"{st:02d} – {end:02d}" if end > st else f"{st:02d}"
json.dump(P, open("pages.json", "w"), indent=0); print(P)
