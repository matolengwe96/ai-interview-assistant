import boto3
import fitz  #this is from PyMuPDF
import re
import ast
import os
import tempfile
from uuid import uuid4
from datetime import datetime
from decimal import Decimal
from langchain_aws import ChatBedrock #For populating the skillset column
from langchain_aws import BedrockEmbeddings #For populating the Embeddings column
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

# AWS setup
dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table('Candidates')
s3_client = boto3.client('s3')

bucket_name = 'resume-ingestion-bucket'
parent_folder = 'data/resumes/resume/'
folders = [
    'AI Engineers', 'Junior AI Engineers', 'Junior Data Engineers',
    'Mid Data Engineers', 'Senior AI Engineers', 'Senior DEs'
]

# ─────────────────────────────────────────────────────
# 1. DELETE ALL ITEMS FIRST (for clean seeding)
# ─────────────────────────────────────────────────────
# Don't call this method unless you want to delete the items.
def delete_all_items():
    print("🔁 Deleting existing candidates...")
    scan = table.scan()
    with table.batch_writer() as batch:
        for item in scan['Items']:
            batch.delete_item(Key={'CandidateID': item['CandidateID']})
    print("✅ All items deleted.\n")

# ─────────────────────────────────────────────────────
# 2. Extract text using Fitz
# ─────────────────────────────────────────────────────
def extract_text_with_fitz(bucket, key):
    filename = key.split('/')[-1]
    temp_dir = tempfile.gettempdir()
    local_path = os.path.join(temp_dir, filename)

    # Download from S3 to temp directory
    s3_client.download_file(bucket, key, local_path)

    # Extract text from PDF using Fitz
    doc = fitz.open(local_path)
    text = "".join([page.get_text() for page in doc])
    doc.close()

    os.remove(local_path)
    return text

# ─────────────────────────────────────────────────────
# 3. Improved name parsing logic
# ─────────────────────────────────────────────────────
def parse_name(text):
    lines = text.splitlines()
    blacklist = ['curriculum vitae', 'resume', '', 'profile']

    for line in lines:
        clean_line = line.strip()
        if clean_line.lower() not in blacklist and len(clean_line.split()) <= 5:
            return clean_line
    return "Unknown"

# ─────────────────────────────────────────────────────
# 4. Parse all fields from resume text 
# ─────────────────────────────────────────────────────
# Initialize Claude via Bedrock
#llm = ChatBedrock(model_id="anthropic.claude-3-sonnet-20240229-v1:0", region_name="eu-central-1") #tried to use sonnet
llm = ChatBedrock(model_id="anthropic.claude-3-haiku-20240307-v1:0", region_name="eu-central-1") #had to use haiku, after trying both types of sonnet
#llm = ChatBedrock(model_id="anthropic.claude-3-7-sonnet-20250219-v1:0", region_name="eu-central-1") #got granted sonnet

# Define prompt template
skill_prompt = ChatPromptTemplate.from_template("""
You are an AI assistant that extracts a clean list of technical and professional skills from resumes 
for use in an automated HR system.

Return ONLY a valid, comma-separated Python list of unique skills — no explanations, headers, or surrounding text. 
Avoid phrases like "Here is a list of skills" or "This resume contains..." and do not wrap the response in markdown.

Resume:
\"\"\"{resume_text}\"\"\"
""")

# Output parser
parser = StrOutputParser()

# Chain: Prompt + LLM + Parser
skill_extraction_chain = skill_prompt | llm | parser

# Function to call from the resume parser

def extract_skills_with_claude(resume_text):
    try:
        raw_output = skill_extraction_chain.invoke({"resume_text": resume_text})
        print(f"\n🧠 Claude raw output:\n{raw_output}\n")

        # 1. Remove LLM chatter and common noise
        cleaned_output = re.sub(
            r"(here\s+is\s+(a\s+)?(python\s+)?list.*?:|technical\s+skills|professional\s+skills|"
            r"extracted\s+from\s+the\s+resume|resume\s+text\s*:?|skills\s+list\s*:?|\[|\])",
            "",
            raw_output,
            flags=re.IGNORECASE
        )

        # 2. Remove extra quotes and whitespace
        cleaned_output = re.sub(r"\"|\'", "", cleaned_output).strip()

        # 3. Split by comma or newline, clean each entry
        skills_list = [s.strip() for s in re.split(r",|\n", cleaned_output) if s.strip()]

        # 4. Return a unique, cleaned set of skills
        return list(set(skills_list))

    except Exception as e:
        print("LLM extraction failed:", e)
        return []

    
