# GridGuardian Contract: Outage Episode Label Definition and Eligibility Criteria

**Version:** 1.0  
**Effective Date:** 2026-11-17  
**Applies to:** Member 1 (Data), Member 2 (ML), Member 3 (Backend & Evaluation), Member 4 (Visualization)

---

## 1. Theoretical Motivation & Research Scope
GridGuardian forecasts **county-level outage episode onset**, defined as the transition of a county from a normal operating state to a sustained customer-interruption episode within the next **3 hours**.

Public outage feeds (such as EAGLE-I) do not identify exact equipment failure locations or prove weather causality. Therefore:
- The target is **empirical county outage threshold onset**, not physical substation trip times.
- Ongoing outages are explicitly separated from onset predictions to prevent artificially inflating predictive performance by repeatedly detecting already-occurred events.

---

## 2. Core Operational Definitions

### 2.1 Cadence and Horizon
- **Issue Cadence:** Hourly on the hour (e.g., $t = \text{12:00:00 UTC}$).
- **Forecast Horizon:** strictly open on the left, closed on the right: $(t, t + 3\text{h}]$ (e.g., $(12:00, 15:00]$ UTC).

### 2.2 Primary Outage Threshold & Sustained Confirmation Rule
- **Threshold ($\theta$):** $\ge 100$ reported customers without power.
- **Sustained Confirmation:** The threshold must be crossed and sustained for at least **two consecutive scheduled 15-minute observations** (i.e. $\ge 30$ continuous minutes of above-threshold readings).
- **Onset Timestamp ($t_{\text{onset}}$):** The scheduled timestamp of the *first* of the consecutive readings exceeding $\theta$.
- **Confirmation Timestamp ($t_{\text{confirm}}$):** The scheduled timestamp of the *second* consecutive reading exceeding $\theta$.

---

## 3. Eligibility Criteria at Issue Time $t$

A county is evaluated for forecast issuance at time $t$ based **solely on observations realistically available at $t$** (`available_at` $\le t$):

| Eligibility Status | Condition | Forecast Action | Probability Output |
|---|---|---|---|
| `ELIGIBLE` | All observed readings in $[t - 6\text{h}, t]$ are strictly $< 100$ customers out, and coverage in lookback is $\ge 80\%$. | Model issues forecast | Calibrated $P \in [0.0, 1.0]$ |
| `ONGOING_EPISODE` | Any observed reading in $[t - 1\text{h}, t]$ is $\ge 100$ customers out. | Tagged as ongoing outage | Strictly `None` (null) |
| `WASHOUT_RECOVERY` | County exited an episode within the past 6 hours ($[t - 6\text{h}, t]$). | Tagged as recovering | Strictly `None` (null) |
| `INSUFFICIENT_HISTORY` | Missing $> 20\%$ of scheduled observations in $[t - 6\text{h}, t]$. | Tagged as unavailable | Strictly `None` (null) |

---

## 4. Supervised Label Assignment ($Y_t$)

For any eligible county-time pair at issue time $t$:

$$
Y_t = 
\begin{cases}
1 & \text{if an onset occurs within } (t, t + 3\text{h}] \text{ and is confirmed within } (t, t + 3\text{h}] \\
0 & \text{if all readings in } (t, t + 3\text{h}] \text{ remain } < 100 \text{ and future coverage is } \ge 80\% \\
\text{None} & \text{if future observation coverage is } < 80\% \text{ or county was ineligible}
\end{cases}
$$

### Important Boundary Rules:
1. **Confirmation Boundary Rule:** If a crossing begins at $t + 2\text{h } 45\text{m}$ (inside horizon) but the second confirmation reading occurs at $t + 3\text{h } 15\text{m}$ (after horizon), the event is **not confirmed within the horizon** for issue time $t$, so $Y_t = 0$. (At issue time $t + 1\text{h}$, it will be inside the horizon and confirmed).
2. **Transient Spike Rule:** A single reading of 200 customers out followed immediately by 20 customers out is a momentary glitch/switching transient, not a sustained episode $\rightarrow Y_t = 0$.
3. **No Retrospective Leakage:** Eligibility at issue time $t$ uses `available_at` $\le t$. Ground truth label $Y_t$ uses observations over $(t, t+3\text{h}]$ evaluated strictly offline or at evaluation clock $t + 3\text{h } 15\text{m}$.

---

## 5. Sensitivity Thresholds for Predeclared Studies
To verify that research findings do not depend arbitrarily on the 100-customer cutoff, the pipeline supports:
- $\theta = 50$ customers (sensitive / small county onset)
- $\theta = 100$ customers (**Primary Reference Standard**)
- $\theta = 250$ customers (major localized event)
All sensitivity runs use identical eligibility and confirmation logic.
