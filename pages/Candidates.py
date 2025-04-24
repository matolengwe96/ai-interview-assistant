import streamlit as st
import boto3
import pandas as pd
from st_aggrid import AgGrid, GridOptionsBuilder

# ─────────────────────────────────────────────────────
# Setup DynamoDB
# ─────────────────────────────────────────────────────
dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table('Candidates')

# ─────────────────────────────────────────────────────
# Fetch all candidates
# ─────────────────────────────────────────────────────
def get_all_candidates():
    response = table.scan()
    items = response.get('Items', [])
    return items

# ─────────────────────────────────────────────────────
# Streamlit Page
# ─────────────────────────────────────────────────────
st.title("🧑‍💼 Candidate Profiles")
st.info("This page shows all candidates stored in your DynamoDB table.")

# Load data
candidates = get_all_candidates()

if not candidates:
    st.warning("No candidates found in the table.")
else:
    df = pd.DataFrame(candidates)

    # ───── Format & Rename Columns ─────
    preferred_columns = [
        "Name", "RoleAppliedFor", "Email", "Phone",
        "Skillset", "RecommendedVacancy", "RecommendedProject", "ShortlistStatus",  "CreatedAt"
    ]
    df = df[[col for col in preferred_columns if col in df.columns]]
    df["Skillset"] = df["Skillset"].apply(lambda x: ", ".join(x) if isinstance(x, list) else x)
    df["CreatedAt"] = pd.to_datetime(df["CreatedAt"])
    df.sort_values(by="CreatedAt", ascending=False, inplace=True)

    # Rename for display
    df.rename(columns={
        "RoleAppliedFor": "Role Applied For",
        "RecommendedVacancy": "Recommended Vacancy",
        "RecommendedProject": "Recommended Project",
        "ShortlistStatus": "Shortlist Status",
        "CreatedAt": "Created At"
    }, inplace=True)

    # ───── AG-GRID CONFIG ─────
    gb = GridOptionsBuilder.from_dataframe(df)
    gb.configure_default_column(filter=True, sortable=True, resizable=True)
    gb.configure_pagination(paginationAutoPageSize=True)
    gb.configure_side_bar()  # adds sidebar with filters
    grid_options = gb.build()

    # ───── AG-GRID DISPLAY ─────
    st.markdown("### 📋 Interactive Table with Filters")
    AgGrid(df, gridOptions=grid_options, enable_enterprise_modules=False, height=600)