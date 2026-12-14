# Workforce Attrition & Risk Hotspot Dashboard

An interactive Streamlit dashboard for exploring employee attrition across departments, job roles, demographics, tenure, overtime and business travel.

## Features

- **Attrition Overview:** overall attrition rate, retained-versus-exited distribution, department and role summaries.
- **Department & Role Heatmaps:** department × job-role attrition intensity, with employee counts in each cell.
- **Demographic Explorer:** age-group, gender and education comparisons. Global demographic filters are available in the sidebar.
- **Tenure & Workload:** company-tenure buckets, overtime comparisons, business-travel comparisons, and combined workload-exposure groups.
- **Interactive controls:** department selector, job-role multi-select, company-tenure slider, overtime toggle, frequent-travel toggle, age slider, gender selector and education filter.
- **Export:** download the currently filtered records as a CSV.

## Project structure

```text
Workforce_Attrition_Streamlit_App/
├── app.py
├── requirements.txt
├── README.md
├── data/
│   └── Palo Alto Networks.csv
└── .streamlit/
    └── config.toml
```

## Run on Windows

Open Command Prompt or the VS Code terminal in this folder:

```powershell
py -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

Streamlit will print a local URL, normally `http://localhost:8501`. Open it in your browser.

## Run on macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

## Dataset handling

The app loads `data/Palo Alto Networks.csv` by default. You can also upload a CSV using the sidebar. The app checks for the required columns and supports either numeric attrition codes (`0`/`1`) or common text labels (`No`/`Yes`, `Stayed`/`Left`). It maps `0 = Stayed` and `1 = Left` for display.

The source CSV currently contains 1,470 rows and 31 columns. The source file is retained unchanged in the `data` folder. The app does not delete duplicate rows or impute missing values. It shows warnings when missing cells or duplicate rows are detected.

## KPI definitions

- **Attrition rate:** employees with `Attrition = 1` divided by employees in the selected population.
- **Retention rate:** employees with `Attrition = 0` divided by employees in the selected population.
- **Tenure bands:** 0–1, 2–5, 6–10, 11–20 and 21+ years at company.
- **Workload exposure:** `OverTime = Yes` OR `BusinessTravel = Travel_Frequently`.
- **Observed rate ratio:** attrition rate among workload-exposed employees divided by attrition rate among employees without either defined exposure.

These are descriptive metrics, not causal effects or employee-level predictions. Small groups can produce unstable rates.

## Provenance caveat

The uploaded CSV does not contain company identifiers or source metadata that independently verifies it represents Palo Alto Networks employees. The dashboard uses the supplied project framing, but results should not be presented as confirmed Palo Alto Networks workforce statistics unless the dataset provenance is independently established.
