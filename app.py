import json
import streamlit as st
import networkx as nx
import plotly.graph_objects as go
from engine import load_weights, reset_weights, evaluate_application, apply_outcome_feedback

st.set_page_config(page_title="TrustChain AI | Self-Auditing Decision Engine", layout="wide")

# Initialize session state
if "weights" not in st.session_state:
    st.session_state.weights = load_weights()
if "feedback_log" not in st.session_state:
    st.session_state.feedback_log = []


def draw_evidence_graph(G):
    pos = nx.spring_layout(G, seed=42, k=1.2)
    edge_x, edge_y = [], []
    for edge in G.edges():
        x0, y0 = pos[edge[0]]
        x1, y1 = pos[edge[1]]
        edge_x.extend([x0, x1, None])
        edge_y.extend([y0, y1, None])

    edge_trace = go.Scatter(
        x=edge_x, y=edge_y,
        line=dict(width=1.5, color="#888"),
        hoverinfo="none",
        mode="lines"
    )

    color_map = {
        "decision": "#2563EB",     # Blue
        "source": "#64748B",       # Slate
        "evidence": "#10B981",     # Green
        "conflict": "#EF4444",     # Red
        "missing": "#F59E0B",      # Amber
        "policy_pass": "#059669",  # Dark Green
        "policy_fail": "#DC2626"   # Dark Red
    }

    node_x, node_y, node_text, node_color = [], [], [], []
    for node, attrs in G.nodes(data=True):
        x, y = pos[node]
        node_x.append(x)
        node_y.append(y)
        node_text.append(attrs.get("label", node))
        node_color.append(color_map.get(attrs.get("type", "source"), "#888"))

    node_trace = go.Scatter(
        x=node_x, y=node_y,
        mode="markers+text",
        text=node_text,
        textposition="top center",
        hoverinfo="text",
        marker=dict(size=22, color=node_color, line=dict(width=2, color="white"))
    )

    fig = go.Figure(
        data=[edge_trace, node_trace],
        layout=go.Layout(
            showlegend=False,
            hovermode="closest",
            margin=dict(b=20, l=20, r=20, t=20),
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            height=500,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)"
        )
    )
    return fig


# --- HEADER ---
st.title("🛡️ TrustChain AI — Self-Auditing Decision Engine")
st.caption("SNH-AI-05 | Evidence Provenance • Conflict Detection • Policy Compliance • Self-Correction Loop")

# --- SIDEBAR: PRESETS & INPUTS ---
st.sidebar.header("1. Load Demo Scenario")
preset = st.sidebar.selectbox(
    "Choose a preset case:",
    [
        "Case A: Clean Approval (High Confidence)",
        "Case B: Income Conflict Trap (Self-Auditing Catch)",
        "Case C: Missing Docs & Policy Violation (Reject)"
    ]
)

if preset.startswith("Case A"):
    defaults = ("Aarav Sharma", 1200000, 1180000, 780, 2000000, True, True)
elif preset.startswith("Case B"):
    defaults = ("Rohan Verma", 1500000, 650000, 710, 2500000, True, False)
else:
    defaults = ("Vikram Patel", 600000, 580000, 580, 3000000, False, True)

st.sidebar.header("2. Applicant Evidence")
applicant_name = st.sidebar.text_input("Applicant Name", value=defaults[0])
claimed_income = st.sidebar.number_input("Declared Annual Income (₹)", value=defaults[1], step=50000)
bank_income = st.sidebar.number_input("Verified Bank Inflow (₹)", value=defaults[2], step=50000)
credit_score = st.sidebar.slider("Credit Bureau Score", 300, 900, defaults[3])
loan_amount = st.sidebar.number_input("Requested Loan Amount (₹)", value=defaults[4], step=100000)
has_tax_return = st.sidebar.checkbox("ITR Tax Return Uploaded", value=defaults[5])
employer_verified = st.sidebar.checkbox("Employer Verification Passed", value=defaults[6])

st.sidebar.divider()
st.sidebar.header("3. Live Source Trust Weights")
for src, w in st.session_state.weights.items():
    st.sidebar.progress(w, text=f"{src}: {w:.2f}")

