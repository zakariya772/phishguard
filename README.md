# PhishGuard — URL inspection + machine-learning prototype

PhishGuard accepts a public HTTP(S) URL, performs a bounded HTML fetch, extracts 22 indicators that can be approximated from the URL and retrieved page, and classifies the resulting feature vector with a Decision Tree or Random Forest trained on the corresponding 22-feature subset of the UCI Phishing Websites dataset.

## Important research scope

The original UCI dataset contains 30 pre-extracted features. Eight require historical or external reputation information not reliably available from a single page fetch: domain-registration length, domain age, DNS record history/reputation, web-traffic rank, PageRank, Google indexing, inbound-link count and statistical-report/blacklist status. This implementation does **not** invent these values. It excludes those eight columns and retrains separate URL-scanner models using the 22-feature subset. Consequently:

- `decision_tree.joblib` and `random_forest.joblib` remain the original 30-feature models for the manual-feature workflow/reproducibility.
- `url_decision_tree.joblib` and `url_random_forest.joblib` are the new 22-feature models used by the URL scanner.
- The old 30-feature model scores must not be presented as the URL-scanner model scores. Use `reports/url_scanner_evaluation.json` for the latter.
- Extracted values are heuristic approximations of the dataset's feature definitions. This is a research prototype, not a production anti-phishing service. The dataset is historical and the scanner needs external real-world validation before effectiveness claims.

## Run locally (Windows)

```bash
py -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python train_url_models.py
streamlit run app.py
```

The original models and report are retained. `train_url_models.py` creates the URL-scanner models and their separate evaluation report.

## Scanner behavior and safety controls

- Accepts HTTP and HTTPS URLs only; adds HTTPS when the scheme is omitted.
- Rejects embedded credentials, non-HTTP(S) schemes, localhost/private/reserved IP destinations and any redirect that resolves to a non-public address.
- Follows at most four redirects manually, with connect/read timeouts, certificate verification, an HTML content-type requirement and a 1.5 MB response limit.
- Does not execute JavaScript, submit forms, log in, download arbitrary files or interact with page controls.
- Uses a DNS preflight check before each request. This is a student prototype, not a hardened network sandbox; DNS rebinding and infrastructure-level risks cannot be ruled out completely. Do not expose it as a general-purpose public URL-fetching service without a hardened egress proxy/network isolation and independent security review.

## Feature extraction notes

The extractor derives URL structure and selected HTML indicators such as external resources, anchors, forms, favicon references, event handlers, pop-ups and iframes. Some thresholds are heuristic interpretations of the dataset's categorical feature encoding. `Redirect` is derived from the observed redirect count. SSL state is represented as valid HTTPS (1) or HTTP (0); invalid TLS connections fail the scan rather than being assigned a fabricated feature value.

The eight excluded features are documented in the application interface and scan output. A failed fetch produces no prediction; PhishGuard does not silently fill missing values.

## Academic citation

Mohammad, R., & McCluskey, L. (2012). *Phishing Websites* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C51W2X (CC BY 4.0).

## Limitations

The training data is historical; extracted feature values are heuristic; external reputation features are omitted; some sites block automated retrieval or require JavaScript; and model confidence is not a calibrated probability. A "Likely legitimate" output is not a safety guarantee.
