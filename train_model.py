from pathlib import Path
import json
import pandas as pd
from scipy.io import arff
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
import joblib

BASE = Path(__file__).resolve().parent
DATA = BASE / "data" / "Training Dataset.arff"
MODEL_DIR = BASE / "models"
REPORT_DIR = BASE / "reports"
MODEL_DIR.mkdir(exist_ok=True)
REPORT_DIR.mkdir(exist_ok=True)

raw, _ = arff.loadarff(str(DATA))
df = pd.DataFrame(raw)
for column in df.columns:
    df[column] = df[column].map(lambda value: int(value.decode("utf-8")) if isinstance(value, bytes) else int(value))

target = "Result"
features = [column for column in df.columns if column != target]

# Find feature combinations that have more than one target label.
label_counts = df.groupby(features, dropna=False)[target].nunique()
ambiguous_patterns = label_counts[label_counts > 1].index
ambiguous_mask = pd.MultiIndex.from_frame(df[features]).isin(ambiguous_patterns)

# Remove ambiguous combinations and collapse exact repeated feature rows.
clean = df.loc[~ambiguous_mask].drop_duplicates(subset=features).reset_index(drop=True)
X, y = clean[features], clean[target]

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.20, random_state=42, stratify=y
)

classifiers = {
    "Decision Tree": DecisionTreeClassifier(random_state=42, class_weight="balanced"),
    "Random Forest": RandomForestClassifier(
        n_estimators=200, random_state=42, n_jobs=-1, class_weight="balanced"
    ),
}
metrics = {}
for name, classifier in classifiers.items():
    classifier.fit(X_train, y_train)
    predictions = classifier.predict(X_test)
    metrics[name] = {
        "accuracy": float(accuracy_score(y_test, predictions)),
        "precision_phishing": float(precision_score(y_test, predictions, pos_label=-1, zero_division=0)),
        "recall_phishing": float(recall_score(y_test, predictions, pos_label=-1, zero_division=0)),
        "f1_phishing": float(f1_score(y_test, predictions, pos_label=-1, zero_division=0)),
        "confusion_matrix_labels_minus1_then_1": confusion_matrix(y_test, predictions, labels=[-1, 1]).tolist(),
    }
    joblib.dump(classifier, MODEL_DIR / (name.lower().replace(" ", "_") + ".joblib"))

demo = X_test.copy()
demo[target] = y_test.values
demo.head(12).to_csv(BASE / "data" / "demo_samples.csv", index=False)

metadata = {
    "project_name": "PhishGuard",
    "target_column": target,
    "features": features,
    "feature_values": {column: sorted(int(value) for value in clean[column].unique()) for column in features},
    "class_mapping": {"-1": "Phishing", "1": "Legitimate"},
    "raw_records": int(len(df)),
    "raw_features": int(len(features)),
    "ambiguous_feature_patterns_removed": int(len(ambiguous_patterns)),
    "usable_unique_records": int(len(clean)),
    "train_records": int(len(X_train)),
    "test_records": int(len(X_test)),
    "test_size": 0.20,
    "random_state": 42,
    "metrics": metrics,
    "preprocessing_note": "Exact repeated feature rows were collapsed. Feature patterns with conflicting target labels were excluded. Remaining unique rows were split 80/20 with stratification."
}
(MODEL_DIR / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
(REPORT_DIR / "evaluation_report.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
print(json.dumps(metadata, indent=2))
