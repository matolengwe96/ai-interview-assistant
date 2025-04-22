import boto3
import fitz  # PyMuPDF
import re
from uuid import uuid4
from datetime import datetime
import os
import tempfile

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
    text = ""
    for page in doc:
        text += page.get_text()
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
def parse_resume_text(text, object_key, role):
    name = parse_name(text)
    email_match = re.search(r'[\w\.-]+@[\w\.-]+', text)
    phone_match = re.search(r'(\+\d{1,3}[-\s]?)?\(?\d{1,4}\)?[-\s.]?\d{3,4}[-\s.]?\d{3,4}', text)
    skills_match = re.findall(r'(TensorFlow Lite|ROS|OpenCV|PyTorch|C\+\+|Embedded ML|Edge AI)', text)

    return {
        "CandidateID": str(uuid4()),
        "Name": name,
        "Email": email_match.group(0) if email_match else "",
        "Phone": phone_match.group(0) if phone_match else "",
        "RoleAppliedFor": role,
        "Skillset": list(set(skills_match)),
        "ResumeS3Key": object_key,
        "CreatedAt": datetime.utcnow().isoformat()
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
    delete_all_items()
    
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
# Run it!
if __name__ == "__main__":
    seed_candidates()
