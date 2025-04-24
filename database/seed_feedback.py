import boto3
from decimal import Decimal
from difflib import SequenceMatcher
import pandas as pd
# put some data that makes it queryable.
# I need to find people that are capable of doing data engineering. 
# Chatbot.

# Load Excel file (adjust path to match your local project structure)
file_path = "database/Interview feedback.xlsx"
feedback_df = pd.read_excel(file_path, sheet_name="Sheet1")

# Initialize DynamoDB
dynamodb = boto3.resource("dynamodb")
candidate_table = dynamodb.Table("Candidates")
feedback_table = dynamodb.Table("Feedback")

# Load all candidates
response = candidate_table.scan()
candidates = response.get("Items", [])

# Fuzzy matching function
def similarity(a, b):
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()

# Iterate over feedback rows
for _, row in feedback_df.iterrows():
    seniority = row["Seniority Level"]
    feedback_text = row["Feedback Summary"]

    best_match = None
    best_score = 0

    for c in candidates:
        role_applied = c.get("RoleAppliedFor", "")
        recommended = c.get("RecommendedVacancy", "")

        score_applied = similarity(seniority, role_applied)
        score_recommended = similarity(seniority, recommended)

        if score_applied > best_score:
            best_score = score_applied
            best_match = c
        if score_recommended > best_score:
            best_score = score_recommended
            best_match = c

    if best_match and best_score >= 0.7:
        feedback_table.put_item(
            Item={
                "CandidateID": best_match["CandidateID"],
                "Round1Feedback": feedback_text,
                "Round2Feedback": "",
                "Round3Feedback": "",
                "OverallFeedback": "",
                "FinalDecision": "Pending"
            }
        )
        print(f"✅ Inserted Round 1 feedback for {best_match.get('Name')} ({seniority})")
    else:
        print(f"⚠️ No match for: {seniority}")
