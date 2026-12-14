from __future__ import annotations

import io
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


# -----------------------------------------------------------------------------
# App configuration and theme
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="Workforce Attrition Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      .block-container {padding-top: 1.8rem; padding-bottom: 2.5rem;}
      [data-testid="stMetric"] {
        background: rgba(128, 128, 128, 0.07);
        border: 1px solid rgba(128, 128, 128, 0.16);
        padding: 14px 16px;
        border-radius: 12px;
      }
      .section-note {color: #64748b; font-size: 0.92rem;}
      .small-note {color: #64748b; font-size: 0.80rem;}
      div[data-testid="stTabs"] button {font-weight: 600;}
    </style>
    """,
    unsafe_allow_html=True,
)


# -----------------------------------------------------------------------------
# Constants
# -----------------------------------------------------------------------------
DATA_FILE = Path(__file__).parent / "data" / "Palo Alto Networks.csv"
REQUIRED_COLUMNS = {
    "Age",
    "Attrition",
    "BusinessTravel",
    "Department",
    "DistanceFromHome",
    "Education",
    "EducationField",
    "Gender",
    "JobRole",
    "MaritalStatus",
    "OverTime",
    "TotalWorkingYears",
    "YearsAtCompany",
    "YearsInCurrentRole",
    "YearsSinceLastPromotion",
    "YearsWithCurrManager",
    "EnvironmentSatisfaction",
    "JobInvolvement",
    "JobSatisfaction",
    "RelationshipSatisfaction",
    "WorkLifeBalance",
    "MonthlyIncome",
}

EDUCATION_LABELS = {
    1: "Below College",
    2: "College",
    3: "Bachelor",
    4: "Master",
    5: "Doctor",
}

PLOTLY_TEMPLATE = "plotly_white"


# -----------------------------------------------------------------------------
# Data loading and preparation
# -----------------------------------------------------------------------------
@st.cache_data(show_spinner="Loading employee data...")
def read_uploaded_csv(file_bytes: bytes) -> pd.DataFrame:
    return pd.read_csv(io.BytesIO(file_bytes))


@st.cache_data(show_spinner="Loading employee data...")
def read_local_csv(file_path: str) -> pd.DataFrame:
    return pd.read_csv(file_path)


def prepare_data(raw: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Validate the required schema and create safe analysis columns.

    Attrition supports the dataset's numeric 0/1 encoding and common Yes/No labels.
    The original source columns are retained; AttritionLabel is an added display
    column and is not used as a model feature.
    """
    if raw.empty:
        raise ValueError("The uploaded CSV contains no records.")

    missing_columns = sorted(REQUIRED_COLUMNS - set(raw.columns))
    if missing_columns:
        raise ValueError(
            "The CSV is missing required columns: " + ", ".join(missing_columns)
        )

    df = raw.copy()
    notes: list[str] = []

    # Standardize whitespace in text fields without changing their meaning.
    text_columns = df.select_dtypes(include=["object", "string"]).columns
    for column in text_columns:
        df[column] = df[column].astype("string").str.strip()

    # Normalize Attrition to 0 = Stayed and 1 = Left.
    attrition_numeric = pd.to_numeric(df["Attrition"], errors="coerce")
    if attrition_numeric.notna().all():
        df["Attrition"] = attrition_numeric
    else:
        normalized = df["Attrition"].astype("string").str.strip().str.lower()
        mapped = normalized.map(
            {
                "1": 1,
                "0": 0,
                "yes": 1,
                "no": 0,
                "left": 1,
                "stayed": 0,
                "true": 1,
                "false": 0,
            }
        )
        df["Attrition"] = mapped

    invalid_attrition = df["Attrition"].isna() | ~df["Attrition"].isin([0, 1])
    if invalid_attrition.any():
        examples = raw.loc[invalid_attrition, "Attrition"].astype(str).unique()[:5]
        raise ValueError(
            "Attrition must contain only 0/1 or Yes/No values. "
            f"Unexpected examples: {', '.join(examples)}"
        )

    df["Attrition"] = df["Attrition"].astype(int)
    df["AttritionLabel"] = df["Attrition"].map({0: "Stayed", 1: "Left"})

    numeric_columns = [
        "Age",
        "DistanceFromHome",
        "Education",
        "TotalWorkingYears",
        "YearsAtCompany",
        "YearsInCurrentRole",
        "YearsSinceLastPromotion",
        "YearsWithCurrManager",
        "EnvironmentSatisfaction",
        "JobInvolvement",
        "JobSatisfaction",
        "RelationshipSatisfaction",
        "WorkLifeBalance",
        "MonthlyIncome",
    ]
    for column in numeric_columns:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    missing_cells = int(df.isna().sum().sum())
    duplicate_rows = int(df.duplicated().sum())
    if missing_cells:
        notes.append(
            f"There are {missing_cells:,} missing cells. Charts use available values "
            "for each field; missing records are not silently deleted."
        )
    if duplicate_rows:
        notes.append(
            f"There are {duplicate_rows:,} exact duplicate rows. They are retained "
            "in the dashboard and should be reviewed before formal reporting."
        )

    return df, notes


def attrition_summary(data: pd.DataFrame) -> dict[str, float | int]:
    total = int(len(data))
    left = int(data["Attrition"].sum()) if total else 0
    stayed = total - left
    rate = (left / total * 100) if total else 0.0
    return {
        "total": total,
        "left": left,
        "stayed": stayed,
        "attrition_rate": rate,
        "retention_rate": (stayed / total * 100) if total else 0.0,
    }


def grouped_attrition(data: pd.DataFrame, group_column: str) -> pd.DataFrame:
    if data.empty or group_column not in data.columns:
        return pd.DataFrame(
            columns=[group_column, "Employees", "Employees Left", "Attrition Rate (%)"]
        )

    result = (
        data.groupby(group_column, dropna=False)
        .agg(Employees=("Attrition", "size"), **{"Employees Left": ("Attrition", "sum")})
        .reset_index()
    )
    result["Attrition Rate (%)"] = np.where(
        result["Employees"] > 0,
        result["Employees Left"] / result["Employees"] * 100,
        0,
    )
    return result.sort_values("Attrition Rate (%)", ascending=False)


def format_rate(value: float) -> str:
    return f"{value:.2f}%"


def make_age_groups(data: pd.DataFrame) -> pd.Series:
    return pd.cut(
        data["Age"],
        bins=[-np.inf, 25, 35, 45, 55, np.inf],
        labels=["≤25", "26–35", "36–45", "46–55", "56+"],
        right=True,
    )


def make_tenure_groups(data: pd.DataFrame) -> pd.Series:
    return pd.cut(
        data["YearsAtCompany"],
        bins=[-np.inf, 1, 5, 10, 20, np.inf],
        labels=["0–1 years", "2–5 years", "6–10 years", "11–20 years", "21+ years"],
        right=True,
    )


def empty_chart_message(message: str = "No records match the current filters.") -> None:
    st.info(message)


# -----------------------------------------------------------------------------
# Load the CSV (local file by default; upload is available as a fallback)
# -----------------------------------------------------------------------------
st.sidebar.title("📊 Workforce Analytics")
st.sidebar.caption("Interactive employee attrition dashboard")

uploaded = st.sidebar.file_uploader(
    "Upload employee CSV",
    type=["csv"],
    help="By default, the app loads data/Palo Alto Networks.csv from this project.",
)

try:
    if uploaded is not None:
        raw_df = read_uploaded_csv(uploaded.getvalue())
        source_label = uploaded.name
    elif DATA_FILE.exists():
        raw_df = read_local_csv(str(DATA_FILE))
        source_label = DATA_FILE.name
    else:
        st.title("Workforce Attrition Analytics")
        st.warning(
            "The default CSV was not found. Upload the employee CSV using the "
            "sidebar file uploader."
        )
        st.stop()

    df, data_notes = prepare_data(raw_df)
except Exception as exc:
    st.error(f"Unable to load the dataset: {exc}")
    st.stop()


# -----------------------------------------------------------------------------
# Sidebar filters
# -----------------------------------------------------------------------------
st.sidebar.divider()
st.sidebar.subheader("Global filters")

all_departments = sorted(df["Department"].dropna().astype(str).unique().tolist())
department_options = ["All departments"] + all_departments
selected_department = st.sidebar.selectbox("Department", department_options, index=0)

all_roles = sorted(df["JobRole"].dropna().astype(str).unique().tolist())
selected_roles = st.sidebar.multiselect(
    "Job role",
    options=all_roles,
    default=all_roles,
    help="Select one or more roles. Clear the selection to show no roles.",
)

min_tenure = int(df["YearsAtCompany"].min()) if df["YearsAtCompany"].notna().any() else 0
max_tenure = int(df["YearsAtCompany"].max()) if df["YearsAtCompany"].notna().any() else 0
tenure_range = st.sidebar.slider(
    "Years at company",
    min_value=min_tenure,
    max_value=max_tenure,
    value=(min_tenure, max_tenure),
    help="Filters employees using their recorded company tenure.",
)

overtime_only = st.sidebar.toggle(
    "Overtime employees only",
    value=False,
    help="When enabled, keeps employees with OverTime = Yes.",
)
frequent_travel_only = st.sidebar.toggle(
    "Frequent business travelers only",
    value=False,
    help="When enabled, keeps employees with BusinessTravel = Travel_Frequently.",
)

with st.sidebar.expander("Demographic filters", expanded=False):
    age_min = int(df["Age"].min()) if df["Age"].notna().any() else 18
    age_max = int(df["Age"].max()) if df["Age"].notna().any() else 60
    age_range = st.slider(
        "Age range",
        min_value=age_min,
        max_value=age_max,
        value=(age_min, age_max),
    )
    gender_options = ["All"] + sorted(df["Gender"].dropna().astype(str).unique().tolist())
    selected_gender = st.selectbox("Gender", gender_options)
    education_codes = sorted(
        pd.to_numeric(df["Education"], errors="coerce").dropna().astype(int).unique().tolist()
    )
    education_options = [
        f"{code} — {EDUCATION_LABELS.get(code, 'Other')}" for code in education_codes
    ]
    selected_education_labels = st.multiselect(
        "Education level",
        options=education_options,
        default=education_options,
    )
    selected_education = [int(label.split(" — ")[0]) for label in selected_education_labels]

filtered = df.copy()
if selected_department != "All departments":
    filtered = filtered[filtered["Department"].astype(str) == selected_department]
if selected_roles:
    filtered = filtered[filtered["JobRole"].astype(str).isin(selected_roles)]
else:
    filtered = filtered.iloc[0:0]
filtered = filtered[filtered["YearsAtCompany"].between(*tenure_range, inclusive="both")]
if overtime_only:
    filtered = filtered[filtered["OverTime"].astype(str).str.lower() == "yes"]
if frequent_travel_only:
    filtered = filtered[
        filtered["BusinessTravel"].astype(str).str.lower() == "travel_frequently"
    ]
filtered = filtered[filtered["Age"].between(*age_range, inclusive="both")]
if selected_gender != "All":
    filtered = filtered[filtered["Gender"].astype(str) == selected_gender]
if selected_education:
    filtered = filtered[filtered["Education"].isin(selected_education)]
else:
    filtered = filtered.iloc[0:0]


# -----------------------------------------------------------------------------
# Page header and data quality notes
# -----------------------------------------------------------------------------
st.title("Workforce Attrition & Risk Hotspot Dashboard")
st.markdown(
    "Explore attrition patterns across departments, job roles, demographics, "
    "employee tenure, overtime, and business travel."
)
st.caption(f"Data source: {source_label} · {len(df):,} source records")

st.warning(
    "Dataset provenance is not independently verified. The dashboard uses the "
    "Palo Alto Networks project framing supplied with the project; do not present "
    "the results as confirmed company workforce statistics without source validation."
)
for note in data_notes:
    st.warning(note)

if filtered.empty:
    st.warning("No employees match the selected filters. Adjust the sidebar filters.")

summary = attrition_summary(filtered)

# Top-line filtered KPIs
kpi_cols = st.columns(4)
kpi_cols[0].metric("Employees in view", f"{summary['total']:,}")
kpi_cols[1].metric(
    "Attrition rate",
    format_rate(float(summary["attrition_rate"])),
)
kpi_cols[2].metric("Employees left", f"{summary['left']:,}")
kpi_cols[3].metric(
    "Employees retained",
    f"{summary['stayed']:,}",
    delta=format_rate(float(summary["retention_rate"])) + " retention",
)

st.markdown(
    "<p class='small-note'>All dashboard metrics and charts below use the current "
    "filtered population. The attrition rate is employees who left divided by "
    "employees in the selected population.</p>",
    unsafe_allow_html=True,
)

# If the user chooses an empty population, still render app tabs and explanations.
tab_overview, tab_heatmap, tab_demographic, tab_tenure = st.tabs(
    [
        "📌 Attrition Overview",
        "🧩 Department & Role Heatmaps",
        "👥 Demographic Explorer",
        "⏱️ Tenure & Workload",
    ]
)


# -----------------------------------------------------------------------------
# Tab 1: Attrition overview
# -----------------------------------------------------------------------------
with tab_overview:
    st.subheader("Attrition overview")
    if filtered.empty:
        empty_chart_message()
    else:
        left_col, right_col = st.columns([1, 1.35])
        with left_col:
            status_counts = (
                filtered["AttritionLabel"]
                .value_counts()
                .reindex(["Stayed", "Left"], fill_value=0)
                .rename_axis("Employee status")
                .reset_index(name="Employees")
            )
            fig_status = px.pie(
                status_counts,
                names="Employee status",
                values="Employees",
                hole=0.62,
                title="Retained vs exited employees",
                color="Employee status",
                color_discrete_map={"Stayed": "#16a085", "Left": "#e76f51"},
                template=PLOTLY_TEMPLATE,
            )
            fig_status.update_traces(textposition="inside", textinfo="percent+label")
            fig_status.update_layout(margin=dict(t=55, b=15, l=10, r=10), height=360)
            st.plotly_chart(fig_status, use_container_width=True)

        with right_col:
            dept_rates = grouped_attrition(filtered, "Department").sort_values(
                "Attrition Rate (%)", ascending=True
            )
            fig_dept = px.bar(
                dept_rates,
                x="Attrition Rate (%)",
                y="Department",
                orientation="h",
                text=dept_rates["Attrition Rate (%)"].map(lambda x: f"{x:.1f}%"),
                title="Department attrition rate",
                labels={"Attrition Rate (%)": "Attrition rate", "Department": "Department"},
                template=PLOTLY_TEMPLATE,
                color="Attrition Rate (%)",
                color_continuous_scale="RdYlGn_r",
            )
            fig_dept.update_layout(
                coloraxis_showscale=False,
                margin=dict(t=55, b=15, l=10, r=10),
                height=360,
            )
            st.plotly_chart(fig_dept, use_container_width=True)

        role_rates = grouped_attrition(filtered, "JobRole").sort_values(
            "Attrition Rate (%)", ascending=True
        )
        fig_roles = px.bar(
            role_rates,
            x="Attrition Rate (%)",
            y="JobRole",
            orientation="h",
            text=role_rates["Attrition Rate (%)"].map(lambda x: f"{x:.1f}%"),
            title="Role-wise attrition rate",
            labels={"Attrition Rate (%)": "Attrition rate", "JobRole": "Job role"},
            template=PLOTLY_TEMPLATE,
            color="Attrition Rate (%)",
            color_continuous_scale="RdYlGn_r",
        )
        fig_roles.update_layout(
            coloraxis_showscale=False, margin=dict(t=55, b=15, l=10, r=10), height=460
        )
        st.plotly_chart(fig_roles, use_container_width=True)

        st.markdown("#### Department summary")
        dept_table = grouped_attrition(filtered, "Department").rename(
            columns={"Department": "Department"}
        )
        dept_table["Attrition Rate (%)"] = dept_table["Attrition Rate (%)"].round(2)
        st.dataframe(dept_table, use_container_width=True, hide_index=True)


# -----------------------------------------------------------------------------
# Tab 2: Department and role heatmaps
# -----------------------------------------------------------------------------
with tab_heatmap:
    st.subheader("Department & role attrition hotspots")
    st.markdown(
        "<p class='section-note'>Each cell shows the attrition rate for one "
        "department–job-role combination. Small groups should be interpreted cautiously.</p>",
        unsafe_allow_html=True,
    )
    if filtered.empty:
        empty_chart_message()
    else:
        heat_data = (
            filtered.groupby(["Department", "JobRole"], dropna=False)
            .agg(Employees=("Attrition", "size"), Left=("Attrition", "sum"))
            .reset_index()
        )
        heat_data["Attrition Rate (%)"] = np.where(
            heat_data["Employees"] > 0,
            heat_data["Left"] / heat_data["Employees"] * 100,
            np.nan,
        )
        heat_pivot = heat_data.pivot(
            index="Department", columns="JobRole", values="Attrition Rate (%)"
        )
        count_pivot = heat_data.pivot(
            index="Department", columns="JobRole", values="Employees"
        ).reindex(index=heat_pivot.index, columns=heat_pivot.columns)
        text_values = []
        for dept in heat_pivot.index:
            row_text = []
            for role in heat_pivot.columns:
                value = heat_pivot.loc[dept, role]
                count = count_pivot.loc[dept, role]
                row_text.append(
                    "—" if pd.isna(value) else f"{value:.1f}%<br>n={int(count)}"
                )
            text_values.append(row_text)

        heat_fig = go.Figure(
            data=go.Heatmap(
                z=heat_pivot.to_numpy(dtype=float),
                x=heat_pivot.columns.astype(str).tolist(),
                y=heat_pivot.index.astype(str).tolist(),
                text=text_values,
                texttemplate="%{text}",
                colorscale="RdYlGn_r",
                zmin=0,
                zmax=50,
                colorbar=dict(title="Attrition<br>(%)"),
                hovertemplate=(
                    "Department: %{y}<br>Job role: %{x}<br>Attrition rate: %{z:.2f}%"
                    "<extra></extra>"
                ),
            )
        )
        heat_fig.update_layout(
            title="Department × job role attrition heatmap",
            template=PLOTLY_TEMPLATE,
            height=470,
            margin=dict(t=60, b=120, l=25, r=20),
            xaxis=dict(tickangle=-35),
        )
        st.plotly_chart(heat_fig, use_container_width=True)

        left, right = st.columns(2)
        with left:
            st.markdown("#### Departments ranked by attrition")
            top_departments = grouped_attrition(filtered, "Department")
            top_departments["Attrition Rate (%)"] = top_departments[
                "Attrition Rate (%)"
            ].round(2)
            st.dataframe(top_departments, hide_index=True, use_container_width=True)
        with right:
            st.markdown("#### Job roles ranked by attrition")
            top_roles = grouped_attrition(filtered, "JobRole")
            top_roles["Attrition Rate (%)"] = top_roles["Attrition Rate (%)"].round(2)
            st.dataframe(top_roles, hide_index=True, use_container_width=True)


# -----------------------------------------------------------------------------
# Tab 3: Demographic attrition explorer
# -----------------------------------------------------------------------------
with tab_demographic:
    st.subheader("Demographic attrition explorer")
    if filtered.empty:
        empty_chart_message()
    else:
        demo = filtered.copy()
        demo["Age Group"] = make_age_groups(demo)
        demo["Education Label"] = demo["Education"].map(EDUCATION_LABELS).fillna(
            demo["Education"].astype("string")
        )

        age_rates = grouped_attrition(demo.dropna(subset=["Age Group"]), "Age Group")
        gender_rates = grouped_attrition(demo, "Gender")
        education_rates = grouped_attrition(demo, "Education Label")

        c1, c2 = st.columns(2)
        with c1:
            age_rates = age_rates.sort_values("Age Group")
            age_fig = px.bar(
                age_rates,
                x="Age Group",
                y="Attrition Rate (%)",
                text=age_rates["Attrition Rate (%)"].map(lambda x: f"{x:.1f}%"),
                title="Attrition by age group",
                template=PLOTLY_TEMPLATE,
                color="Attrition Rate (%)",
                color_continuous_scale="RdYlGn_r",
            )
            age_fig.update_layout(coloraxis_showscale=False, height=380)
            st.plotly_chart(age_fig, use_container_width=True)
        with c2:
            gender_fig = px.bar(
                gender_rates,
                x="Gender",
                y="Attrition Rate (%)",
                text=gender_rates["Attrition Rate (%)"].map(lambda x: f"{x:.1f}%"),
                title="Attrition by gender",
                template=PLOTLY_TEMPLATE,
                color="Attrition Rate (%)",
                color_continuous_scale="RdYlGn_r",
            )
            gender_fig.update_layout(coloraxis_showscale=False, height=380)
            st.plotly_chart(gender_fig, use_container_width=True)

        education_fig = px.bar(
            education_rates.sort_values("Education Label"),
            x="Education Label",
            y="Attrition Rate (%)",
            text=education_rates.sort_values("Education Label")[
                "Attrition Rate (%)"
            ].map(lambda x: f"{x:.1f}%"),
            title="Attrition by education level",
            template=PLOTLY_TEMPLATE,
            color="Attrition Rate (%)",
            color_continuous_scale="RdYlGn_r",
        )
        education_fig.update_layout(coloraxis_showscale=False, height=380)
        st.plotly_chart(education_fig, use_container_width=True)

        st.caption(
            "Demographic comparisons are descriptive. They should not be used to "
            "make individual employment decisions or treated as causal explanations."
        )


# -----------------------------------------------------------------------------
# Tab 4: Tenure and workload analysis
# -----------------------------------------------------------------------------
with tab_tenure:
    st.subheader("Tenure & workload analysis")
    if filtered.empty:
        empty_chart_message()
    else:
        tenure_data = filtered.copy()
        tenure_data["Tenure Band"] = make_tenure_groups(tenure_data)
        tenure_rates = grouped_attrition(
            tenure_data.dropna(subset=["Tenure Band"]), "Tenure Band"
        )
        tenure_order = ["0–1 years", "2–5 years", "6–10 years", "11–20 years", "21+ years"]
        tenure_rates["Tenure Band"] = pd.Categorical(
            tenure_rates["Tenure Band"], categories=tenure_order, ordered=True
        )
        tenure_rates = tenure_rates.sort_values("Tenure Band")

        tenure_fig = px.bar(
            tenure_rates,
            x="Tenure Band",
            y="Attrition Rate (%)",
            text=tenure_rates["Attrition Rate (%)"].map(lambda x: f"{x:.1f}%"),
            title="Attrition by years at company",
            template=PLOTLY_TEMPLATE,
            color="Attrition Rate (%)",
            color_continuous_scale="RdYlGn_r",
        )
        tenure_fig.update_layout(coloraxis_showscale=False, height=390)
        st.plotly_chart(tenure_fig, use_container_width=True)

        overtime_rates = grouped_attrition(filtered, "OverTime")
        travel_rates = grouped_attrition(filtered, "BusinessTravel")
        c1, c2 = st.columns(2)
        with c1:
            overtime_fig = px.bar(
                overtime_rates,
                x="OverTime",
                y="Attrition Rate (%)",
                text=overtime_rates["Attrition Rate (%)"].map(lambda x: f"{x:.1f}%"),
                title="Overtime vs attrition",
                template=PLOTLY_TEMPLATE,
                color="Attrition Rate (%)",
                color_continuous_scale="RdYlGn_r",
            )
            overtime_fig.update_layout(coloraxis_showscale=False, height=360)
            st.plotly_chart(overtime_fig, use_container_width=True)
        with c2:
            travel_fig = px.bar(
                travel_rates,
                x="BusinessTravel",
                y="Attrition Rate (%)",
                text=travel_rates["Attrition Rate (%)"].map(lambda x: f"{x:.1f}%"),
                title="Business travel vs attrition",
                template=PLOTLY_TEMPLATE,
                color="Attrition Rate (%)",
                color_continuous_scale="RdYlGn_r",
            )
            travel_fig.update_layout(coloraxis_showscale=False, height=360)
            st.plotly_chart(travel_fig, use_container_width=True)

        workload = filtered.copy()
        workload["Overtime Exposure"] = workload["OverTime"].astype(str).str.lower().eq("yes")
        workload["Frequent Travel Exposure"] = (
            workload["BusinessTravel"].astype(str).str.lower() == "travel_frequently"
        )
        workload["Workload Exposure Group"] = np.select(
            [
                workload["Overtime Exposure"] & workload["Frequent Travel Exposure"],
                workload["Overtime Exposure"],
                workload["Frequent Travel Exposure"],
            ],
            ["Both exposures", "Overtime only", "Frequent travel only"],
            default="Neither exposure",
        )
        exposure_rates = grouped_attrition(workload, "Workload Exposure Group")
        exposure_fig = px.bar(
            exposure_rates.sort_values("Attrition Rate (%)", ascending=True),
            x="Attrition Rate (%)",
            y="Workload Exposure Group",
            orientation="h",
            text=exposure_rates.sort_values("Attrition Rate (%)", ascending=True)[
                "Attrition Rate (%)"
            ].map(lambda x: f"{x:.1f}%"),
            title="Combined overtime and frequent-travel exposure",
            template=PLOTLY_TEMPLATE,
            color="Attrition Rate (%)",
            color_continuous_scale="RdYlGn_r",
        )
        exposure_fig.update_layout(coloraxis_showscale=False, height=390)
        st.plotly_chart(exposure_fig, use_container_width=True)

        exposed = workload[workload["Overtime Exposure"] | workload["Frequent Travel Exposure"]]
        not_exposed = workload[
            ~(workload["Overtime Exposure"] | workload["Frequent Travel Exposure"])
        ]
        exposed_rate = attrition_summary(exposed)["attrition_rate"]
        not_exposed_rate = attrition_summary(not_exposed)["attrition_rate"]
        workload_ratio = (
            exposed_rate / not_exposed_rate if not_exposed_rate > 0 else np.nan
        )
        metric_cols = st.columns(3)
        metric_cols[0].metric("Workload-exposed attrition", format_rate(exposed_rate))
        metric_cols[1].metric("Not-exposed attrition", format_rate(not_exposed_rate))
        metric_cols[2].metric(
            "Observed rate ratio",
            f"{workload_ratio:.2f}×" if pd.notna(workload_ratio) else "Not defined",
        )
        st.caption(
            "Workload exposure is defined here as OverTime = Yes OR "
            "BusinessTravel = Travel_Frequently. This is a descriptive comparison, "
            "not a causal workload index."
        )


# -----------------------------------------------------------------------------
# Export and methodology notes
# -----------------------------------------------------------------------------
st.divider()
left, right = st.columns([1, 2])
with left:
    csv_bytes = filtered.to_csv(index=False).encode("utf-8")
    st.download_button(
        "⬇️ Download filtered employee data",
        data=csv_bytes,
        file_name="filtered_workforce_attrition_data.csv",
        mime="text/csv",
        use_container_width=True,
        disabled=filtered.empty,
    )
with right:
    st.markdown(
        "<p class='small-note'>Definitions: Attrition rate = employees with "
        "Attrition = 1 ÷ employees in the selected group. Tenure bands are "
        "0–1, 2–5, 6–10, 11–20 and 21+ years. Workload exposure means overtime "
        "or frequent business travel. All rates are descriptive and may be "
        "unstable for small groups.</p>",
        unsafe_allow_html=True,
    )

st.caption("Workforce Attrition Analytics · Built with Streamlit, Pandas and Plotly")
