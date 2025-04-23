import streamlit as st
import boto3
import pandas as pd
from decimal import Decimal

# Streamlit Page Title
st.title("📌 Open Vacancies")

# Connect to the Vacancies table
dynamodb = boto3.resource('dynamodb')
vacancy_table = dynamodb.Table('Vacancies')

# Fetch all vacancies from the table
def get_all_vacancies():
    response = vacancy_table.scan()
    return response.get("Items", [])

# Retrieve and process vacancy data
vacancies_raw = get_all_vacancies()
vacancies_processed = []

for v in vacancies_raw:
    top_candidates = v.get("TopCandidates", [])
    top_names = ", ".join([c["Name"] for c in top_candidates])
    avg_similarity = round(sum(c["Similarity"] for c in top_candidates) / len(top_candidates), 2) if top_candidates else 0.0

    vacancies_processed.append({
        "Role": v.get("Role", ""),
        "Skillset": ", ".join(v.get("Skillset", [])),
        "Project": v.get("ProjectName", ""),
        "Start Date": v.get("StartDate", ""),
        "Top Matches": top_names,
        "Avg Match Score": float(avg_similarity),
        "Skill Coverage (%)": float(v.get("SkillCoverage", 0)),
        "Applicants (Role Popularity)": v.get("RolePopularity", 0)
    })

# Convert to DataFrame and display
if vacancies_processed:
    df = pd.DataFrame(vacancies_processed)
    st.dataframe(df, use_container_width=True)
else:
    st.warning("🚫 No vacancies found.")
