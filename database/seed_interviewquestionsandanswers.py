import boto3
import uuid
from datetime import datetime

# Connect to DynamoDB tables
dynamodb = boto3.resource('dynamodb')
candidates_table = dynamodb.Table('Candidates')
projects_table = dynamodb.Table('Projects')
vacancies_table = dynamodb.Table('Vacancies')
interview_table = dynamodb.Table('InterviewQuestionsAndAnswers')

# Fetch data
candidates = candidates_table.scan().get("Items", [])
projects = projects_table.scan().get("Items", [])
vacancies = vacancies_table.scan().get("Items", [])

def find_best_project(candidate_skillset):
    for project in projects:
        team = project.get("Team", [])
        for member in team:
            required_skills = member.get("Skillset", [])
            if any(skill in candidate_skillset for skill in required_skills):
                return {
                    "ProjectID": project.get("ProjectID"),
                    "ProjectName": project.get("Name")
                }
    return {"ProjectID": "", "ProjectName": ""}

def find_matching_vacancy(candidate_role):
    for vacancy in vacancies:
        if vacancy.get("Role", "").lower() == candidate_role.lower():
            return vacancy
    return None

# Seed InterviewQuestionsAndAnswers table
for candidate in candidates:
    candidate_id = candidate.get("CandidateID")
    role_applied = candidate.get("RoleAppliedFor", "")
    candidate_skillset = candidate.get("Skillset", [])

    # Get matching vacancy
    matching_vacancy = find_matching_vacancy(role_applied)

    # Find project recommendation based on skillset
    project_info = find_best_project(candidate_skillset)

    item = {
    "CandidateID": candidate_id,
    "CandidateName": candidate.get("Name", ""),
    "RoleAppliedFor": role_applied,
    "VacancyInterviewedFor": matching_vacancy.get("VacancyID", "") if matching_vacancy else "",
    "ProjectInterviewedFor": project_info["ProjectName"],
    "ResumeS3Key": candidate.get("ResumeS3Key", ""),
    
    # ✅ Dummy Round 1 Q&A
    "Round1Questions": [
        "What is your experience with data pipelines?",
        "Can you explain a challenging project you've worked on?",
        "How do you ensure data quality in your workflows?"
    ],
    "Round1Answers": [
        "I have built several data pipelines using Apache Airflow and AWS Glue.",
        "One of the most challenging projects was integrating streaming data from IoT devices with real-time dashboards.",
        "I use data validation checks, automated tests, and monitoring alerts to maintain data quality."
    ],

    # Empty for now
    "Round2Questions": {},
    "Round2Answers": {},
    "Round3Questions": {},
    "Round3Answers": {},

    "Round1Date": "",
    "Round2Date": "",
    "Round3Date": "",
    "LastInteractionDate": datetime.now().isoformat()
}


    interview_table.put_item(Item=item)
    print(f"✅ Seeded interview entry for {item['CandidateName']}")

print("✅ InterviewQuestionsAndAnswers table seeding complete.")


