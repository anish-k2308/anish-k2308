# PRISM-KB trained models

Each model is fitted on **all** subjects of its task by `scripts/train_final.py` with the one fixed configuration.
Expected accuracy on new data is the cross-validated estimate in `results/SUMMARY.md`, not higher.

| File | Task | Training n | Modalities | CV bAcc |
|---|---|---|---|---|
| abide_ASD-vs-TC.pkl (2 parts, see below) | autism vs typical controls | 1035 | fMRI, sMRI, gene | 0.674 |
| ds000030_SCHZ-vs-CONTROL.pkl | schizophrenia vs HC | 172 | fMRI, sMRI, DTI, gene | 0.659 |
| ds000030_BIPOLAR-vs-CONTROL.pkl | bipolar vs HC | 171 | same | 0.541 |
| ds000030_ADHD-vs-CONTROL.pkl | ADHD vs HC | 162 | same | 0.476 (chance) |
| ds000030_4class.pkl | SCZ / BP / ADHD / HC | 261 | same | 0.344 |
| ds003478_depression-EEG.pkl | high vs low BDI | 121 | EEG (DK68 source) | 0.551 |
| fep_psychosis-EEG.pkl | first-episode psychosis vs HC | 143 | EEG (DK68 source) | 0.631 |
| synthetic.pkl | simulated HC/SCZ/BD/MDD | 240 | EEG, fMRI, sMRI, genotype | 0.779 |

The ABIDE model is larger than GitHub's 100 MB file limit, so it is stored in two parts. Rebuild it with:

    cat models/abide_ASD-vs-TC.pkl.part* > models/abide_ASD-vs-TC.pkl

Check every file with `sha256sum -c models/SHA256SUMS` (run from `prism-kb/`).

Usage (run from `prism-kb/`, with the `prism` package next to it):

    import joblib
    from prism.data import load_folder
    m = joblib.load("models/ds000030_SCHZ-vs-CONTROL.pkl")
    data, y, ids, cov = load_folder("data/ds000030")   # <modality>/<subject>.npy, preprocessed like scripts/prepare_data.py
    m.predict(data); m.predict_proba(data); m.explain(data, index=0)

Inputs must be preprocessed exactly as in `scripts/prepare_data.py` (DK68 regions, same feature layout).
Research models only, not for clinical use. Pickle files run code when loaded: only load files you trust.
