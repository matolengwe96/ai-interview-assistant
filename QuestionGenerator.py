# --- 1. Imports ---
import json
import uuid
import re
import os
from io import BytesIO
from datetime import datetime

import boto3
import fitz  # PyMuPDF
from rapidfuzz import process
import docx
from dotenv import load_dotenv

load_dotenv()

#---------------------------------------------------------------------

# --- 2. Configuration ---
region = os.getenv("AWS_REGION", "eu-central-1")
model_id = os.getenv("BEDROCK_MODEL_ID", "anthropic.claude-3-haiku-20240307-v1:0")

# AWS clients
s3 = boto3.client('s3', region_name=region)
bedrock = boto3.client('bedrock-runtime', region_name=region)

# AWS resources
dynamo = boto3.resource('dynamodb', region_name=region)
candidates_table = dynamo.Table(os.getenv("DYNAMO_CANDIDATES_TABLE", "Candidates"))
project_info_table = dynamo.Table(os.getenv("DYNAMO_PROJECTS_TABLE", "Projects"))
questions_table = dynamo.Table(os.getenv("DYNAMO_QUESTIONS_BANK_TABLE", "zmawu-interviewquestions"))

# S3 Settings
bucket_name = os.getenv("S3_BUCKET_NAME", "resume-ingestion-bucket")
cv_folder_prefix = os.getenv("CV_FOLDER_PREFIX", "data/resumes/")
career_path_folder_prefeix = "data/CareerPath/Career Path"

#---------------------------------------------------------------------

def find_career_path_in_s3():
    response = s3.list_objects_v2(Bucket=bucket_name, Prefix=career_path_folder_prefeix)
    files = []
    if 'Contents' in response:
        for obj in response['Contents']:
            key = obj['Key']
            if key.endswith('.docx'):
                files.append(key)

    file_names = [key.split('/')[-1] for key in files]
    if len(file_names) == 0:
        raise Exception("No career path documents found in S3!")

    matched_key = files[0]
    file_obj = s3.get_object(Bucket=bucket_name, Key=matched_key)
    file_bytes = file_obj['Body'].read()
    return BytesIO(file_bytes)

#---------------------------------------------------------------------

def extract_text_from_docx(file_or_path, is_stream=True):
    if is_stream:
        doc = docx.Document(file_or_path)
    else:
        doc = docx.Document(file_or_path)

    text = ""
    for para in doc.paragraphs:
        text += para.text + "\n"
    return text

#---------------------------------------------------------------------

# --- 3. Fetch CV and Extract Text ---
def find_cv_in_s3(resume_s3key: str) -> BytesIO:
    """
    Fetch the candidate's CV file from S3 using the given S3 key.
    Returns a BytesIO object.
    """
    response = s3.get_object(Bucket=bucket_name, Key=resume_s3key)
    file_bytes = response['Body'].read()
    return BytesIO(file_bytes)

#---------------------------------------------------------------------

def extract_text_from_pdf_file(file: BytesIO, is_stream: bool = True) -> str:
    """
    Extract text from a PDF file.
    - If is_stream is True, treats the input as a file stream (BytesIO).
    - If False, treats input as a local file path.
    """
    if is_stream:
        doc = fitz.open(stream=file, filetype="pdf")
    else:
        doc = fitz.open(file)  # open from file path

    text = ""
    for page in doc:
        text += page.get_text()
    return text

#---------------------------------------------------------------------

# --- 4. Fetch Data from DynamoDB ---
def fetch_projects_from_dynamodb() -> list:
    """
    Fetch all projects stored in the Projects table.
    Returns a list of project items.
    """
    response = project_info_table.scan()
    return response.get('Items', [])

#---------------------------------------------------------------------

