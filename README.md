# 🤖 AI Technical Interview Assistant

> Built at the **Elixirr AI Academy** — a serverless, AI-powered hiring tool that automates candidate screening, interview question generation, and post-interview feedback — all backed by AWS.

---

## Overview

This application is a **Streamlit multi-page web app** that helps HR teams and hiring managers manage the full interview lifecycle:

- Ingest candidate CVs from S3 and extract structured profile data
- Use **Amazon Bedrock (Claude 3 Haiku)** to generate personalised interview questions tailored to the candidate's skills, the target role, the project context, and their career path
- Track interview rounds with questions and answers per candidate
- Surface open vacancies with AI-ranked candidate match scores
- Manage projects and their team / vacancy structure
- Review candidate feedback and make shortlisting decisions — all in one place

---

## Architecture

```mermaid
flowchart TD
    HR(["👤 HR Manager / Interviewer"])

    subgraph UI["🖥️ Streamlit Application"]
        direction TB
        Home["🏠 Home\nHR Chat Assistant"]
        Candidates["🧑‍💼 Candidates\nProfile Browser"]
        TIR["🗣️ Technical Interview Room\nAI Question Generator"]
        IR["📋 Interview Room\nRound Q&A Tracker"]
        Vacancies["📌 Vacancies\nRole & Match Viewer"]
        Projects["📂 Projects\nTeam & Vacancy Manager"]
        Feedback["📝 Feedback\nReview & Shortlist"]
    end

    subgraph AWS["☁️ AWS  —  eu-central-1"]
        direction TB

        subgraph S3["🗂️ Amazon S3\nresume-ingestion-bucket"]
            CVs["📄 data/resumes/\nCandidate CVs (PDF)"]
            CareerPath["📘 data/CareerPath/\nCareer Path Docs (DOCX)"]
        end

        subgraph Bedrock["🤖 Amazon Bedrock"]
            Claude["Claude 3 Haiku\nanthropic.claude-3-haiku-20240307-v1:0"]
        end

        subgraph DynamoDB["🗄️ Amazon DynamoDB"]
            T1[("Candidates")]
            T2[("Projects")]
            T3[("Vacancies")]
            T4[("Feedback")]
            T5[("InterviewQuestionsAndAnswers")]
            T6[("zmawu-interviewquestions\nQuestion Bank")]
        end

        Lambda["λ AWS Lambda\nCV Processing Trigger\n(Placeholder)"]
    end

    %% User → UI
    HR -->|"asks questions\nreviews candidates"| UI

    %% Home page → DynamoDB + Bedrock
    Home -->|"scan candidates"| T1
    Home -->|"HR chat prompt"| Claude
    Claude -->|"structured answer"| Home

    %% Candidates page
    Candidates -->|"scan all profiles"| T1

    %% Technical Interview Room — full pipeline
    TIR -->|"fetch CV PDF"| CVs
    TIR -->|"fetch career path doc"| CareerPath
    TIR -->|"fetch project & role data"| T2
    TIR -->|"fetch question bank"| T6
    TIR -->|"generate questions prompt"| Claude
    Claude -->|"8 technical Qs + coding task"| TIR
    TIR -->|"save questions & answers"| T5

    %% Interview Room (legacy tracker)
    IR -->|"read / write round Q&A"| T5

    %% Vacancies page
    Vacancies -->|"scan roles & matches"| T3

    %% Projects page
    Projects -->|"read / write projects"| T2

    %% Feedback page
    Feedback -->|"read candidate profile"| T1
    Feedback -->|"read interview Q&A"| T5
    Feedback -->|"read/write feedback"| T4
    Feedback -->|"update shortlist status"| T1

    %% Lambda (future)
    Lambda -.->|"future: trigger on S3 upload"| CVs
    Lambda -.->|"future: write parsed profile"| T1

    %% Styling
    classDef awsOrange fill:#FF9900,color:#000,stroke:#c97500
    classDef streamlitRed fill:#FF4B4B,color:#fff,stroke:#c73333
    classDef dbBlue fill:#3F51B5,color:#fff,stroke:#2c3a8c
    classDef s3Green fill:#3F9142,color:#fff,stroke:#2a6630
    classDef aiPurple fill:#6B2FA0,color:#fff,stroke:#4a1f73

    class Claude aiPurple
    class T1,T2,T3,T4,T5,T6 dbBlue
    class CVs,CareerPath s3Green
    class Lambda awsOrange
```

