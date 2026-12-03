# Cross-modal bridge validation

## A. EEG <-> BOLD (simultaneous EEG-fMRI, 27 subjects, 133 runs, OpenNeuro ds002336/ds002338)

| ridge lambda | LOSO mean r (EEG->BOLD) | circular-shift null r | runs with r > null |
|---|---|---|---|
| 0.1 | 0.0205 ± 0.0279 | 0.0006 | 69% |
| 1.0 | 0.0167 ± 0.0266 | 0.0008 | 68% |
| 10.0 | 0.0121 ± 0.0249 | 0.0015 | 67% |

Subject level: alpha-envelope FC vs BOLD FC, within-subject edge correlation r = 0.226 ± 0.071 (shared spatial structure).
LOSO prediction of a subject's BOLD connectome: EEG-translated r = 0.745, group-mean template r = 0.746 (difference -0.0011).

## B. Subject-level translators on CNP (ds000030, SCHZ vs CONTROL, n = 169 with all four modalities)

Gene = imaging-transcriptomic profile computed FROM the subject's sMRI/fMRI maps, so translations into/out of gene partly reflect that construction.

| source -> target | cross-fitted R^2 | bAcc real target | bAcc translated target | bAcc source alone |
|---|---|---|---|---|
| fMRI -> sMRI | 0.004 | 0.552 | 0.500 | 0.738 |
| fMRI -> DTI | 0.001 | 0.539 | 0.500 | 0.738 |
| fMRI -> gene | 0.010 | 0.596 | 0.500 | 0.738 |
| sMRI -> fMRI | 0.003 | 0.738 | 0.500 | 0.552 |
| sMRI -> DTI | 0.008 | 0.539 | 0.500 | 0.552 |
| sMRI -> gene | 0.058 | 0.596 | 0.533 | 0.552 |
| DTI -> fMRI | -0.011 | 0.738 | 0.500 | 0.539 |
| DTI -> sMRI | 0.011 | 0.552 | 0.500 | 0.539 |
| DTI -> gene | 0.001 | 0.596 | 0.506 | 0.539 |
| gene -> fMRI | 0.038 | 0.738 | 0.500 | 0.596 |
| gene -> sMRI | 0.022 | 0.552 | 0.551 | 0.596 |
| gene -> DTI | 0.001 | 0.539 | 0.500 | 0.596 |
