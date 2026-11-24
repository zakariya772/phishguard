"""Train URL-scanning classifiers using the reliably extractable feature subset."""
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
DATA = BASE / 'data' / 'Training Dataset.arff'
MODEL_DIR = BASE / 'models'
REPORT_DIR = BASE / 'reports'
MODEL_DIR.mkdir(exist_ok=True)
REPORT_DIR.mkdir(exist_ok=True)

FEATURES = [
    'having_IP_Address', 'URL_Length', 'Shortining_Service', 'having_At_Symbol',
    'double_slash_redirecting', 'Prefix_Suffix', 'having_Sub_Domain', 'SSLfinal_State',
    'Favicon', 'port', 'HTTPS_token', 'Request_URL', 'URL_of_Anchor', 'Links_in_tags',
    'SFH', 'Submitting_to_email', 'Abnormal_URL', 'Redirect', 'on_mouseover',
    'RightClick', 'popUpWidnow', 'Iframe'
]
raw, _ = arff.loadarff(str(DATA))
df = pd.DataFrame(raw)
for column in df.columns:
    df[column] = df[column].map(lambda v: int(v.decode('utf-8')) if isinstance(v, bytes) else int(v))

# Match the original study's conservative handling of ambiguous duplicate patterns.
label_counts = df.groupby(FEATURES, dropna=False)['Result'].nunique()
ambiguous = label_counts[label_counts > 1].index
mask = pd.MultiIndex.from_frame(df[FEATURES]).isin(ambiguous)
clean = df.loc[~mask].drop_duplicates(subset=FEATURES).reset_index(drop=True)
X, y = clean[FEATURES], clean['Result']
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.20, random_state=42, stratify=y
)
models = {
    'Decision Tree': DecisionTreeClassifier(random_state=42, class_weight='balanced'),
    'Random Forest': RandomForestClassifier(n_estimators=200, random_state=42, n_jobs=-1, class_weight='balanced')
}
results = {}
for name, model in models.items():
    model.fit(X_train, y_train)
    pred = model.predict(X_test)
    results[name] = {
        'accuracy': float(accuracy_score(y_test, pred)),
        'precision_phishing': float(precision_score(y_test, pred, pos_label=-1, zero_division=0)),
        'recall_phishing': float(recall_score(y_test, pred, pos_label=-1, zero_division=0)),
        'f1_phishing': float(f1_score(y_test, pred, pos_label=-1, zero_division=0)),
        'confusion_matrix_labels_minus1_then_1': confusion_matrix(y_test, pred, labels=[-1, 1]).tolist()
    }
    joblib.dump(model, MODEL_DIR / f'url_{name.lower().replace(" ", "_")}.joblib')

metadata = {
    'feature_mode': 'url_scanner_subset', 'features': FEATURES,
    'excluded_external_or_unavailable_features': [
        'Domain_registeration_length', 'age_of_domain', 'DNSRecord', 'web_traffic',
        'Page_Rank', 'Google_Index', 'Links_pointing_to_page', 'Statistical_report'
    ],
    'class_mapping': {'-1': 'Phishing', '1': 'Legitimate'},
    'raw_records': int(len(df)), 'usable_unique_records': int(len(clean)),
    'train_records': int(len(X_train)), 'test_records': int(len(X_test)),
    'test_size': 0.2, 'random_state': 42,
    'ambiguous_feature_patterns_removed': int(len(ambiguous)),
    'metrics': results,
    'warning': 'These URL-scanner model metrics are a new evaluation using only the 22-feature subset. They are not the metrics of the original 30-feature models. Real-world URL scanning requires separate external validation.'
}
(MODEL_DIR / 'url_scanner_metadata.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')
(REPORT_DIR / 'url_scanner_evaluation.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')
print(json.dumps(metadata, indent=2))
