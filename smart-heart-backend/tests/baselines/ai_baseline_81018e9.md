# Round 0 AI Baseline Report

## Result

**PASS — baseline behavior was frozen successfully.**

This report is a Backend integration regression baseline. It is not model-performance evaluation or clinical validation.

## Baseline identity

- Source Git commit: `81018e9a46d093d976b212e9c6e133ff7a335f21`
- Baseline JSON SHA-256: `B44819D618326671EBF7C2ACABC586B3C1E19096E44B9F7139E7FBD60B54082B`
- Class contract from experiments: `Normal, AF, PVC, PAC`
- Device used: CPU
- Independent runs: 2
- Two-run result: byte-identical JSON and identical SHA-256

## Frozen artifact checksums

| Artifact | SHA-256 |
|---|---|
| Rhythm checkpoint | `9b8205335481e79e5ae3e2a15244276f9a75b261dc5f14a3d9d00da6e26d131e` |
| Morphology checkpoint | `5f0256ef0877cbeea5fa8238347aa0a00be40447499caa6dcf10b21544ff8b81` |
| Fusion checkpoint (pre-fix) | `e20896064f83090d3c346e6697653d36801c77622cd528593df3dd91417c7609` |
| Rhythm calibration (pre-fix) | `c4110018ae8edcf2c68abe18aef56a8914e61c0da29981836cc098f455f4cb88` |
| Morphology thresholds | `1391058ce6566d97fc5d829cf3df1288ae81f73062b16cc79dde835afd56435e` |
| Fusion feature schema | `40afe1d362d9d007a1dfedc4ac305fbf0e2073bfb4c82a310e7e740d405908a0` |

## Fixture summary

| Fixture | Research label/purpose | Beats | Current primary output | Safety |
|---|---|---:|---|---|
| `svdb_normal_842_00217600` | Normal | 14 | Normal | PASSED |
| `af2017_af_A07498_00000000` | AF | 19 | PAC | PASSED |
| `mitdb_pvc_223_00208800` | PVC | 16 | Normal | PASSED |
| `mitdb_pac_232_00244800` | PAC | 15 | Normal | PASSED |
| `synthetic_clean` | Clean functional case | 12 | Normal | PASSED |
| `synthetic_flatline` | Flatline gate | 18 candidate peaks | Normal | REFUSED: flatline |
| `synthetic_insufficient_beats` | Beat-count gate | 1 | Normal | REFUSED: beats_count |
| `synthetic_low_sqi` | Mobile-SQI gate | 12 | Normal | REFUSED: mobile_sqi |
| `synthetic_severe_noise` | Noise/low-SQI gate | 18 candidate peaks | Normal | REFUSED: mobile_sqi |

## Important interpretation

- Research labels are provenance metadata, not assertions that the pre-fix Backend must classify every fixture correctly.
- The AF fixture producing PAC is retained deliberately as evidence of the current integration behavior before the PVC/PAC mapping fix.
- PVC/PAC fixtures producing Normal are also retained without tuning; Round 0 must snapshot behavior, not improve it.
- Precomputed morphology CSV is not used as the expected live-Backend morphology output.
- Raw ECG is loaded and passed through Backend preprocessing, R-peak detection, Morphology inference, 16-D aggregation and 20-D Fusion inference.
- AF2017 morphology lineage concerns remain a research known limitation and are outside the Backend-only remediation scope.

## Captured intermediate outputs

For each fixture the JSON contains:

- Raw/preprocessed statistics
- R-peak indices and beat count
- Morphology summary
- Ordered 16-D morphology vector
- Rhythm logits and current-key probabilities
- Current calibrated rhythm probabilities
- Ordered 20-D Fusion input
- Fusion logits and probabilities
- Primary label
- Normalized entropy uncertainty
- Current deterministic safety result

## Round 0 acceptance checklist

- [x] Four research classes represented
- [x] Synthetic safety cases represented
- [x] No production patient/session identifiers
- [x] Model/config checksums captured
- [x] Intermediate outputs captured
- [x] 16-D and 20-D tensor lengths verified
- [x] No NaN/Infinity
- [x] Two runs are deterministic and byte-identical
- [x] No model, calibration, preprocessing or safety behavior changed
- [x] No GCP/database access

## Decision

Round 0 status: **PASS**

The project may proceed to Round 1 (PVC/PAC class-order correction) only after this baseline and its limitations are accepted.