def find_candidate_by_name(name: str) -> tuple[str | None, str | None]:
    """
    Find a candidate's ID and ResumeS3Key by fuzzy matching their name.
    
    Returns (CandidateID, ResumeS3Key) if found, else (None, None).
    """
    response = candidates_table.scan()
    candidates = response.get('Items', [])
    
    if not candidates:
        return None, None

    names = [c['Name'] for c in candidates if 'Name' in c]

    if not names:
        return None, None

    match_result = process.extractOne(name, names)
    
    if match_result:
        match, score, idx = match_result
        if score > 70:
            matched_candidate = candidates[idx]
            return matched_candidate['CandidateID'], matched_candidate['ResumeS3Key']

    return None, None

#---------------------------------------------------------------------

# --- 5. Prompt Creation and Bedrock Interaction ---
def detect_seniority(role_title: str) -> str:
    """
    Detects the seniority level (junior, mid, senior, principal) based on the role title.
    """
    title = role_title.lower()
    if any(keyword in title for keyword in ["principal", "lead", "head"]):
        return "principal"
    elif any(keyword in title for keyword in ["senior", "sr"]):
        return "senior"
    elif any(keyword in title for keyword in ["junior", "jr", "entry"]):
        return "junior"
    else:
        return "mid"

#---------------------------------------------------------------------

def generate_interview_questions_prompt(
    cv_text: str,
    role_title: str,
    role_skillset: str,
    project_description: str,
    career_path_text: str,
    feedback_text: str
) -> str:
    """
    Builds a structured prompt for the Claude model to generate interview questions.
    """
    seniority_level = detect_seniority(role_title)
    
    prompt = f"""
You are an AI Interview Assistant. Your mission is to create customized interview questions using:
- Candidate’s CV
- Project description
- Specific role and skillset
- Candidate’s seniority level
- Career path expectations
- Any prior feedback, if provided

**Important context:**
- Candidate's CV: ```{cv_text}```
- Role Title: {role_title}
- Role Skillset: {role_skillset}
- Candidate Seniority Level: {seniority_level.upper()}
- Project Description: {project_description}
- Career Path Expectations: ```{career_path_text}```
- Feedback Notes (if any): ```{feedback_text}```

**Instructions:**
- Generate exactly:
  - 8 technical questions
  - 2 coding question


**Guidelines:**
- Incorporate feedback meaningfully if provided.
- Questions must match candidate skills and seniority.
- Keep a friendly but professional tone.
- Coding questions must be realistic based on the CV. 

**Very Important:**
- Output ONLY a single JSON object in the following format:
{{
  "technical_questions": [...],
  "coding_question": "..."
}}
"""
    return prompt

#---------------------------------------------------------------------

def call_bedrock(prompt: str) -> dict:
    body = json.dumps({
        "anthropic_version": "bedrock-2023-05-31",
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 1000,
        "temperature": 0.7
    })

    response = bedrock.invoke_model(
        modelId=model_id,
        body=body,
        contentType='application/json',
        accept='application/json'
    )

    response_body = json.loads(response['body'].read())

    # CASE 1: content is a list of Claude messages
    content = response_body.get('content')

    if isinstance(content, list):
        message = content[0]
        if isinstance(message, dict) and "text" in message:
            return json.loads(message["text"])

    # CASE 2: content is a plain JSON string
    if isinstance(content, str):
        return json.loads(content)

    raise ValueError(f"Unexpected response format from Claude: {type(content)}")



#---------------------------------------------------------------------

def save_questions_to_dynamodb(candidate_id, candidate_name, project_id, questions: dict, feedback: str):
    """
    Save the structured questions into DynamoDB properly, including feedback.
    """
    question_id = str(uuid.uuid4())
    created_at = datetime.utcnow().isoformat()

    item = {
        'question_id': question_id,
        'candidate_id': candidate_id,
        'candidate_name': candidate_name,
        'project_id': project_id,
        'questions': questions,
        'created_at': created_at,
        'feedback': feedback,  # <-- now real feedback passed in
        'last_interaction': datetime.utcnow().isoformat()
    }

    questions_table.put_item(Item=item)
    #print(f"✅ Saved full set of questions for candidate {candidate_id}!")

#---------------------------------------------------------------------

