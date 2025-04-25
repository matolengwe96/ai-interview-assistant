import boto3
import json
import streamlit as st

# Initialize clients
dynamodb = boto3.client('dynamodb')
bedrock_runtime = boto3.client('bedrock-runtime')

def extract_candidates_from_dynamodb():
    selected_fields = ['Name', 'RoleAppliedFor', 'Skillset', 'FeedbackSummary']

    try:
        response = dynamodb.scan(TableName='Candidates', Limit=40)
        items = response.get('Items', [])
        
        processed = []
        for item in items:
            parts = []
            for field in selected_fields:
                if field in item:
                    attr_type, attr_value = next(iter(item[field].items()))
                    if attr_type == 'S':
                        parts.append(f"{field}: {attr_value}")
                    elif attr_type == 'L':
                        skills = [v['S'] for v in attr_value if 'S' in v]
                        parts.append(f"{field}: {', '.join(skills)}")
                    else:
                        parts.append(f"{field}: N/A")
                else:
                    parts.append(f"{field}: N/A")
            
            processed.append(", ".join(parts))
        return processed

    except Exception as e:
        st.error(f"Error scanning DynamoDB table: {e}")
        return []

def ask_claude(question, context):
    prompt = f"""
You are a precise HR data assistant. You will be given candidate information and a question.
Respond with ONLY the requested information in this exact format:

[Header if needed]
- Candidate: [Name]
  Role: [RoleAppliedFor]
  Skills: [Skillset]
  Feedback: [FeedbackSummary]

Do NOT include:
- Introductory phrases like "Here are the candidates..."
- Explanations about how you found the results
- Any text outside the specified format

Candidate Data:
{context}

Question: {question}

Response:"""
    
    try:
        response = bedrock_runtime.invoke_model(
            modelId="anthropic.claude-3-haiku-20240307-v1:0",
            body=json.dumps({
                "anthropic_version": "bedrock-2023-05-31",
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 1000
            })
        )
        result = json.loads(response['body'].read().decode())
        return result['content'][0]['text'].strip()
            
    except Exception as e:
        st.error(f"Error from Claude: {e}")
        return "Error processing request"

def main():
    st.set_page_config(page_title="Candidate Assistant", page_icon="🤖", layout="centered")

    st.markdown("<h1 style='text-align: center; color: #4F8BF9;'>🤖 HR Assistant</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: gray;'>Ask questions about your applicants and get instant insights.</p>", unsafe_allow_html=True)
    st.markdown("---")

    # Initialize session state
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # Display chat history
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            if message["role"] == "assistant":
                st.markdown(f"<div style='background-color: #f0f2f6; padding: 10px; border-radius: 10px;'>{message['content']}</div>", unsafe_allow_html=True)
            else:
                st.markdown(f"<div style='background-color: #e8f0fe; padding: 10px; border-radius: 10px;'>{message['content']}</div>", unsafe_allow_html=True)

    # Load candidates
    if "candidates" not in st.session_state:
        with st.spinner("Loading candidate data..."):
            st.session_state.candidates = extract_candidates_from_dynamodb()
            if not st.session_state.candidates:
                st.error("No candidate data found")

    # # Optional: Collapsible debug/data view
    # with st.expander("📄 View Raw Candidate Data"):
    #     for i, c in enumerate(st.session_state.candidates):
    #         st.markdown(f"**Candidate {i+1}**: {c}")

    # Chat input
    if prompt := st.chat_input("Ask about candidates (e.g. 'Who has Python skills?')"):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.spinner("Thinking..."):
            context = "\n".join([
                f"Candidate {i+1}: {c}" 
                for i, c in enumerate(st.session_state.candidates)
            ])
            response = ask_claude(prompt, context)

        st.session_state.messages.append({"role": "assistant", "content": response})
        with st.chat_message("assistant"):
            st.markdown(response)

if __name__ == "__main__":
    main()