def parse_resume_text(text, object_key, role):
    name = parse_name(text)
    email_match = re.search(r'[\w\.-]+@[\w\.-]+', text)
    phone_match = re.search(r'(\+\d{1,3}[-\s]?)?\(?\d{1,4}\)?[-\s.]?\d{3,4}[-\s.]?\d{3,4}', text)
    skills_match = extract_skills_with_claude(text)

    return {
        "CandidateID": str(uuid4()),
        "Name": name,
        "Email": email_match.group(0) if email_match else "",
        "Phone": phone_match.group(0) if phone_match else "",
        "RoleAppliedFor": role,
        "Skillset": list(set(skills_match)),
        "ResumeS3Key": object_key,
        "CreatedAt": datetime.utcnow().isoformat(),
        "Embedding": [],  # placeholder for future embedding logic
        "ShortlistStatus": "Pre-round 1",
        "ApplicationStatus": "Pending",
        "FeedbackLink": ""
    }

# ─────────────────────────────────────────────────────
# 5. Save candidate to DynamoDB
# ─────────────────────────────────────────────────────

def insert_candidate_into_db(candidate_data):
    table.put_item(Item=candidate_data)
    print(f"Inserted: {candidate_data['Name']}")

# ─────────────────────────────────────────────────────
# 6. Main process: Delete → Extract → Parse → Insert
# ─────────────────────────────────────────────────────
def seed_candidates():
    #delete_all_items() Only uncomment if you really want to delete all items
    
    # 🟢 Declare once, outside the folder loop
    inserted_count = 0
    skipped_files = []

    for folder in folders:
        prefix = f"{parent_folder}{folder}/"
        response = s3_client.list_objects_v2(Bucket=bucket_name, Prefix=prefix)

        if 'Contents' in response:
            for obj in response['Contents']:
                key = obj['Key']
                if key.endswith('.pdf'):
                    print(f"Processing: {key}")
                    try:
                        text = extract_text_with_fitz(bucket_name, key)
                        candidate_data = parse_resume_text(text, key, folder)
                        insert_candidate_into_db(candidate_data)
                        inserted_count += 1
                    except Exception as e:
                        print(f"❌ Error processing {key}: {e}")
                        skipped_files.append(key)
        else:
            print(f"⚠️ No files found in {prefix}")
            
    # 🟡 Summary reporting AFTER the folder loop
    print(f"\n✅ {inserted_count} candidates inserted successfully.")
    if skipped_files:
        print(f"⚠️ Skipped {len(skipped_files)} files:")
        for s in skipped_files:
            print(f" - {s}")
    else:
        print("🎉 All files processed successfully!")

# ─────────────────────────────────────────────────────
# 7. Update Process: Don't delete the existing items!
#       Only update the skillset column 
# ─────────────────────────────────────────────────────

def update_skillsets_only():
    print("🔍 Updating Skillset column only...")

    response = table.scan()
    updated = 0
    failed = []

    for item in response.get("Items", []):
        try:
            key = item["CandidateID"]
            resume_key = item["ResumeS3Key"]
            text = extract_text_with_fitz(bucket_name, resume_key)
            skills = extract_skills_with_claude(text)

            table.update_item(
                Key={"CandidateID": key},
                UpdateExpression="SET Skillset = :skills",
                ExpressionAttributeValues={":skills": skills}
            )

            print(f"✅ Updated skillset for {item.get('Name', 'Unknown')}")
            updated += 1
        except Exception as e:
            print(f"❌ Failed for {item.get('Name', 'Unknown')} ({item.get('ResumeS3Key')}): {e}")
            failed.append(item.get("CandidateID"))

    print(f"\n🎯 Finished updating skillsets.")
    print(f"✅ {updated} candidates updated successfully.")
    if failed:
        print(f"⚠️ {len(failed)} updates failed.")


# ─────────────────────────────────────────────────────
# 8. Add new fields
# ─────────────────────────────────────────────────────