# Assuming you have a function to query DynamoDB
def check_existing_questions(candidate_id, table_name):
    # This function queries the questions table for the given candidate_id
    dynamodb = boto3.client('dynamodb')
    response = dynamodb.get_item(
        TableName=table_name,
        Key={
            'CandidateID': {'S': candidate_id}
        }
    )
    # If the response contains an item, questions exist for this candidate
    return response.get('Item')

#---------------------------------------------------------------------

def generate_questions(candidate_name, project_choice, role_choice):
    #print("\n🚀 Welcome to the Interview Question Generator\n")

    #candidate_name = input("Enter the candidate name to search: ").strip()

    candidate_id, resume_s3key = find_candidate_by_name(candidate_name)

    if candidate_id:
        #print(f"\n👋 Returning candidate found! Candidate ID: {candidate_id}\n")
        
        # Fetch the CV using the ResumeS3key
        cv_file = find_cv_in_s3(resume_s3key)
        cv_text = extract_text_from_pdf_file(cv_file, is_stream=True)
        
        previous_questions = []  # You can update this part to fetch previous questions
        previous_feedback = ""
        last_interaction = ""
    else:
        #print("\n🆕 New candidate detected! We'll generate fresh questions.")
        candidate_id = f"CAND-{uuid.uuid4().hex[:8]}"
        resume_s3key = None  # No CV available for new candidate
        cv_text = "No CV found for this candidate."
        previous_feedback = ""  # <<--- ADD THIS LINE for new candidates

    career_path_file = find_career_path_in_s3()
    career_path_text = extract_text_from_docx(career_path_file, is_stream=True)
    
    # Fetch projects from DynamoDB
    projects = fetch_projects_from_dynamodb()

    # Show Projects
    #print("\nAvailable Projects:")
    # for idx, proj in enumerate(projects):
    #     print(f"{idx+1}. {proj.get('Name')}")

    #project_choice = int(input("\nEnter the number of the project you want to use: ")) - 1
    selected_project = projects[project_choice]

    # Show Vacant Roles
    vacant_positions = []
    for member in selected_project['Team']:
        if member['Vacant']:
            vacant_positions.append(member)

    #print("\nVacant Roles in this Project:")
    # for idx, role in enumerate(vacant_positions):
    #     print(f"{idx+1}. {role['Role']} (Skills: {role['Skillset']})")

    #role_choice = int(input("\nEnter the number of the role you want to target: ")) - 1
    selected_role = vacant_positions[role_choice]
    
    # Build prompt
    prompt = generate_interview_questions_prompt(
        cv_text=cv_text,
        role_title=selected_role['Role'],
        role_skillset=selected_role['Skillset'],
        project_description=selected_project['Description'],
        career_path_text=career_path_text,
        feedback_text=previous_feedback
    )

    # # Call Claude
    # questions_raw = call_bedrock(prompt)

    # response_text = questions_raw[0]['text']


    # #questions = json.loads(questions_raw)
    # questions = response_text

    # # Show Output
    # #print("\n📝 Generated Interview Questions:")
    # print(json.dumps(questions, indent=2))
    # Call Claude
    questions = call_bedrock(prompt)
    return questions
    

#---------------------------------------------------------------------

#def fetch_project_names_and_roles():
    """
    Returns a dictionary where each project name maps to a list of associated roles or skillsets.
    """
    response = project_info_table.scan()
    items = response.get('Items', [])
    
    project_role_map = {}
    for item in items:
        name = item.get("ProjectName")
        roles = item.get("Roles", [])
        # Some fallback if 'Roles' is missing
        if isinstance(roles, str):
            roles = [roles]
        if name:
            project_role_map[name] = roles
    return project_role_map

# generate_questions('Ethan Lee', 1, 2)
if __name__ == "__main__":
    # Run only when this file is executed directly
    # generate_questions('Leon Wu', 1, 2) # populated for terminal testing purposes, uncomment if needed
    generate_questions()

#---------------------------------------------------------------------
