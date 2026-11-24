# Deploying the URL scanner update

1. Back up the current GitHub repository or create a branch named `url-scanner-upgrade`.
2. Replace `app.py` with the new `app.py` in this folder.
3. Add `feature_extractor.py` and `train_url_models.py`.
4. Replace `requirements.txt` and `README.md`.
5. Add `models/url_decision_tree.joblib`, `models/url_random_forest.joblib`, `models/url_scanner_metadata.json`, and `reports/url_scanner_evaluation.json`.
6. Keep the original 30-feature models and original evaluation report; do not overwrite them.
7. Commit and push. Streamlit Community Cloud should reinstall the added dependencies and restart the app. If it does not, use the app's Manage app / Reboot control.
8. Test with known benign and known phishing URLs in a controlled environment. Do not use credentials or interact with scanned sites.

The local checks completed for this package: Python compilation, 5 URL validation/SSRF guard unit tests, and model-load/prediction smoke tests. A live external HTTP fetch test was not run in this environment because outbound network access is unavailable here.
