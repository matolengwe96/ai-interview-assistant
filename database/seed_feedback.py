# import boto3
# from decimal import Decimal
# from difflib import SequenceMatcher
# import pandas as pd
# put some data that makes it queryable.
# I need to find people that are capable of doing data engineering. 
# Chatbot.
import boto3
from textblob import TextBlob
from decimal import Decimal

# ─────────────────────────────────────────────
# Initialize DynamoDB tables
# ─────────────────────────────────────────────
dynamodb = boto3.resource("dynamodb")
candidate_table = dynamodb.Table("Candidates")
feedback_table = dynamodb.Table("Feedback")

# ─────────────────────────────────────────────
# Load all candidates
# ─────────────────────────────────────────────
response = candidate_table.scan()
candidates = response.get("Items", [])

# ─────────────────────────────────────────────
# Loop through candidates with feedback summary
# ─────────────────────────────────────────────
for c in candidates:
    feedback_summary = c.get("FeedbackSummary", "").strip()

    if feedback_summary:
        candidate_id = c["CandidateID"]
        name = c.get("Name", "")
        role = c.get("RoleAppliedFor", "")

        # Compute sentiment score using TextBlob
        sentiment_score = round(TextBlob(feedback_summary).sentiment.polarity, 2)
        sentiment_decimal = Decimal(str(sentiment_score))

        feedback_table.put_item(
            Item={
                "CandidateID": candidate_id,
                "CandidateName": name,
                "VacancyAppliedFor": role,
                "Round1Feedback": feedback_summary,
                "Round2Feedback": "",
                "Round3Feedback": "",
                "OverallFeedback": "",
                "FinalDecision": "Pending",
                "SentimentScore": sentiment_decimal
            }
        )

        print(f"✅ Inserted feedback for {name}")
    else:
        print(f"⚠️ No FeedbackSummary found for {c.get('Name', 'Unknown')}")

print("\n🎯 Seeding complete.")