def add_new_fields_to_existing_candidates():
    print("🧩 Adding new fields to existing candidates...")

    response = table.scan()
    for item in response.get("Items", []):
        candidate_id = item["CandidateID"]
        update_expression = []
        expression_values = {}

        # Only add fields if they don't exist
        if "Embedding" not in item:
            update_expression.append("Embedding = :embedding")
            expression_values[":embedding"] = []

        if "ShortlistStatus" not in item:
            update_expression.append("ShortlistStatus = :shortlist")
            expression_values[":shortlist"] = "Pre-round 1"

        if "ApplicationStatus" not in item:
            update_expression.append("ApplicationStatus = :status")
            expression_values[":status"] = "Pending"

        if "FeedbackLink" not in item:
            update_expression.append("FeedbackLink = :link")
            expression_values[":link"] = ""

        if update_expression:
            update_expr = "SET " + ", ".join(update_expression)
            table.update_item(
                Key={"CandidateID": candidate_id},
                UpdateExpression=update_expr,
                ExpressionAttributeValues=expression_values
            )
            print(f"✅ Updated candidate {item.get('Name')} with new fields.")
        else:
            print(f"ℹ️ Candidate {item.get('Name')} already has all new fields.")

# ─────────────────────────────────────────────────────
# 8. Populate individual columns
# ─────────────────────────────────────────────────────

embedder = BedrockEmbeddings(model_id="amazon.titan-embed-text-v1", region_name="eu-central-1")

def format_embedding_input(role, skillset):
    return f"{role}: {', '.join(skillset)}"

def update_candidate_embeddings():
    print("🧠 Generating and saving embeddings for all candidates...")

    response = table.scan()
    candidates = response.get("Items", [])
    updated = 0
    skipped = []

    for item in candidates:
        try:
            candidate_id = item["CandidateID"]
            role = item.get("RoleAppliedFor", "")
            skillset = item.get("Skillset", [])
            text_input = format_embedding_input(role, skillset)

            # Get embedding and convert to Decimal for DynamoDB
            embedding = embedder.embed_query(text_input)
            embedding_decimal = [Decimal(str(x)) for x in embedding]

            # Save back to DynamoDB
            table.update_item(
                Key={"CandidateID": candidate_id},
                UpdateExpression="SET Embedding = :e",
                ExpressionAttributeValues={":e": embedding_decimal}
            )

            print(f"✅ Updated embedding for: {item.get('Name', 'Unknown')}")
            updated += 1

        except Exception as e:
            print(f"❌ Failed for {item.get('Name', 'Unknown')} ({candidate_id}): {e}")
            skipped.append(candidate_id)

    print(f"\n🎯 Finished updating embeddings.")
    print(f"✅ {updated} candidates updated.")
    if skipped:
        print(f"⚠️ Skipped {len(skipped)} candidates.")

# We’ll use the Candidates’ RoleAppliedFor + Skillset, match them against the Vacancies table, 
# and ask an LLM to pick the most suitable one. The chosen vacancy’s Project becomes the RecommendedProject.

def update_candidate_recommendations():
    print("🧠 Recommending best-fit vacancy for each candidate...")
    
    vacancy_table = boto3.resource('dynamodb').Table('Vacancies')
    vacancy_response = vacancy_table.scan()
    vacancies = vacancy_response.get("Items", [])

    # Pre-format text inputs
    formatted_vacancies = [
        {
            "Role": v["Role"],
            "Skillset": ", ".join(v.get("Skillset", [])),
            "Project": v["ProjectName"]
        }
        for v in vacancies
    ]

    prompt = ChatPromptTemplate.from_template("""
        You are an expert recruiter. Based on the candidate's role and skillset, 
        choose the best-fit role and project from the list below:

        Candidate:
        Role Applied For: {role}
        Skills: {skills}

        Vacancies:
        {vacancy_list}

        Return a JSON object:
        {{
        "RecommendedVacancy": "<role from above>",
        "RecommendedProject": "<corresponding project>"
        }}
        """)

    parser = StrOutputParser()
    chain = prompt | llm | parser

    # Scan and update each candidate
    response = table.scan()
    for c in response.get("Items", []):
        try:
            role = c.get("RoleAppliedFor", "")
            skills = ", ".join(c.get("Skillset", []))

            # Format the input
            vacancy_list = "\n".join(
                [f"- {v['Role']} at {v['Project']} (Skills: {v['Skillset']})" for v in formatted_vacancies]
            )

            result = chain.invoke({
                "role": role,
                "skills": skills,
                "vacancy_list": vacancy_list
            })

            match = re.search(r'"RecommendedVacancy"\s*:\s*"([^"]+)",\s*"RecommendedProject"\s*:\s*"([^"]+)"', result)
            if match:
                recommended_vacancy = match.group(1)
                recommended_project = match.group(2)

                table.update_item(
                    Key={"CandidateID": c["CandidateID"]},
                    UpdateExpression="SET RecommendedVacancy = :v, RecommendedProject = :p",
                    ExpressionAttributeValues={
                        ":v": recommended_vacancy,
                        ":p": recommended_project
                    }
                )
                print(f"✅ Recommendation updated for {c['Name']}")
            else:
                print(f"❌ Could not parse LLM output for {c['Name']}")
        except Exception as e:
            print(f"❌ Failed to update {c.get('Name')}: {e}")

