# Member 1 — Phase 5: Chronological and Geographic Research Splits

**Status:** DONE  
**Date:** 2026-11-17  
**Owner:** Member 1 (Data and Geospatial Engineer)  

---

## 1. What was built, the problem it solves, and research gap connection
We established the scientific research partitioning strategy for GridGuardian.

### Problems Solved:
1. **Random Row Splitting Leakage:** Power outages and weather observations are strongly spatiotemporally autocorrelated. A random train/test split leaks information between consecutive hours of the same storm, producing falsely inflated test scores ($>95\%$ accuracy) that collapse during live deployment.
2. **Research Gap G3 (Geographic Generalization):** We reserved a contiguous geographic region (Wharton `48481` and Matagorda `48321`) before model training. This tests whether our model transfers to unseen geographies without county-ID memorization.
3. **Research Gap G2 (Unbiased Calibration):** Probability calibration (Platt scaling / Isotonic regression) must be fitted on an independent chronological block at natural class prevalence. Fitting a calibrator on synthetic SMOTE samples or training data distorts predicted probabilities.
4. **Boundary Purging:** Separated partitions by the full lookback ($6\text{h}$) and horizon ($3\text{h}$) buffers to ensure feature windows do not straddle split boundaries.

---

## 2. Key Files, Functions, and Data Movement

```mermaid
flowchart TD
    subgraph Unified Data Releases
        F["pilot_features.parquet (640 rows)"]
        L["pilot_labels.parquet (640 rows)"]
    end

    subgraph Phase 5: Split Manager
        F & L --> SM["SplitManager.assign_splits()"]
        SM --> GTest["Geographic Test Region<br/>(Wharton & Matagorda: 78 samples, prev=11.5%)"]
        SM --> Dev["Development Counties (8 counties)"]
        Dev --> TTrain["Train Block (07-07 06:00 to 21:00 UTC)<br/>107 samples, prev=8.4%"]
        Dev --> TCal["Calibration Block (07-07 22:00 to 07-08 01:00 UTC)<br/>32 samples, prev=25.0%"]
        Dev --> TPol["Policy Validation Block (07-08 02:00 UTC)<br/>8 samples, prev=100.0%"]
        Dev --> TFuture["Future Out-of-Time Test (07-08 03:00 to 07-09 21:00 UTC)<br/>178 samples, prev=4.5%"]
        SM --> Excl["Excluded Samples (Ongoing/Washout)<br/>237 samples"]
    end

    GTest & TTrain & TCal & TPol & TFuture --> SMManifest["split_manifest.parquet<br/>split_manifest.json (SHA-256)"]
    SMManifest --> M2Loader["Member 2: DatasetLoader.load_split()"]
```

### Key Files Created:
1. `src/gridguardian/data/splits.py`: `SplitManager` enforcing geographic isolation and chronological partitioning.
2. `src/gridguardian/data/loader.py`: `DatasetLoader` providing clean feature matrix $X$ and label $y$ access with sealed test labels and ablation settings (`all_features`, `local_only`, `no_outage_history`).
3. `data/processed/split_manifest.parquet` & `data/processed/split_manifest.json`: Cryptographically hashed partition catalog.
4. `tests/test_splits_and_loader.py`: Unit tests validating split disjointness, geographic isolation, chronological ordering, and label sealing.

---

## 3. Concrete Worked Example (Actual Pipeline Output)

From `split_manifest.json`:
- **Train partition:** 107 samples, 9 positive onset events (8.41% prevalence).
- **Calibration partition:** 32 samples, 8 positive onset events (25.0% prevalence).
- **Future Test partition:** 178 samples, 8 positive onset events (4.49% prevalence).
- **Geographic Test partition:** 78 samples, 9 positive onset events (11.54% prevalence).
- **Manifest SHA-256 Hash:** `9bcba10d0ad2cd6d5b4244ac44e8e70f80ad34c55c9d1f0e9790b38d15f9a559`

---

## 4. Architectural Trade-offs
- **Approach Chosen:** Deterministic chronological and geographic split blocking with sealed test labels.
- **Simpler Alternative:** `sklearn.model_selection.train_test_split(shuffle=True)`.
- **Why We Didn't Use the Simpler Alternative:** Random row shuffling leaks storm weather from hour $t$ into training hour $t+1$, rendering any test metric scientifically invalid.
- **Limitation / Trade-off:** Chronological splitting produces varying class prevalence across blocks, requiring class-weighted loss functions rather than naive oversampling.

---

## 5. Verification Checks Run and Outcomes
- `pytest tests/test_splits_and_loader.py`:
  - Verified split disjointness (each sample assigned to exactly one role): PASSED.
  - Verified geographic isolation (0 samples of held-out counties in train/cal/policy): PASSED.
  - Verified chronological ordering ($train \le cal \le pol \le future$): PASSED.
  - Verified `DatasetLoader` shapes, ablations, and test-label sealing: PASSED.
- Total pytest suite: **22 passed, 0 failed**.

---

## 6. Hands-on Exercise & Viva Defense Questions

### Hands-on Exercise for You:
Run the dataset loader test to see how Member 2 will load training data and ablations:
```powershell
python -c "from gridguardian.data.loader import DatasetLoader; l = DatasetLoader('data/processed'); X_tr, y_tr, _ = l.load_split('train'); X_loc, _, _ = l.load_split('train', ablation_setting='local_only'); print('All Features:', X_tr.shape); print('Local-Only Ablation:', X_loc.shape)"
```

### 3 Viva Questions & Answers:

**Q1: Why is random k-fold cross-validation prohibited for power outage forecasting?**
> *Answer Hint:* Weather systems and outages are continuous in space and time. If rows are randomly shuffled, the model trains on 1:00 PM data and tests on 2:00 PM data of the exact same storm in the same county, causing massive data leakage and misleadingly high performance.

**Q2: Why must the calibration partition preserve natural event prevalence rather than using SMOTE or random oversampling?**
> *Answer Hint:* Probability calibration (Platt scaling) fits a sigmoid curve to align model logits with real empirical event frequencies. If calibration data is oversampled to a 50/50 balance, the calibrator outputs 50% risk when the true physical probability is only 5%, destroying alert reliability.

**Q3: How does our split structure evaluate Research Gap G3 (Geographic Generalization)?**
> *Answer Hint:* An entire contiguous region (Wharton and Matagorda counties) is held out from training, calibration, and policy tuning. Testing on this region measures whether the model's learned associations generalize to unseen geographic territories without memorizing county IDs.

---

## 7. Handoff Files & Readiness
- `src/gridguardian/data/loader.py`: Direct import for Member 2 (`DatasetLoader`).
- `data/processed/split_manifest.parquet`: Cryptographically frozen partition assignments.
- **Status:** Unblocked and ready for **Member 1 Phase 6 Handoff** and **Member 2 ML Model Training**.
