import boto3
from datetime import datetime

# Create DynamoDB client
dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table('Projects')  # Ensure you're pointing to the correct table

# Define your data
# Project 1
project_data1 = {
  "ProjectID": "P001",
  "Name": "Insurance Claims EDW Build",
  "Description": "This POC involves building a cloud-based EDW and light reporting layer for a client in the insurance industry. The focus is on migrating claims data from an on-prem SQL Server into Azure, with the possibility of using Snowflake as the target platform. Power BI will be used for basic reporting to support claims analysis and operational insights. The scope includes data modeling, ingestion pipeline setup, transformation logic, and dashboard development. The team will also provide architectural guidance to support a scalable long-term solution.",
  "StartDate": "2025-05-01",
  "Team": [
    {
      "Name": "John Doe",
      "Role": "Senior Data Engineer",
      "Skillset": ["Azure Data Factory", "Synapse", "SQL", "Python", "Delta Lake", "Snowflake"],
      "Vacant": False
    },
    {
      "Name": "Jane Smith",
      "Role": "Data Engineer",
      "Skillset": ["ETL", "T-SQL", "ADF", "Pipeline Orchestration"],
      "Vacant": False
    },
    {
      "Name": "Mary Williams",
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
    "Description": "POC leveraging GenAI to translate legal contract clauses...",
    "StartDate": "2025-05-15",
    "Team": [
        {
            "Name": "Emily Carter",
            "Role": "Principal",
            "Skillset": ["Gen AI solution design", "LLM integration", "Stakeholder communication"],
            "Vacant": False
        },
        {
            "Name": "Luke Wong",
            "Role": "Senior AI Engineer",
            "Skillset": ["LLM APIs", "Prompt engineering", "Sensitive data handling"],
            "Vacant": False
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
    "Description": "This opportunity is part of a broader digital transformation initiative covering seven domains, including CRM, website and mobile app development, and AI capability building. Our focus in this bid is on the CRM integration and website rebuild tracks. The work involves integrating customer data across systems, enabling seamless user journeys, and delivering a modern, responsive website experience. Reporting capabilities will also be enhanced to support data-driven customer engagement strategies. The team will collaborate closely with other domain leads to ensure alignment across the transformation effort.",
    "StartDate": "2025-06-01",
    "Team": [
        {
            "Name": "",
            "Role": "Principal Engineer",
            "Skillset": ["CRM architecture", "Integration strategy", "Stakeholder alignment", "Salesforce", "Dynamics"],
            "Vacant": True
        },
        {
            "Name": "Tom Evans",
            "Role": "Engineer",
            "Skillset": ["API development", "Data integration", "Front-end/back-end coordination", "Web platforms"],
            "Vacant": False
        },
        {
            "Name": "",
            "Role": "Reporting Engineer",
            "Skillset": ["Marketing dashboards", "CRM dashboards", "SQL", "Power BI", "Tableau"],
            "Vacant": True
        }
    ]
}


# Insert the item into DynamoDB
table.put_item(Item=project_data1)
table.put_item(Item=project_data_2)
table.put_item(Item=project_data_3)

print("PutItem succeeded")