def update_shortlist_status_to_passed_round_1():
    print("🎯 Updating ShortlistStatus to 'Passed Round 1' for all candidates...")

    response = table.scan()
    candidates = response.get("Items", [])
    updated = 0
    skipped = []

    for item in candidates:
        try:
            candidate_id = item["CandidateID"]
            table.update_item(
                Key={"CandidateID": candidate_id},
                UpdateExpression="SET ShortlistStatus = :s",
                ExpressionAttributeValues={":s": "Passed Round 1"}
            )
            print(f"✅ Updated {item.get('Name', 'Unknown')} to Passed Round 1")
            updated += 1
        except Exception as e:
            print(f"❌ Failed to update {item.get('Name', 'Unknown')} ({candidate_id}): {e}")
            skipped.append(candidate_id)

    print(f"\n🏁 Finished updating.")
    print(f"✅ {updated} candidates updated.")
    if skipped:
        print(f"⚠️ {len(skipped)} updates failed: {skipped}")

def seed_round1_questions_and_answers():
    print("✍️ Seeding Round 1 Questions and Answers with dummy data...")

    # Dummy questions and answers
    dummy_questions = [
        "What is your experience with data pipelines?",
        "Can you explain a challenging project you've worked on?",
        "How do you ensure data quality in your workflows?"
    ]

    dummy_answers = [
        "I have built several data pipelines using Apache Airflow and AWS Glue.",
        "One of the most challenging projects was integrating streaming data from IoT devices with real-time dashboards.",
        "I use data validation checks, automated tests, and monitoring alerts to maintain data quality."
    ]

    response = table.scan()
    candidates = response.get("Items", [])
    updated = 0
    skipped = []

    for item in candidates:
        try:
            candidate_id = item["CandidateID"]
            table.update_item(
                Key={"CandidateID": candidate_id},
                UpdateExpression="SET Round1Questions = :q, Round1Answers = :a",
                ExpressionAttributeValues={
                    ":q": dummy_questions,
                    ":a": dummy_answers
                }
            )
            print(f"✅ Updated Round 1 Q&A for: {item.get('Name', 'Unknown')}")
            updated += 1
        except Exception as e:
            print(f"❌ Failed for {item.get('Name', 'Unknown')} ({candidate_id}): {e}")
            skipped.append(candidate_id)

    print(f"\n📋 Finished seeding Round 1 Questions and Answers.")
    print(f"✅ {updated} candidates updated.")
    if skipped:
        print(f"⚠️ Skipped {len(skipped)} candidates: {skipped}")

# Run it!
if __name__ == "__main__":
    # ⚠️ Only uncomment this when you actually want to wipe and re-seed
    # seed_candidates()

    #This is the function we want to call to update the skillset only.
    #update_skillsets_only()

    #This is the third function I added when I wanted to add new columns I didn't seed initially.
    #add_new_fields_to_existing_candidates()

    #update_candidate_embeddings()

    #This is the function where we add new columns to recommend a vacancy and project
    # based on the role they applied for and the skills they have, and what that project requires
    #update_candidate_recommendations()
    update_shortlist_status_to_passed_round_1() #for populating the shortlist status column
    # seed_round1_interview_data() #for populating the round 1 interview questions and answers which was supposed to be
    #on the InterviewQuestionsAndAnswers table, but I put it here for now.

# ─────────────────────────────────────────────────────
# 8. Examples of the output of skillset
# ─────────────────────────────────────────────────────

#[ { "S" : "Here is the list of technical and professional skills extracted from the resume:\n\n[\"Data Engineering\"" }, { "S" : "\"GCP\"" }, { "S" : "\"BigQuery\"" }, { "S" : "\"dbt\"" }, { "S" : "\"SQL\"" }, { "S" : "\"Tableau\"" }, { "S" : "\"Google Cloud Data Engineer\"]" } ]

#  Updating Skillset column only...

# 🧠 Claude raw output: Here is the list of technical and professional skills extracted from the resume:

# ["Data Engineering", "GCP", "BigQuery", "dbt", "SQL", "Tableau", "Google Cloud Data Engineer"]
# ✅ Updated skillset for Ayako Nakamura