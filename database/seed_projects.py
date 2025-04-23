import boto3
from datetime import datetime
from langchain_aws import BedrockEmbeddings
from decimal import Decimal

# Create DynamoDB client
dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table('Projects')  # Ensure you're pointing to the correct table

#This embeddings function is for the full project

def embed_full_project(project_data):
    # Combine relevant fields for context-rich embedding
    project_text = f"{project_data['Name']}\n{project_data['Description']}\nStart Date: {project_data['StartDate']}"
    embedding = embedder.embed_query(project_text)
    project_data["ProjectEmbedding"] = [Decimal(str(x)) for x in embedding]
    return project_data


#Generate Text for Embedding
#We’ll create a textual representation per team member (only for vacant ones):
# ADDED: Format input text for embedding
def format_embedding_input(role, skillset):
    return f"{role}: {', '.join(skillset)}"

# ADDED: Instantiate Titan embedder
embedder = BedrockEmbeddings(model_id="amazon.titan-embed-text-v1", region_name="eu-central-1")

# ADDED: Add embedding to each vacant role
def add_embeddings_to_team(team):
    for member in team:
        if member.get("Vacant"):
            text_input = format_embedding_input(member["Role"], member["Skillset"])
            embedding = embedder.embed_query(text_input)
            member["Embedding"] = [Decimal(str(x)) for x in embedding]
    return team

# ADDED: Reusable method to embed and insert project
def insert_project_with_embeddings(project_data):
    project_data["Team"] = add_embeddings_to_team(project_data["Team"]) #for individual roles
    project_data = embed_full_project(project_data) #for full projects
    table.put_item(Item=project_data)

# ─────────────── Define Projects ───────────────
# Project 1
project_data1 = {
  "ProjectID": "P001",
  "Name": "Insurance Claims EDW Build",
  "Description": "This POC involves building a cloud-based EDW and light reporting layer for a client in the "
  "insurance industry. The focus is on migrating claims data from an on-prem SQL Server "
  "into Azure, with the possibility of using Snowflake as the target platform. Power BI will "
  "be used for basic reporting to support claims analysis and operational insights. The "
  "scope includes data modeling, ingestion pipeline setup, transformation logic, and "
  "dashboard development. The team will also provide architectural guidance to support a "
  "scalable long-term solution.",
  "StartDate": "2025-05-01",
  "ProjectEmbedding": [],
  "Team": [
    {
      "Name": "", #"John Doe",
      "Role": "Senior Data Engineer",
      "Skillset": ["Azure Data Factory", "Synapse", "SQL", "Python", "Delta Lake", "Snowflake"],
      "Vacant": True
    },
    {
      "Name": "", #"Jane Smith",
      "Role": "Data Engineer",
      "Skillset": ["ETL", "T-SQL", "ADF", "Pipeline Orchestration"],
      "Vacant": True
    },
    {
      "Name": "", #"Mary Williams",
      "Role": "Data Engineer",
      "Skillset": ["ETL", "T-SQL", "ADF", "Pipeline Orchestration"],
      "Vacant": True
    },
    {
      "Name": "",
      "Role": "Principal",
      "Skillset": ["EDW Architecture", "Cloud Strategy (Azure/Snowflake)", "Data Governance", "Client Engagement"],
      "Vacant": True
    }
  ]
}

# Project 2
project_data_2 = {
    "ProjectID": "P002",
    "Name": "Contract Clause AI Summarizer",
    "Description": "This POC focuses on leveraging Generative AI to translate free-text legal contract clauses into "
    "structured summaries and standardized tags for downstream processing. Contract data will be "
    "read from an on-prem SQL Server, passed through a fine-tuned or prompt-engineered LLM, and "
    "the resulting structured output will be written back to the database. The goal is to automate "
    "and streamline contract analysis, reducing manual review time and improving consistency. The "
    "team will ensure data security and confidentiality throughout the pipeline. Evaluation will focus "
    "on model accuracy, handling of legal edge cases, and integration performance.",
    "StartDate": "2025-05-15",
    "ProjectEmbedding": [],
    "Team": [
        {
            "Name": "", #"Emily Carter",
            "Role": "Principal",
            "Skillset": ["Gen AI solution design", "LLM integration", "Stakeholder communication"],
            "Vacant": True
        },
        {
            "Name": "", #"Luke Wong",
            "Role": "Senior AI Engineer",
            "Skillset": ["LLM APIs", "Prompt engineering", "Sensitive data handling"],
            "Vacant": True
        },
        {
            "Name": "",
            "Role": "Mid AI Engineer",
            "Skillset": ["Python", "Data pipelines", "SQL Server integration", "Fine-tuning"],
            "Vacant": True
        }
    ]
}

# Project 3
project_data_3 = {
    "ProjectID": "P003",
    "Name": "Digital Transformation CRM & Web Integration",
    "Description": "This opportunity is part of a broader digital transformation initiative covering seven "
    "domains, including CRM, website and mobile app development, and AI capability "
    "building. Our focus in this bid is on the CRM integration and website rebuild tracks. The "
    "work involves integrating customer data across systems, enabling seamless user "
    "journeys, and delivering a modern, responsive website experience. Reporting "
    "capabilities will also be enhanced to support data-driven customer engagement "
    "strategies. The team will collaborate closely with other domain leads to ensure "
    "alignment across the transformation effort.",
    "StartDate": "2025-06-01",
    "ProjectEmbedding": [],
    "Team": [
        {
            "Name": "",
            "Role": "Principal Engineer",
            "Skillset": ["CRM architecture", "Integration strategy", "Stakeholder alignment", "Salesforce", "Dynamics"],
            "Vacant": True
        },
        {
            "Name": "", #"Tom Evans",
            "Role": "Engineer",
            "Skillset": ["API development", "Data integration", "Front-end/back-end coordination", "Web platforms"],
            "Vacant": True
        },
        {
            "Name": "",
            "Role": "Reporting Engineer",
            "Skillset": ["Marketing dashboards", "CRM dashboards", "SQL", "Power BI", "Tableau"],
            "Vacant": True
        }
    ]
}

# ─────────────── Insert Projects with Embeddings ───────────────
insert_project_with_embeddings(project_data1)   # ➕ ADDED
insert_project_with_embeddings(project_data_2)  # ➕ ADDED
insert_project_with_embeddings(project_data_3)  # ➕ ADDED

print("PutItem with embeddings succeeded")

# ─────────────── Initial seeding of Projects without embeddings column───────────────
# # Insert the item into DynamoDB
# table.put_item(Item=project_data1)
# table.put_item(Item=project_data_2)
# table.put_item(Item=project_data_3)

# print("PutItem succeeded")
