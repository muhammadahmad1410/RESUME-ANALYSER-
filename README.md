# AI Resume Matching System

An NLP-powered Streamlit application that evaluates resumes against job descriptions, computes semantic similarity and heuristic ATS scores, highlights matched/missing skills, and extracts candidate information.

## Why This Redesign Deploys Cleanly on Streamlit Cloud

1. **Cloud-Safe Default Model (`all-MiniLM-L6-v2`)**: Uses `all-MiniLM-L6-v2` (~80 MB) on CPU instead of `all-mpnet-base-v2` (~420 MB), preventing out-of-memory (OOM) crashes on Streamlit Community Cloud's 1 GB RAM containers. You can still switch to `all-mpnet-base-v2` or `TF-IDF` in **Settings**.
2. **Automatic TF-IDF Fallback**: If Hugging Face Hub is unreachable or memory is tight, the matching engine falls back seamlessly to `scikit-learn` TF-IDF cosine similarity without crashing.
3. **CPU-Only PyTorch Wheels**: `requirements.txt` uses `--extra-index-url https://download.pytorch.org/whl/cpu` so cloud builds skip multi-gigabyte CUDA downloads and install fast.
4. **Correct Package Names**: Uses `pdfminer.six` (not `pdfminer`) and `python-docx` (not `docx`).
5. **Modular VS Code Structure**: Clean separation across `app.py`, `src/`, `.streamlit/config.toml`, `.vscode/`, and `tests/`.

## Project Structure

```text
ai-resume-matching-system/
├── data/
│   └── training_resumes_60.json  # 60 labeled training resumes across 8 roles
├── models/
│   ├── ats_model.joblib          # Trained 60-resume TF-IDF + Ridge regressor
│   └── training_metrics.json     # 5-fold cross-validation metrics
├── scripts/
│   └── train_model.py            # Re-train script (outputs joblib + JS weights)
├── docs/                         # Static HTML/CSS/JS app for GitHub Pages
│   ├── index.html
│   ├── styles.css
│   ├── app.js
│   └── trained_model.js          # Exported 60-resume IDF & weights for browser
├── app.py                        # Streamlit entry point & router
├── requirements.txt              # Cloud deployment dependencies (CPU PyTorch + MiniLM)
├── requirements-light.txt        # Optional zero-PyTorch dependencies (TF-IDF / Trained ML)
├── .streamlit/
│   └── config.toml               # Production server & theme settings
├── .vscode/
│   ├── launch.json               # F5 debugging configuration
│   └── settings.json             # Workspace Python & pytest config
├── src/
│   ├── config.py                 # Theme colors, CSS, skills & education rules
│   ├── extractor.py              # PDF/DOCX/TXT parsing, PII masking, candidate info
│   ├── model.py                  # Trained ML + Transformer + TF-IDF ATS scoring
│   ├── ui.py                     # Reusable HTML cards, charts, sidebar, topbar
│   └── pages.py                  # Dashboard, Analyzer, History, Settings, About pages
└── tests/
    └── test_analyzer.py          # Unit tests for extraction, training artifacts & scoring
```

## Re-Training the Model

To regenerate/re-train the model on the 60-resume dataset (or your own updated `data/training_resumes_60.json`):

```powershell
python scripts/train_model.py
```

## Option 1: Deploy to GitHub Pages (HTML + CSS + JavaScript)

GitHub Pages only serves static HTML/CSS/JS files (it cannot run Python/Streamlit directly). Use the `docs/` folder for GitHub Pages:

1. Push this repository to GitHub.
2. Open your repository **Settings -> Pages**.
3. Under **Build and deployment**, set **Source** to `Deploy from a branch`.
4. Select branch `main` and folder `/docs`, then click **Save**.
5. Your live static web app will be published at `https://<your-username>.github.io/<repo-name>/`.

## Option 2: Running & Deploying the Python / Streamlit Version

### Running in VS Code

1. Open the `ai-resume-matching-system` folder in VS Code.
2. Create and activate a virtual environment:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
3. Run the app:
   ```powershell
   streamlit run app.py
   ```
   Or press **F5** using the included `.vscode/launch.json` configuration.

### Deploying to Streamlit Community Cloud

1. Push this project folder to a GitHub repository.
2. Go to [share.streamlit.io](https://share.streamlit.io/) and click **New app**.
3. Select your repository, branch, and set **Main file path** to `app.py`.
4. Under **Advanced settings**, choose **Python 3.11**.
5. Click **Deploy!**

> **Tip:** If you want ultra-fast (<15s) deployments with zero model downloads, rename `requirements-light.txt` to `requirements.txt` and set `DEFAULT_MODEL = "tfidf"` in `src/config.py`.
