import json
from pathlib import Path

import joblib
import pandas as pd
import streamlit as st

BASE = Path(__file__).resolve().parent
META = json.loads((BASE / "models" / "metadata.json").read_text(encoding="utf-8"))
FEATURES = META["features"]
FEATURE_VALUES = META["feature_values"]
LABELS = {-1: "Likely phishing", 1: "Likely legitimate"}

st.set_page_config(page_title="PhishGuard | Website Feature Checker", page_icon="🛡️", layout="wide")
st.title("🛡️ PhishGuard")
st.subheader("Machine Learning-Based Phishing Website Detection")
st.caption("Academic prototype using the UCI Phishing Websites feature dataset.")

with st.sidebar:
    st.header("About this prototype")
    st.write("PhishGuard classifies a set of 30 already-extracted website indicators.")
    st.warning("This version does not inspect a raw URL or browse a live website. It predicts from feature values supplied below.")
    model_choice = st.selectbox("Prediction model", ["Random Forest", "Decision Tree"])
    st.divider()
    st.write("Dataset records used:", f'{META["usable_unique_records"]:,}')
    st.write("Training records:", f'{META["train_records"]:,}')
    st.write("Held-out test records:", f'{META["test_records"]:,}')

model_files = {
    "Random Forest": BASE / "models" / "random_forest.joblib",
    "Decision Tree": BASE / "models" / "decision_tree.joblib",
}
model = joblib.load(model_files[model_choice])

tab_sample, tab_manual, tab_performance = st.tabs(["Try a sample", "Enter feature values", "Model performance"])

with tab_sample:
    st.write("Choose one example from the held-out test records. These examples were not used to fit the models.")
    samples = pd.read_csv(BASE / "data" / "demo_samples.csv")
    sample_labels = []
    for i, row in samples.iterrows():
        actual = LABELS.get(int(row["Result"]), "Unknown")
        sample_labels.append(f"Example {i+1} — actual class: {actual}")
    selected = st.selectbox("Sample record", range(len(samples)), format_func=lambda i: sample_labels[i])
    if st.button("Predict selected sample", type="primary"):
        record = samples.iloc[[selected]][FEATURES]
        prediction = int(model.predict(record)[0])
        probabilities = model.predict_proba(record)[0]
        confidence = float(max(probabilities)) * 100
        if prediction == -1:
            st.error(f"Prediction: {LABELS[prediction]}")
        else:
            st.success(f"Prediction: {LABELS[prediction]}")
        st.metric("Model confidence", f"{confidence:.1f}%")
        st.caption("This is a model confidence estimate, not a guarantee that the website is safe or malicious.")
        st.write("Actual dataset label:", LABELS.get(int(samples.iloc[selected]["Result"]), "Unknown"))

with tab_manual:
    st.write("Enter the 30 feature values. The allowed values are shown in each dropdown and come from the dataset's feature encoding.")
    with st.form("feature_form"):
        cols = st.columns(3)
        values = {}
        for i, feature in enumerate(FEATURES):
            with cols[i % 3]:
                options = FEATURE_VALUES[feature]
                default_index = options.index(1) if 1 in options else 0
                values[feature] = st.selectbox(feature, options, index=default_index, key=f"feature_{feature}")
        submitted = st.form_submit_button("Check website features", type="primary")
    if submitted:
        record = pd.DataFrame([[values[f] for f in FEATURES]], columns=FEATURES)
        prediction = int(model.predict(record)[0])
        probabilities = model.predict_proba(record)[0]
        confidence = float(max(probabilities)) * 100
        if prediction == -1:
            st.error(f"Prediction: {LABELS[prediction]}")
        else:
            st.success(f"Prediction: {LABELS[prediction]}")
        st.metric("Model confidence", f"{confidence:.1f}%")
        st.caption("The result applies only to the supplied feature values. It is not a live URL scan.")

with tab_performance:
    st.write("Held-out test-set performance from the training script.")
    metric_rows = []
    for name, values in META["metrics"].items():
        metric_rows.append({
            "Model": name,
            "Accuracy": values["accuracy"],
            "Precision (phishing)": values["precision_phishing"],
            "Recall (phishing)": values["recall_phishing"],
            "F1-score (phishing)": values["f1_phishing"],
        })
    metrics_df = pd.DataFrame(metric_rows).set_index("Model")
    st.dataframe(metrics_df.style.format("{:.3f}"), use_container_width=True)
    st.subheader("Confusion matrices")
    for name, values in META["metrics"].items():
        st.write(f"**{name}** — rows are actual labels [-1 phishing, 1 legitimate]; columns are predicted labels in the same order.")
        st.dataframe(pd.DataFrame(
            values["confusion_matrix_labels_minus1_then_1"],
            index=["Actual phishing", "Actual legitimate"],
            columns=["Predicted phishing", "Predicted legitimate"]
        ), use_container_width=True)
    st.info("Metrics are based on the deduplicated, unambiguous feature records described in the project README. Re-run train_model.py to reproduce them.")

st.divider()
st.caption("Research prototype only. Always verify suspicious websites through trusted security channels; do not enter passwords or financial details based solely on this tool.")
