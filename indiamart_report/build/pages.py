import json, subprocess, sys, re
pdf, idx = sys.argv[1], json.load(open("index.json"))
n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout).group(1))
pages = [subprocess.run(["pdftotext", "-f", str(i), "-l", str(i), "-layout", pdf, "-"], capture_output=True, text=True).stdout for i in range(1, n + 1)]
norm = lambda s: re.sub(r"\s+", " ", s).strip().lower()
# main body starts at first page whose top line is "CHAPTER 1" (after the lists)
start = next(i for i, p in enumerate(pages) if norm(p).startswith("chapter 1 introduction"))
P = {}; cur = start
def find(text, frm):
    t = norm(text)[:45]
    for i in range(frm, n):
        if t in norm(pages[i]): return i
    return None
for lvl, text, key in idx["toc"]:
    t = key if lvl == 1 and key.startswith("CHAPTER") else text
    i = find(t, cur)
    if i is None: print("missing", t); continue
    cur = i; P["toc:" + key] = i - start + 1
for kind in ["lot", "lof"]:
    cur = start
    for tid, cap in idx[kind]:
        i = find(f"{tid}: {cap}", cur)
        if i is None: print("missing", tid); continue
        cur = i; P[f"{kind}:{tid}"] = i - start + 1
json.dump(P, open("pages.json", "w"), indent=0); print(len(P), "entries; body starts at pdf page", start + 1)
