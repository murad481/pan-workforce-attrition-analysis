# PAN Workforce Attrition Analysis

An end-to-end workforce attrition analysis project containing a Streamlit dashboard, six ordered analysis notebooks, the source CSV, and two written project reports.

> **Dataset provenance note:** The supplied CSV is titled `Palo Alto Networks.csv`, but the file itself does not independently verify that the records belong to Palo Alto Networks. Treat all findings as analysis of the supplied dataset, not as confirmed company workforce statistics, unless its provenance is independently established.

## Project structure

```text
PAN_Workforce_Attrition_Analysis/
│
├── app.py                                  # Streamlit dashboard entry point
├── requirements.txt                       # Dashboard dependencies
├── requirements-notebooks.txt             # Dashboard + notebook dependencies
├── README.md
├── .gitignore
│
├── .streamlit/
│   └── config.toml                         # Streamlit theme and server settings
│
├── data/
│   └── Palo Alto Networks.csv              # Source dataset (1,470 rows × 31 columns)
│
├── notebooks/
│   ├── 01_Background_and_Context.ipynb
│   ├── 02_Problem_Statement_Analysis.ipynb
│   ├── 03_Dataset_Fields_Description.ipynb
│   ├── 04_Analytical_Methodology.ipynb
│   ├── 05_Key_Performance_Indicators.ipynb
│   └── 06_Project_Conclusion.ipynb
│
└── reports/
    ├── Executive_Summary_Government_Stakeholders.docx
    └── Research_Paper_Workforce_Attrition.docx
```

## Analysis sequence

Work through the notebooks in this order:

1. **Background and Context** — introduces the problem, dataset and baseline attrition patterns.
2. **Problem Statement Analysis** — investigates the main workforce attrition questions.
3. **Dataset Fields Description** — documents the dataset fields, categories and coding.
4. **Analytical Methodology** — explains data validation, preparation and descriptive analysis methods.
5. **Key Performance Indicators** — calculates and consolidates the project KPIs.
6. **Project Conclusion** — summarizes findings, recommendations and limitations.

The notebooks look for the CSV in the project `data/` folder. Keep the folder and filename unchanged unless you also update the dataset paths in the notebooks and dashboard.

## Run the Streamlit dashboard locally (Windows)

Open PowerShell or the VS Code terminal in the project root (the folder containing `app.py`) and run:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

The dashboard normally opens at `http://localhost:8501`.

### Run on macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

## Run the analysis notebooks

From the project root, install the notebook environment:

```powershell
pip install -r requirements-notebooks.txt
jupyter lab
```

Then open the `notebooks/` folder and run notebooks from **01** through **06**. If you use Jupyter Notebook instead of JupyterLab, `jupyter notebook` also works.

## Deploy on Streamlit Community Cloud

The repository layout is prepared so that the Streamlit app and its data file are both reachable from the project root.

1. Push the complete project structure to the GitHub repository.
2. Open [Streamlit Community Cloud](https://share.streamlit.io/) and choose **Create app**.
3. Select the GitHub repository and branch, then use:

   | Streamlit field | Value |
   |---|---|
   | Repository | `murad481/pan-workforce-attrition-analysis` |
   | Branch | `main` |
   | Main file path | `app.py` |

4. Choose **Deploy**. Streamlit Cloud will install the dashboard packages from the root `requirements.txt`.

**Important:** Select `app.py` as the main file path. Do not select the old `Streamlit_App/app.py` path; that duplicate folder has been removed. The app loads `data/Palo Alto Networks.csv` relative to the root `app.py` file.

## Dashboard features

- Overall attrition and retention KPIs.
- Retained-versus-exited employee distribution.
- Department and job-role attrition comparisons and heatmap.
- Age, gender and education comparisons.
- Tenure, overtime and business-travel analysis.
- Global filters and filtered-record CSV export.
- CSV upload option as an alternative to the included dataset.

## KPI definitions and interpretation

- **Attrition rate:** employees with `Attrition = 1` divided by employees in the selected population.
- **Retention rate:** employees with `Attrition = 0` divided by employees in the selected population.
- **Workload exposure:** `OverTime = Yes` OR `BusinessTravel = Travel_Frequently`.
- **Observed rate ratio:** attrition rate among workload-exposed employees divided by the attrition rate among employees without either defined exposure.

These are descriptive comparisons, not causal effects or employee-level predictions. Small groups can produce unstable rates. Do not use demographic patterns as the basis for individual employment decisions.

## Data quality notes

The dashboard validates the required fields, recognizes numeric `0/1` and common text encodings for attrition, and reports missing cells or duplicate rows without silently removing them. The supplied CSV currently contains 1,470 records and 31 columns, with `Attrition = 0` for 1,233 records and `Attrition = 1` for 237 records.

## Repository

[GitHub: murad481/pan-workforce-attrition-analysis](https://github.com/murad481/pan-workforce-attrition-analysis)
