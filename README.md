# PhishGuard — Enhanced URL Scanner

PhishGuard is an academic machine-learning prototype for inspecting public HTTP(S) URLs using a 22-feature URL-scanner model.

## Included improvements
- Structured Streamlit interface: Overview, URL Scanner, Scan History and Model Insights.
- Model selection between Random Forest and Decision Tree.
- Scan result summary with submitted/final URL, redirects, response metadata, scan time and extracted indicators.
- Human-readable descriptions of measured indicators (observations, not causal explanations).
- Session-based scan history with filtering and CSV/JSON export.
- Per-scan JSON report download.
- Model evaluation view based on the URL-scanner's 22-feature evaluation metadata.
- Safer URL normalization and validation, including malformed ports and redirect targets.

## Project contents
- `app.py`: Streamlit application.
- `feature_extractor.py`: URL/page feature extraction and request safety checks.
- `models/`: trained 22-feature URL scanner models, original 30-feature models, and metadata.
- `data/Training Dataset.arff`: source dataset used for the research models.
- `reports/`: evaluation outputs.
- `train_url_models.py`: script to reproduce the 22-feature URL scanner models.
- `test_feature_extractor.py`: URL validation tests.

## Run locally
Python 3.10+ is recommended.

```bash
python -m venv .venv
# Windows:
.venv\\Scripts\\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

The trained URL scanner models are included under `models/`; you do not need to retrain them to launch the app.

## Reproduce the URL-scanner models
With dependencies installed, run:

```bash
python train_url_models.py
```

The training script uses `data/Training Dataset.arff` and writes the URL-scanner model artifacts and evaluation metadata.

## Evaluation and limitations
The 22-feature URL-scanner evaluation in `models/url_scanner_metadata.json` was measured on a held-out test split of 534 records derived from the supplied dataset:
- Random Forest: accuracy 96.63%, phishing precision 97.99%, phishing recall 94.94%, phishing F1 96.44%.
- Decision Tree: accuracy 93.45%, phishing precision 91.73%, phishing recall 94.94%, phishing F1 93.31%.

These are offline test-set metrics, **not verified real-world accuracy on arbitrary live websites**. The live scanner measures 22 indicators; eight historical/external attributes in the original dataset are not measured at scan time. The displayed model probability is not calibrated and should not be interpreted as a guarantee.

This is a research/educational prototype, not a production anti-phishing or endpoint security product. Do not enter credentials or sensitive information on a suspicious site. A legitimate classification does not prove a site is safe. Use layered security controls and independent verification.
