# 🛡️ TrustChain AI — Self-Auditing Decision Engine (SNH-AI-05)

TrustChain AI is a transparent, self-auditing AI decision engine built for **SpectoV National Hackathon 2026 (SNH-AI-05)**. Instead of acting as a "black box," it evaluates multi-source evidence, detects contradictions and missing data, enforces hard policy rules, generates tamper-evident SHA-256 JSON audit trails, and dynamically recalibrates source trust weights from real-world outcomes.

## 🚀 Key Features
- **Evidence Provenance Tracking:** Logs every input field alongside its data source and live trust weight.
- **Automated Conflict & Missing Data Detection:** Flags cross-source discrepancies (e.g., declared income vs. verified bank inflow) and penalizes confidence when required documents are missing.
- **Hard Policy Enforcement:** Evaluates deterministic compliance rules (Loan-to-Income ratio, minimum credit score) before issuing a decision.
- **Interactive Evidence Graph:** Visualizes how sources, evidence nodes, conflicts, and policy checks flow into the final decision using `NetworkX` and `Plotly`.
- **Tamper-Evident JSON Audit Trail:** Generates a downloadable, machine-readable JSON audit log sealed with a `SHA-256` cryptographic hash.
- **Outcome Feedback & Self-Correction Loop:** Simulates post-decision real-world outcomes (`REPAID` / `DEFAULTED`), runs error attribution, and dynamically updates source trust weights for future decisions.

## 🛠️ Tech Stack
- **Language:** Python 3.10+
- **Frontend / Dashboard:** Streamlit
- **Graph & Visualization:** NetworkX, Plotly
- **Data & Hashing:** Pandas, JSON, Hashlib (SHA-256)

## ⚙️ How to Run Locally
```bash
git clone [https://github.com/SolveWithSuraj/trustchain-ai.git](https://github.com/SolveWithSuraj/trustchain-ai.git)
cd trustchain-ai
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py