> **Region:** `eu-central-1` &nbsp;|&nbsp; **LLM:** Claude 3 Haiku via Amazon Bedrock &nbsp;|&nbsp; **Storage:** DynamoDB (NoSQL) + S3 (files)

---

## Features

### 🏠 HR Chat Assistant (`Home.py`)

Natural language interface to query candidate data. Ask anything like _"Who applied for a backend role and has Python skills?"_ — Claude reads live DynamoDB data and answers in structured format.

### 🧑‍💼 Candidates (`pages/Candidates.py`)

Interactive AG-Grid table showing all candidates with filters, sorting, and pagination. Displays name, role, email, skills, recommended vacancy/project, and shortlist status.

### 🗣️ Technical Interview Room (`pages/Technical_Interview_Room.py`)

Core AI feature. Given a candidate name, project, and role:

1. Fetches the candidate's CV PDF from S3
2. Fetches the career path document from S3
3. Pulls project and vacancy details from DynamoDB
4. Builds a rich prompt and calls Claude via Bedrock
5. Returns **8 technical questions + 1 coding task** — tailored to the candidate's seniority and skillset
6. Saves all questions and answers back to DynamoDB

### 🗣️ Interview Room (`Interview_Room.py`)

Browse and edit interview Q&A across 3 rounds for any candidate. Questions and answers are stored and retrieved from the `InterviewQuestionsAndAnswers` DynamoDB table.

### 📌 Vacancies (`pages/Vacancies.py`)

Lists all open roles with top-matched candidate names, average similarity scores, skill coverage percentages, and role popularity metrics.

### 📋 Projects (`pages/Projects.py`)

View all projects and their team composition. Add new projects with team members, roles, skillsets, and vacancy flags via a form.

### 📝 Feedback (`pages/Feedback.py`)

Consolidated candidate review page — profile, Round 1 and Round 2 Q&A, feedback summaries, and one-click shortlist actions (Redflag / Proceed to Next Round).

---

## AWS Services Used

| Service             | Purpose                                                                     |
| ------------------- | --------------------------------------------------------------------------- |
| **Amazon DynamoDB** | Stores all structured data (candidates, projects, vacancies, feedback, Q&A) |
| **Amazon S3**       | Stores candidate CV files (PDF/DOCX) and career path documents              |
| **Amazon Bedrock**  | Hosts Claude 3 Haiku for question generation and HR chat                    |
| **AWS Lambda**      | Placeholder for future serverless CV processing trigger                     |

### DynamoDB Tables

| Table                          | Partition Key | Description                                           |
| ------------------------------ | ------------- | ----------------------------------------------------- |
| `Candidates`                   | `CandidateID` | Candidate profiles with CV data, skills, and status   |
| `Projects`                     | `ProjectID`   | Projects with team structure and vacancy info         |
| `Vacancies`                    | `VacancyID`   | Open roles with required skills and candidate matches |
| `Feedback`                     | `CandidateID` | Per-round interview feedback                          |
| `InterviewQuestionsAndAnswers` | `CandidateID` | Generated questions and candidate answers per round   |
| `zmawu-interviewquestions`     | —             | Pre-seeded interview question bank                    |

### S3 Bucket: `resume-ingestion-bucket`

```
resume-ingestion-bucket/
├── data/resumes/          # Candidate CV files (PDF)
└── data/CareerPath/       # Career path documents (DOCX)
```

---

## Project Structure

