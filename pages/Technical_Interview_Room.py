import streamlit as st
import json
import io
import sys
import boto3
from QuestionGenerator import generate_questions, fetch_projects_from_dynamodb

# Initialize DynamoDB
dynamodb = boto3.resource('dynamodb')
interview_table = dynamodb.Table('InterviewQuestionsAndAnswers')

st.title("🗣️ Interview Room")

# Step 1: Candidate name input
candidate_name = st.text_input("Enter Candidate Name")

# Step 2: Project selection
projects = fetch_projects_from_dynamodb()
project_names = [p["Name"] for p in projects]
project_index = st.selectbox("Select Project", range(len(projects)), format_func=lambda i: project_names[i])
selected_project = projects[project_index]

# Step 3: Role selection (vacant roles only)
vacant_roles = [r for r in selected_project["Team"] if r.get("Vacant")]
role_titles = [r["Role"] for r in vacant_roles]
role_index = st.selectbox("Select Role", range(len(vacant_roles)), format_func=lambda i: role_titles[i])

# Save session state for candidate ID (optional — useful if you track IDs elsewhere)
if "candidate_id" not in st.session_state:
    st.session_state["candidate_id"] = f"CAND-{candidate_name.replace(' ', '').lower()}"

candidate_id = st.session_state["candidate_id"]
st.session_state["candidate_name"] = candidate_name

# Step 4: Generate questions on button click
if st.button("🎯 Generate Interview Questions"):
    st.session_state["questions"] = generate_questions(candidate_name, project_index, role_index)

# Step 5: Display Questions and Input for Answers
questions = st.session_state.get("questions", None)

if questions:
    st.subheader("📚 Round 2 Technical Questions")
    answers = []

    for i, q in enumerate(questions["technical_questions"], 1):
        st.text_area(f"Q{i}", q, height=100, key=f"q{i}")
        answer = st.text_area(f"A{i}", placeholder="Write your answer here", height=100, key=f"a{i}")
        answers.append(answer)

    st.subheader("💻 Round 2 Coding Task")
    st.text_area("Coding Question", questions["coding_question"], height=150, key="coding_q")
    coding_answer = st.text_area("Answer to Coding Task", placeholder="Write your code or logic here", key="coding_a")

    # Step 6: Save Questions
    if st.button("💾 Save Questions"):
        try:
            interview_table.update_item(
                Key={"CandidateID": candidate_id},
                UpdateExpression="SET Round2Questions = :q",
                ExpressionAttributeValues={":q": questions}
            )
            st.success("✅ Round 2 Questions saved successfully.")
        except Exception as e:
            st.error(f"❌ Error saving questions: {e}")

    # Step 7: Save Answers
    if st.button("💾 Save Answers"):
        try:
            answers_payload = {
                "technical_answers": answers,
                "coding_answer": coding_answer
            }

            interview_table.update_item(
                Key={"CandidateID": candidate_id},
                UpdateExpression="SET Round2Answers = :a",
                ExpressionAttributeValues={":a": answers_payload}
            )
            st.success("✅ Round 2 Answers saved successfully.")
        except Exception as e:
            st.error(f"❌ Error saving answers: {e}")