if st.sidebar.button("Reset Trust Weights"):
    st.session_state.weights = reset_weights()
    st.session_state.feedback_log = []
    st.rerun()

# Run Evaluation
input_data = {
    "applicant_name": applicant_name,
    "claimed_income": claimed_income,
    "bank_income": bank_income,
    "credit_score": credit_score,
    "loan_amount": loan_amount,
    "has_tax_return": has_tax_return,
    "employer_verified": employer_verified
}
audit, graph = evaluate_application(input_data, st.session_state.weights)

# --- TOP METRICS ---
col1, col2, col3, col4 = st.columns(4)
decision_color = {"APPROVE": "🟢", "MANUAL_REVIEW": "🟡", "REJECT": "🔴"}[audit["decision"]]
col1.metric("Final Decision", f"{decision_color} {audit['decision']}")
col2.metric("Confidence Score", f"{audit['confidence_score']}%")
col3.metric("Risk Score", f"{audit['risk_score']} / 100")
col4.metric("Conflicts Found", len(audit["conflicts_detected"]))

st.code(f"Tamper-Evident Audit Hash (SHA-256): {audit['audit_hash_sha256']}", language="text")

# --- TABS ---
tab1, tab2, tab3, tab4 = st.tabs([
    "📋 Audit Breakdown",
    "🕸️ Interactive Evidence Graph",
    "🔄 Outcome Feedback & Learning",
    "📄 JSON Audit Trail"
])

with tab1:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Policy Compliance Checks")
        for p in audit["policy_checks"]:
            if p["status"] == "PASS":
                st.success(f"**{p['rule_id']} PASS:** {p['rule']} (Measured: {p['measured']})")
            else:
                st.error(f"**{p['rule_id']} FAIL:** {p['rule']} (Measured: {p['measured']})")

        st.subheader("Missing Evidence Alerts")
        if audit["missing_evidence"]:
            for m in audit["missing_evidence"]:
                st.warning(f"**Missing {m['field']}** ({m['source']}) — {m['impact']}")
        else:
            st.info("All required evidence documents are present.")

    with c2:
        st.subheader("Conflicting Evidence Detected")
        if audit["conflicts_detected"]:
            for conf in audit["conflicts_detected"]:
                st.error(f"**[{conf['severity']}] {conf['type']}:** {conf['details']}")
        else:
            st.success("Zero contradictions detected across data sources.")

        st.subheader("Evidence Provenance Table")
        st.dataframe(audit["evidence_used"], use_container_width=True)

with tab2:
    st.subheader("Evidence-to-Decision Graph")
    st.caption("Green = Verified Evidence | Red = Conflict or Policy Failure | Amber = Missing Data | Blue = Final Decision")
    st.plotly_chart(draw_evidence_graph(graph), use_container_width=True)

with tab3:
    st.subheader("Post-Decision Outcome Feedback & Error Attribution")
    st.write("Simulate what happened in the real world after this decision. TrustChain AI will attribute errors and dynamically recalibrate source trust weights.")

    b1, b2 = st.columns(2)
    if b1.button("✅ Actual Outcome: Loan Repaid", use_container_width=True):
        new_w, rep = apply_outcome_feedback(audit, "REPAID", st.session_state.weights)
        st.session_state.weights = new_w
        st.session_state.feedback_log.extend(rep)
        st.rerun()

    if b2.button("❌ Actual Outcome: Loan Defaulted", use_container_width=True):
        new_w, rep = apply_outcome_feedback(audit, "DEFAULTED", st.session_state.weights)
        st.session_state.weights = new_w
        st.session_state.feedback_log.extend(rep)
        st.rerun()

    if st.session_state.feedback_log:
        st.subheader("Self-Correction Log")
        for entry in reversed(st.session_state.feedback_log):
            st.info(entry)

with tab4:
    st.subheader("Machine-Readable Audit Trail")
    json_str = json.dumps(audit, indent=4)
    st.download_button(
        label="⬇️ Download Audit Trail (.json)",
        data=json_str,
        file_name=f"trustchain_audit_{applicant_name.replace(' ', '_')}.json",
        mime="application/json"
    )
    st.json(audit)