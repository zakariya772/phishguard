import json
from pathlib import Path
import joblib
import pandas as pd
import streamlit as st
from feature_extractor import extract_features, ScanError

BASE = Path(__file__).resolve().parent
META = json.loads((BASE / 'models' / 'metadata.json').read_text(encoding='utf-8'))
URL_META_PATH = BASE / 'models' / 'url_scanner_metadata.json'
URL_META = json.loads(URL_META_PATH.read_text(encoding='utf-8')) if URL_META_PATH.exists() else None
FEATURES = META['features']
FEATURE_VALUES = META['feature_values']
LABELS = {-1: 'Likely phishing', 1: 'Likely legitimate'}

st.set_page_config(page_title='PhishGuard | URL Scanner', page_icon='🛡️', layout='wide')
st.title('🛡️ PhishGuard')
st.subheader('Machine Learning-Based Phishing Website Detection')
st.caption('Research prototype: URL inspection plus supervised machine-learning classification.')

model_choice = st.sidebar.selectbox('Prediction model', ['Random Forest', 'Decision Tree'])
model_files = {
    'Random Forest': BASE / 'models' / 'url_random_forest.joblib',
    'Decision Tree': BASE / 'models' / 'url_decision_tree.joblib'
}
if not all(path.exists() for path in model_files.values()):
    st.error('URL-scanner models are missing. Run `python train_url_models.py` and redeploy.')
    st.stop()
model = joblib.load(model_files[model_choice])

st.info('Enter a public website URL. PhishGuard will attempt a limited HTTP(S) fetch, inspect available URL/page indicators, and classify the extracted 22-feature record. Eight dataset features requiring historical or third-party reputation sources are not measured by this prototype.')

url = st.text_input('Website URL', placeholder='https://example.com')
scan = st.button('Scan website', type='primary', disabled=not url.strip())
if scan:
    with st.spinner('Validating the destination and inspecting the page…'):
        try:
            feature_dict, scan_info = extract_features(url)
            record = pd.DataFrame([[feature_dict[name] for name in URL_META['features']]], columns=URL_META['features'])
            prediction = int(model.predict(record)[0])
            probabilities = model.predict_proba(record)[0]
            confidence = float(max(probabilities)) * 100
            st.subheader('Scan result')
            if prediction == -1:
                st.error('Prediction: Likely phishing')
            else:
                st.success('Prediction: Likely legitimate')
            st.metric('Model confidence estimate', f'{confidence:.1f}%')
            st.caption('This score is not a calibrated probability or a guarantee of safety. Treat unexpected or suspicious websites cautiously.')
            st.write('**Submitted URL:**', scan_info['submitted_url'])
            st.write('**Final URL:**', scan_info['final_url'])
            st.write('**Redirects followed:**', scan_info['redirect_count'])
            st.write('**Page title:**', scan_info['page_title'])
            with st.expander('Inspect extracted feature values'):
                st.dataframe(pd.DataFrame([feature_dict]).T.rename(columns={0: 'Encoded value'}), use_container_width=True)
            with st.expander('Features not measured'):
                st.write(', '.join(scan_info['features_not_measured']))
        except ScanError as exc:
            st.error(str(exc))
        except Exception as exc:
            st.error(f'The scan could not be completed ({type(exc).__name__}). No classification was produced.')

st.divider()
st.subheader('Model evaluation')
rows = []
for name, metrics in URL_META['metrics'].items():
    rows.append({'Model': name, 'Accuracy': metrics['accuracy'], 'Precision (phishing)': metrics['precision_phishing'], 'Recall (phishing)': metrics['recall_phishing'], 'F1-score (phishing)': metrics['f1_phishing']})
st.dataframe(pd.DataFrame(rows).set_index('Model').style.format('{:.3f}'), use_container_width=True)
st.warning('Scope and safety limitations: PhishGuard does not measure domain registration age, DNS reputation, web traffic rank, PageRank, Google indexing, inbound-link popularity or statistical blacklist status. It refuses private/reserved IP destinations, limits redirects, requires valid HTTPS certificates, limits response size and only accepts HTML pages. Do not submit credentials or sensitive information to a website during testing.')
st.caption('Academic research prototype only. A legitimate prediction does not prove a website is safe.')