```
├── Home.py                          # Entry point — HR Chat Assistant
├── Interview_Room.py                # Legacy interview round tracker
├── QuestionGenerator.py             # AI question generation engine
├── lambda_function.py               # AWS Lambda handler (placeholder)
├── requirements.txt                 # Python dependencies
│
├── pages/                           # Streamlit multi-page app pages
│   ├── Candidates.py
│   ├── Technical_Interview_Room.py
│   ├── Vacancies.py
│   ├── Projects.py
│   └── Feedback.py
│
├── forms/
│   └── add_project_form.py          # Reusable project creation form
│
├── utils/
│   └── db_utils.py                  # DynamoDB helper functions
│
└── database/                        # Table creation and seed scripts
    ├── create_candidates_table.py
    ├── create_feedback_table.py
    ├── create_interviewquestionsandanswers.py
    ├── create_projects_table.py
    ├── create_vacancy_table.py
    ├── fitz_seed_candidates.py          # Seed candidates via PyMuPDF CV parsing
    ├── pytesseract_seed_candidates.py   # Seed candidates via OCR CV parsing
    ├── textract_seed_candidates.py      # Seed candidates via AWS Textract
    ├── seed_feedback.py
    ├── seed_interviewquestionsandanswers.py
    ├── seed_projects.py
    ├── seed_vacancies.py
    ├── delete_candidates_items.py
    └── delete_feedback_items.py
```

---

## Getting Started

### Prerequisites

- Python 3.10+
- An AWS account with access to DynamoDB, S3, and Amazon Bedrock
- AWS CLI configured with credentials (`aws configure`)
- Claude 3 Haiku model enabled in Amazon Bedrock (region: `eu-central-1`)

### 1. Clone the repository

```bash
git clone https://github.com/<your-org>/ai-interview-assistant.git
cd ai-interview-assistant
```

### 2. Create and activate a virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure AWS credentials

The app uses `boto3` and reads credentials from your environment. The recommended approach is to configure IAM roles (e.g. via an EC2 instance profile) or use the AWS CLI:

```bash
aws configure
```

> **Never commit AWS credentials to source control.** Use environment variables or IAM roles in production.

### 5. Set your environment variables

Copy the example file and fill in your own AWS resource names:

```bash
cp .env.example .env
```

Then open `.env` and replace the values with your own:

```env
AWS_REGION=eu-central-1
S3_BUCKET_NAME=your-bucket-name
DYNAMO_CANDIDATES_TABLE=Candidates
DYNAMO_PROJECTS_TABLE=Projects
# ... etc
```

The `.env` file is git-ignored — it will never be committed.

### 5. Set up DynamoDB tables

Run each creation script once to provision the required tables:

```bash
python database/create_candidates_table.py
python database/create_projects_table.py
python database/create_vacancy_table.py
python database/create_feedback_table.py
python database/create_interviewquestionsandanswers.py
```

### 6. (Optional) Seed sample data

For candidates, choose **one** of the three CV ingestion strategies:

```bash
# Option A — PyMuPDF (local PDF parsing, no extra AWS services needed)
python database/fitz_seed_candidates.py

# Option B — AWS Textract (best accuracy for scanned PDFs)
python database/textract_seed_candidates.py

# Option C — pytesseract (open-source OCR fallback)
python database/pytesseract_seed_candidates.py
```

Then seed the remaining tables:

```bash
python database/seed_projects.py
python database/seed_vacancies.py
python database/seed_feedback.py
python database/seed_interviewquestionsandanswers.py
```

### 7. Run the app

```bash
streamlit run Home.py
```

The app will open at `http://localhost:8501`.

---

## Required IAM Permissions

The IAM user or role running the app needs the following permissions:

```json
{
  "Effect": "Allow",
  "Action": [
    "dynamodb:Scan",
    "dynamodb:GetItem",
    "dynamodb:PutItem",
    "dynamodb:UpdateItem",
    "s3:GetObject",
    "s3:ListBucket",
    "bedrock:InvokeModel"
  ],
  "Resource": "*"
}
```

---

## Tech Stack

| Layer        | Technology                         |
| ------------ | ---------------------------------- |
| Frontend     | [Streamlit](https://streamlit.io/) |
| AI / LLM     | Amazon Bedrock — Claude 3 Haiku    |
| Database     | Amazon DynamoDB                    |
| File Storage | Amazon S3                          |
| PDF Parsing  | PyMuPDF (`fitz`)                   |
| DOCX Parsing | python-docx                        |
| Table UI     | streamlit-aggrid                   |
| AWS SDK      | boto3                              |

---

## Contributing

This project was built as part of the **Elixirr AI Academy**. Contributions, bug reports, and feature suggestions are welcome — please open an issue or submit a pull request.

---

## License

This project is for educational and demonstration purposes. See [LICENSE](LICENSE) for details.
