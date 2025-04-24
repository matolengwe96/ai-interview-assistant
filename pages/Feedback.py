import streamlit as st
import boto3
import pandas as pd

# Initialize DynamoDB resources
dynamodb = boto3.resource('dynamodb')
candidates_table = dynamodb.Table('Candidates')
feedback_table = dynamodb.Table('Feedback')
qa_table = dynamodb.Table('InterviewQuestionsAndAnswers')

# Helper function to get candidate list
def get_all_candidate_ids():
    response = candidates_table.scan()
    items = response.get("Items", [])
    return sorted([(item["Name"], item["CandidateID"]) for item in items if "CandidateID" in item])

# Helper function to fetch candidate details
def get_candidate_details(candidate_id):
    return candidates_table.get_item(Key={"CandidateID": candidate_id}).get("Item", {})

# Helper function to fetch feedback
def get_feedback(candidate_id):
    return feedback_table.get_item(Key={"CandidateID": candidate_id}).get("Item", {})

# Helper function to fetch interview Q&A
def get_interview_qa(candidate_id):
    response = qa_table.scan(
        FilterExpression=boto3.dynamodb.conditions.Attr("CandidateID").eq(candidate_id)
    )
    return response.get("Items", [])

# ─────────────────────────────────────────────
# Streamlit UI
# ─────────────────────────────────────────────
st.title("📝 Candidate Feedback Viewer")

candidate_options = get_all_candidate_ids()
selected_name_id = st.selectbox("Select a Candidate", candidate_options, format_func=lambda x: x[0])

if selected_name_id:
    selected_id = selected_name_id[1]

    # Get data
    candidate = get_candidate_details(selected_id)
    feedback = get_feedback(selected_id)
    qa_items = get_interview_qa(selected_id)

    # Display candidate profile
    st.markdown("## 📇 Candidate Profile")
    st.markdown(f"**Name:** {candidate.get('Name', '')}")
    st.markdown(f"**Shortlist Status:** {candidate.get('ShortlistStatus', '')}")
    st.markdown(f"**Application Status:** {candidate.get('ApplicationStatus', '')}")
    st.markdown(f"**Feedback Summary:** {candidate.get('FeedbackSummary', '')}")

    # Split QA by round
    round1_qa = [item for item in qa_items if item.get("Round") == "Round 1"]
    round2_qa = [item for item in qa_items if item.get("Round") == "Round 2"]

    # Display Round 1 Q&A
    st.markdown("## 🗣 Round 1 Interview")
    if round1_qa:
        df1 = pd.DataFrame(round1_qa)[["Question", "Answer"]]
        st.dataframe(df1, use_container_width=True)
    else:
        st.info("No Round 1 Questions & Answers")

    st.markdown(f"**Round 1 Feedback:** {feedback.get('Round1Feedback', '')}")

    # Display Round 2 Q&A
    st.markdown("## 🗣 Round 2 Interview: Technical")
    if round2_qa:
        df2 = pd.DataFrame(round2_qa)[["Question", "Answer"]]
        st.dataframe(df2, use_container_width=True)
    else:
        st.info("No Round 2 Questions & Answers")

    st.markdown(f"**Round 2 Feedback:** {feedback.get('Round2Feedback', '')}")

    
# Action buttons
st.markdown("## 🚦 Take Action")
col1, col2 = st.columns(2)

def update_shortlist_status(candidate_id, new_status):
    try:
        candidates_table.update_item(
            Key={"CandidateID": candidate_id},
            UpdateExpression="SET ShortlistStatus = :status",
            ExpressionAttributeValues={":status": new_status}
        )
        st.success(f"Shortlist status updated to '{new_status}' ✅")
    except Exception as e:
        st.error(f"Failed to update shortlist status: {e}")

with col1:
    if st.button("❌ Redflag"):
        update_shortlist_status(selected_id, "Failed Round 2")

with col2:
    if st.button("✅ Proceed to Next Round"):
        update_shortlist_status(selected_id, "Passed Round 2")
