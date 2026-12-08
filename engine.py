import json
import hashlib
import os
from datetime import datetime
import networkx as nx

WEIGHTS_FILE = "trust_weights.json"

DEFAULT_WEIGHTS = {
    "Applicant_Form": 0.60,
    "Bank_Statement_API": 0.95,
    "Credit_Bureau": 0.90,
    "Tax_Return_Doc": 0.85,
    "Employer_Verification": 0.80
}


def load_weights():
    if os.path.exists(WEIGHTS_FILE):
        with open(WEIGHTS_FILE, "r") as f:
            return json.load(f)
    save_weights(DEFAULT_WEIGHTS)
    return DEFAULT_WEIGHTS.copy()


def save_weights(weights):
    with open(WEIGHTS_FILE, "w") as f:
        json.dump(weights, f, indent=4)


def reset_weights():
    save_weights(DEFAULT_WEIGHTS)
    return DEFAULT_WEIGHTS.copy()


def evaluate_application(data, weights):
    """
    Core TrustChain AI Self-Auditing Engine.
    Evaluates evidence, detects conflicts & missing data, enforces policy rules,
    builds an Evidence Graph, and generates a tamper-evident JSON audit trail.
    """
    evidence_log = []
    conflicts = []
    missing_evidence = []
    policy_checks = []

    claimed_income = data["claimed_income"]
    bank_income = data["bank_income"]
    credit_score = data["credit_score"]
    loan_amount = data["loan_amount"]
    has_tax_return = data["has_tax_return"]
    employer_verified = data["employer_verified"]

    # 1. Log Evidence with Source Provenance
    evidence_log.append({
        "id": "EV-1", "field": "Declared Annual Income", "value": f"₹{claimed_income:,}",
        "source": "Applicant_Form", "trust_weight": weights["Applicant_Form"]
    })
    evidence_log.append({
        "id": "EV-2", "field": "Verified Bank Inflow", "value": f"₹{bank_income:,}",
        "source": "Bank_Statement_API", "trust_weight": weights["Bank_Statement_API"]
    })
    evidence_log.append({
        "id": "EV-3", "field": "Credit Score", "value": credit_score,
        "source": "Credit_Bureau", "trust_weight": weights["Credit_Bureau"]
    })
    if has_tax_return:
        evidence_log.append({
            "id": "EV-4", "field": "ITR Tax Filing", "value": "Verified",
            "source": "Tax_Return_Doc", "trust_weight": weights["Tax_Return_Doc"]
        })
    else:
        missing_evidence.append({
            "field": "ITR Tax Filing", "source": "Tax_Return_Doc",
            "impact": "Confidence penalized by -15%"
        })

    evidence_log.append({
        "id": "EV-5", "field": "Employment Status",
        "value": "Verified" if employer_verified else "Unverified / Mismatch",
        "source": "Employer_Verification", "trust_weight": weights["Employer_Verification"]
    })

    # 2. Conflict Detection
    income_gap_pct = abs(claimed_income - bank_income) / max(claimed_income, 1) * 100
    if income_gap_pct > 15:
        conflicts.append({
            "type": "INCOME_MISMATCH",
            "severity": "HIGH",
            "sources": ["Applicant_Form", "Bank_Statement_API"],
            "details": f"Declared income (₹{claimed_income:,}) differs from bank inflow (₹{bank_income:,}) by {income_gap_pct:.1f}%."
        })

    if not employer_verified:
        conflicts.append({
            "type": "EMPLOYMENT_UNVERIFIED",
            "severity": "MEDIUM",
            "sources": ["Applicant_Form", "Employer_Verification"],
            "details": "Employer record could not confirm active employment."
        })

    # 3. Hard Policy Rule Enforcement
    # Use higher-trust source (Bank_Statement_API) for effective income
    effective_income = (
        (claimed_income * weights["Applicant_Form"] + bank_income * weights["Bank_Statement_API"])
        / (weights["Applicant_Form"] + weights["Bank_Statement_API"])
    )
    loan_to_income = loan_amount / max(effective_income, 1)

    p1_pass = loan_to_income <= 3.0
    policy_checks.append({
        "rule_id": "POL-01",
        "rule": "Loan-to-Income Ratio <= 3.0x",
        "measured": f"{loan_to_income:.2f}x",
        "status": "PASS" if p1_pass else "FAIL"
    })

    p2_pass = credit_score >= 650
    policy_checks.append({
        "rule_id": "POL-02",
        "rule": "Minimum Credit Score >= 650",
        "measured": str(credit_score),
        "status": "PASS" if p2_pass else "FAIL"
    })

    # 4. Compute Risk Score (0 = safe, 100 = extreme risk) & Confidence Score (0-100%)
    risk_score = 20.0
    if not p1_pass:
        risk_score += 35.0
    if not p2_pass:
        risk_score += 30.0
    elif credit_score >= 750:
        risk_score -= 10.0

    for c in conflicts:
        risk_score += 20.0 if c["severity"] == "HIGH" else 12.0

    if not has_tax_return:
        risk_score += 10.0

    risk_score = max(0.0, min(100.0, round(risk_score, 1)))

    # Calibrated Confidence Score
    avg_trust = sum(ev["trust_weight"] for ev in evidence_log) / len(evidence_log)
    confidence = avg_trust * 100.0
    confidence -= len(conflicts) * 18.0
    confidence -= len(missing_evidence) * 15.0
    confidence = max(10.0, min(99.0, round(confidence, 1)))

    # 5. Final Decision
    if risk_score >= 60 or (not p1_pass and not p2_pass):
        decision = "REJECT"
    elif risk_score >= 35 or len(conflicts) > 0 or confidence < 65:
        decision = "MANUAL_REVIEW"
    else:
        decision = "APPROVE"

    # 6. Build Evidence Graph (NetworkX)
    G = nx.DiGraph()
    G.add_node("DECISION", label=f"Decision:\n{decision}\n({confidence}% conf)", type="decision")

    for ev in evidence_log:
        src_node = ev["source"]
        ev_node = ev["id"]
        G.add_node(src_node, label=f"{src_node}\n(Trust: {ev['trust_weight']:.2f})", type="source")
        G.add_node(ev_node, label=f"{ev['field']}:\n{ev['value']}", type="evidence")
        G.add_edge(src_node, ev_node)
        G.add_edge(ev_node, "DECISION")

    for i, c in enumerate(conflicts):
        c_node = f"CONFLICT-{i+1}"
        G.add_node(c_node, label=f"CONFLICT:\n{c['type']}", type="conflict")
        for s in c["sources"]:
            if s in G:
                G.add_edge(s, c_node)
        G.add_edge(c_node, "DECISION")

    for i, m in enumerate(missing_evidence):
        m_node = f"MISSING-{i+1}"
        G.add_node(m_node, label=f"MISSING:\n{m['field']}", type="missing")
        G.add_edge(m_node, "DECISION")

    for p in policy_checks:
        p_node = p["rule_id"]
        G.add_node(p_node, label=f"{p['rule_id']} ({p['status']})\n{p['measured']}",
                   type="policy_pass" if p["status"] == "PASS" else "policy_fail")
        G.add_edge(p_node, "DECISION")

    # 7. Generate Tamper-Evident JSON Audit Trail with SHA-256 Hash
    audit_record = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "applicant_name": data["applicant_name"],
        "decision": decision,
        "risk_score": risk_score,
        "confidence_score": confidence,
        "evidence_used": evidence_log,
        "conflicts_detected": conflicts,
        "missing_evidence": missing_evidence,
        "policy_checks": policy_checks,
        "source_weights_snapshot": weights.copy()
    }
    raw_bytes = json.dumps(audit_record, sort_keys=True).encode("utf-8")
    audit_hash = hashlib.sha256(raw_bytes).hexdigest()
    audit_record["audit_hash_sha256"] = audit_hash

    return audit_record, G


