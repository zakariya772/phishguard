# PhishGuard — Phishing Website Detection Prototype

## What this application does
PhishGuard uses two supervised machine-learning classifiers (Decision Tree and Random Forest) to classify the **30 pre-extracted feature values** from the UCI Phishing Websites dataset.

It provides:
- prediction from a sample held-out record;
- prediction from manually entered feature values;
- model confidence estimates;
- a comparison of model metrics and confusion matrices.

**Important limitation:** This version does not accept a raw website URL and does not visit or scan live websites. The dataset contains feature values that have already been extracted. A raw-URL feature-extraction component would be a separate development task.

## Dataset
The supplied `data/Training Dataset.arff` is used. It contains 11,055 rows, 30 input attributes and the `Result` target attribute.

The class convention used in this prototype is `-1 = phishing` and `1 = legitimate`. Confirm this mapping against the dataset's accompanying official documentation before final academic submission.

## Data preparation decision
The supplied file contains many repeated rows. Repeated copies can cause leakage if identical records are randomly placed in both training and test sets. It also contains feature combinations associated with both target labels. The training script therefore:
1. removes feature combinations that have conflicting target labels;
2. collapses repeated copies of the same unambiguous feature row;
3. makes a stratified 80/20 train/test split using `random_state=42`.

This is a deliberate conservative preprocessing decision. Report it in the methodology and discuss it as a limitation; do not compare these scores directly with papers that used a different cleaning/splitting method.

## Setup (Windows)
Open Command Prompt or PowerShell in the PhishGuard folder.

```bash
py -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python train_model.py
streamlit run app.py
```

If PowerShell blocks activation, use Command Prompt and run:
```bat
.venv\Scripts\activate.bat
```

The app normally opens at `http://localhost:8501`.

## Main files
- `app.py` — Streamlit user interface.
- `train_model.py` — data loading, cleaning, split, training and evaluation.
- `data/Training Dataset.arff` — supplied dataset.
- `data/demo_samples.csv` — examples from the held-out test set.
- `models/` — trained model files and metadata.
- `reports/evaluation_report.json` — saved evaluation results.

## Reproduced evaluation
The bundled metrics are calculated on the held-out test split after the preprocessing described above. Run `python train_model.py` to reproduce them.

## Academic integrity / interpretation
The output is a prediction from a model trained on this historical dataset, not a guarantee of safety. The confidence value is not a calibrated probability unless calibration is separately performed. Do not claim that the prototype detects arbitrary live URLs.
