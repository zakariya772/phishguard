# Deployment checklist

- [ ] Back up repository / create `phishguard-ui-upgrade` branch.
- [ ] Replace `app.py`, `feature_extractor.py`, `test_feature_extractor.py`.
- [ ] Keep `train_url_models.py` and `requirements.txt` consistent.
- [ ] Add `models/url_decision_tree.joblib`, `models/url_random_forest.joblib`, `models/url_scanner_metadata.json`.
- [ ] Keep original 30-feature models and reports unchanged.
- [ ] Run unit tests and local Streamlit smoke test.
- [ ] Commit and push; reboot Streamlit Community Cloud if needed.
- [ ] Test only known benign/test URLs in a controlled environment; do not enter credentials or interact with scanned sites.

The uploaded source files did not include the model binaries or ARFF dataset. These must be added from the original project before deployment.