def apply_outcome_feedback(audit_record, actual_outcome, weights):
    """
    Self-Correction & Error Attribution Loop.
    actual_outcome: 'REPAID' or 'DEFAULTED'
    Adjusts source trust weights based on whether the decision aligned with reality.
    """
    decision = audit_record["decision"]
    conflicts = audit_record["conflicts_detected"]
    report = []

    if actual_outcome == "DEFAULTED" and decision in ["APPROVE", "MANUAL_REVIEW"]:
        # System was too optimistic -> penalize Applicant_Form, reward Bank/Credit checks
        old_w = weights["Applicant_Form"]
        weights["Applicant_Form"] = round(max(0.10, old_w - 0.12), 2)
        report.append(
            f"ERROR ATTRIBUTED to Applicant_Form: Decreased trust from {old_w:.2f} -> {weights['Applicant_Form']:.2f} "
            "(Self-declared data led to false approval)."
        )
        if any(c["type"] == "INCOME_MISMATCH" for c in conflicts):
            old_b = weights["Bank_Statement_API"]
            weights["Bank_Statement_API"] = round(min(1.00, old_b + 0.03), 2)
            report.append(
                f"REINFORCED Bank_Statement_API: Increased trust from {old_b:.2f} -> {weights['Bank_Statement_API']:.2f} "
                "(Correctly flagged income discrepancy)."
            )

    elif actual_outcome == "REPAID" and decision == "REJECT":
        # System was too strict -> slight calibration
        old_c = weights["Credit_Bureau"]
        weights["Credit_Bureau"] = round(max(0.50, old_c - 0.05), 2)
        report.append(
            f"OVER-REJECTION DETECTED: Adjusted Credit_Bureau weight from {old_c:.2f} -> {weights['Credit_Bureau']:.2f} "
            "(Applicant repaid despite rejection)."
        )

    else:
        # Decision matched real-world outcome -> reinforce verified sources
        old_b = weights["Bank_Statement_API"]
        weights["Bank_Statement_API"] = round(min(1.00, old_b + 0.02), 2)
        report.append(
            f"DECISION VALIDATED ({decision} matched {actual_outcome}): "
            f"Reinforced Bank_Statement_API trust ({old_b:.2f} -> {weights['Bank_Statement_API']:.2f})."
        )

    save_weights(weights)
    return weights, report