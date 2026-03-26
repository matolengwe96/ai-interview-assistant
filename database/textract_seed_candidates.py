import boto3
import re
import os
from uuid import uuid4
from datetime import datetime
from dotenv import load_dotenv
#try fitz as its easy to extract
#if some are images, use pytesseract
#poppler 
#Llama 
#claude 3.5,  sonnet

load_dotenv()

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table(os.getenv("DYNAMO_CANDIDATES_TABLE", "Candidates"))
s3_client = boto3.client('s3')
textract_client = boto3.client('textract')

bucket_name = os.getenv("S3_BUCKET_NAME", "resume-ingestion-bucket")
parent_folder = 'data/resumes/resume/'

# List folders manually or use list_objects_v2 to discover them
folders = ['AI Engineers', 'Junior AI Engineers', 'Junior Data Engineers', 'Mid Data Engineers', 'Senior AI Engineers', 'Senior DEs']

def extract_text_from_pdf(bucket, key):
    response = textract_client.analyze_document(
        Document={'S3Object': {'Bucket': bucket, 'Name': key}},
        FeatureTypes=["TABLES", "FORMS"]
    )
    text_blocks = [item["Text"] for item in response["Blocks"] if item["BlockType"] == "LINE"]
    return "\n".join(text_blocks)

def parse_resume_text(text, object_key, role):
    name_match = re.search(r'^(.*?)\n', text)
    email_match = re.search(r'[\w\.-]+@[\w\.-]+', text)
    phone_match = re.search(r'(\+\d{1,3}[-\s]?)?\(?\d{1,4}\)?[-\s.]?\d{3,4}[-\s.]?\d{3,4}', text)
    skills_match = re.findall(r'(TensorFlow Lite|ROS|OpenCV|PyTorch|C\+\+|Embedded ML|Edge AI)', text)

    return {
        "CandidateID": str(uuid4()),
        "Name": name_match.group(1).strip() if name_match else "Unknown",
        "Email": email_match.group(0) if email_match else "",
        "Phone": phone_match.group(0) if phone_match else "",
        "RoleAppliedFor": role,
        "Skillset": list(set(skills_match)),
        "ResumeS3Key": object_key,
        "CreatedAt": datetime.utcnow().isoformat()
    }

def insert_candidate_into_db(candidate_data):
    table.put_item(Item=candidate_data)
    print(f"Inserted: {candidate_data['Name']}")

# Loop through folders and their PDF files
for folder in folders:
    prefix = f"{parent_folder}{folder}/"
    response = s3_client.list_objects_v2(Bucket=bucket_name, Prefix=prefix)

    if 'Contents' in response:
        for obj in response['Contents']:
            key = obj['Key']
            if key.endswith('.pdf'):
                print(f"Processing: {key}")
                try:
                    text = extract_text_from_pdf(bucket_name, key)
                    candidate_data = parse_resume_text(text, key, folder)
                    insert_candidate_into_db(candidate_data)
                except Exception as e:
                    print(f"Error processing {key}: {e}")
    else:
        print(f"No files found in {prefix}")
