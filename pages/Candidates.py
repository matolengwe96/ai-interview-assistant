import streamlit as st
import boto3
import pandas as pd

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
    # Convert to DataFrame
    df = pd.DataFrame(candidates)

    # Reorder and format columns if needed
    preferred_columns = ["Name", "RoleAppliedFor", "Email", "Phone", "Skillset", "CreatedAt"]
    df = df[[col for col in preferred_columns if col in df.columns]]

    # Sort by creation time, most recent first
    df.sort_values(by="CreatedAt", ascending=False, inplace=True)

    # Display
    st.dataframe(df, use_container_width=True, hide_index=True)
