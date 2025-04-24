import streamlit as st
import boto3
from datetime import datetime

dynamodb = boto3.resource('dynamodb')
interview_table = dynamodb.Table('InterviewQuestionsAndAnswers')

st.title("🗣️ Interview Room")

@st.cache_data(ttl=300)
def get_candidate_list():
    response = interview_table.scan(ProjectionExpression="CandidateID, CandidateName")
    return response.get("Items", [])

@st.cache_data(ttl=300)
def get_candidate_data(candidate_id):
    response = interview_table.get_item(Key={"CandidateID": candidate_id})
    return response.get("Item", {})

# Candidate selection
candidates = get_candidate_list()
if not candidates:
    st.warning("No candidates found.")
    st.stop()

name_map = {f"{c['CandidateName']} ({c['CandidateID']})": c["CandidateID"] for c in candidates}
selection = st.selectbox("Select Candidate", list(name_map.keys()))
candidate_id = name_map[selection]

candidate_data = get_candidate_data(candidate_id)

st.divider()
st.markdown("### 🧠 Interview Rounds")

# Layout: Questions (left) and Answers (right)
cols = st.columns(2)
# -- Inside the loop per round --
for round_num in [1, 2, 3]:
    round_q_key = f"Round{round_num}Questions"
    round_a_key = f"Round{round_num}Answers"

    # Initialize session_state for inputs if not present
    if round_q_key not in st.session_state:
        st.session_state[round_q_key] = candidate_data.get(round_q_key, {})
    if round_a_key not in st.session_state:
        st.session_state[round_a_key] = candidate_data.get(round_a_key, {})

    col_q, col_a = st.columns(2)

    # ──────────────── LEFT: QUESTIONS ────────────────
    with col_q:
        with st.expander(f"Round {round_num} Questions"):
            if st.button(f"Generate Questions", key=f"generate_round{round_num}"):
                # Fake generation logic — replace with actual LLM logic later
                generated_qs = {
                    f"Q{i}": f"Generated Question {i} for Round {round_num}"
                    for i in range(1, 4)
                }
                st.session_state[round_q_key] = generated_qs

            updated_questions = {}
            questions = st.session_state[round_q_key]

            if not questions:
                for i in range(1, 4):
                    q_id = f"Q{i}"
                    questions[q_id] = ""

            for q_num, q_text in questions.items():
                input_q = st.text_input(
                    label=q_num,
                    value=q_text,
                    key=f"{q_num}_input_round{round_num}"
                )
                updated_questions[q_num] = input_q
            st.session_state[round_q_key] = updated_questions

            if st.button(f"💾 Save Round {round_num} Questions", key=f"save_questions_round{round_num}"):
                try:
                    update_expr = f"SET LastInteractionDate = :ts, {round_q_key} = :questions"
                    expr_values = {
                        ":ts": datetime.now().isoformat(),
                        ":questions": updated_questions
                    }
                    interview_table.update_item(
                        Key={"CandidateID": candidate_id},
                        UpdateExpression=update_expr,
                        ExpressionAttributeValues=expr_values
                    )
                    st.success(f"✅ Questions for Round {round_num} saved!")
                except Exception as e:
                    st.error(f"❌ Failed to save questions: {e}")

    # ──────────────── RIGHT: ANSWERS ────────────────
    with col_a:
        with st.expander(f"Round {round_num} Answers"):
            updated_answers = {}
            questions = st.session_state[round_q_key]
            answers = st.session_state[round_a_key]

            for q_num in questions:
                a_num = "A" + q_num[1:]
                default_answer = answers.get(a_num, "")
                input_a = st.text_area(
                    label=f"{q_num} Answer",
                    value=default_answer,
                    key=f"{a_num}_input_round{round_num}"
                )
                updated_answers[a_num] = input_a
            st.session_state[round_a_key] = updated_answers

            if st.button(f"💾 Save Round {round_num} Answers", key=f"save_answers_round{round_num}"):
                try:
                    update_expr = f"SET LastInteractionDate = :ts, {round_a_key} = :answers"
                    expr_values = {
                        ":ts": datetime.now().isoformat(),
                        ":answers": updated_answers
                    }
                    interview_table.update_item(
                        Key={"CandidateID": candidate_id},
                        UpdateExpression=update_expr,
                        ExpressionAttributeValues=expr_values
                    )
                    st.success(f"✅ Answers for Round {round_num} saved!")
                except Exception as e:
                    st.error(f"❌ Failed to save answers: {e}")
