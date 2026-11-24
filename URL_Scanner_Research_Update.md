# Research documentation update: URL scanning extension

## Scope of the extension
The original prototype accepted 30 manually supplied, pre-extracted UCI website indicators. The extended prototype accepts a public HTTP(S) URL, retrieves a bounded HTML response, extracts 22 indicators from the URL and returned page, and applies separately trained Decision Tree or Random Forest classifiers. It does not claim to calculate all 30 original UCI attributes.

## Feature availability
Eight original attributes are excluded because this implementation does not have dependable historical or third-party data sources for them: domain registration length, age of domain, DNS record history/reputation, web traffic rank, PageRank, Google index status, links pointing to the page, and statistical-report/blacklist status. Missing values are not fabricated. The URL-scanner classifiers are retrained on the 22-feature subset, so their scores must be reported separately from the original 30-feature models.

## URL-scanner experimental procedure
The 11,055-row ARFF dataset was grouped by the 22 selected feature columns. Feature patterns with conflicting target labels were removed, and exact repeated feature patterns were collapsed. This yielded 2,666 unique, unambiguous records. A stratified 80:20 train/test split with random_state=42 produced 2,132 training records and 534 test records. The same split was used for both classifiers.

## URL-scanner evaluation results

| Metric | Decision Tree | Random Forest |
|---|---:|---:|
| Accuracy | 93.45% | 96.63% |
| Precision (phishing) | 91.73% | 97.99% |
| Recall (phishing) | 94.94% | 94.94% |
| F1-score (phishing) | 93.31% | 96.44% |

Confusion matrices use row/column order [-1 phishing, 1 legitimate]:

- Decision Tree: `[[244, 13], [22, 255]]`
- Random Forest: `[[244, 13], [5, 272]]`

These metrics evaluate models on a held-out subset of historical, pre-extracted dataset records. They do **not** establish real-world URL-scanning accuracy. The feature extractor uses heuristic approximations for some dataset encodings, so the live URL-to-feature pipeline requires a separately labelled real-URL validation study before claims about operational detection performance can be made.

## Security and operational constraints
The scanner accepts HTTP(S) only, rejects embedded credentials, performs DNS checks against private/reserved destinations before requests and redirects, limits redirects to four, uses connection/read timeouts, verifies TLS certificates, accepts HTML responses only, and limits response size to 1.5 MB. It does not execute JavaScript or submit forms. DNS preflight is a useful control but is not equivalent to a hardened network egress sandbox; DNS rebinding and infrastructure-level risks cannot be fully excluded. Public deployment should be treated as an academic demonstration and reviewed before broader use.

## Updated conclusion wording
The extended prototype demonstrates a URL-to-feature-to-classification workflow for a defined subset of UCI website indicators. It is a proof of concept rather than a complete production phishing scanner. Its predictions are constrained by historical training data, heuristic extraction, unavailable reputation features, inaccessible or JavaScript-dependent pages, and the absence of independent real-world URL validation. Future work should integrate trustworthy domain-registration and reputation sources, use a hardened isolated fetch service, and evaluate on a recent independently labelled collection of live URLs.
