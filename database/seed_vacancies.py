# This is some explanation:
# Embedding Matching Logic: Cosine Similarity
# 1. Loop through all vacant roles in Projects
# 2. Compare each one to all candidate embeddings
# 3. Save top 3 matches + metadata into Vacancies
import boto3
import uuid
import numpy as np
from decimal import Decimal
from scipy.spatial.distance import cosine
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from utils.db_utils import get_all_projects

# AWS setup
vacancy_table = boto3.resource('dynamodb').Table('Vacancies')
candidate_table = boto3.resource('dynamodb').Table('Candidates')

# ───────────────────────────────────────────────────────────────
# Helper Functions
# ───────────────────────────────────────────────────────────────

def to_decimal_list(lst):
    return [Decimal(str(x)) for x in lst]

def from_decimal_list(dlist):
    return [float(x) for x in dlist]

def compute_cosine_similarity(vec1, vec2):
    try:
        return 1 - cosine(vec1, vec2)
    except:
        return 0.0

def get_top_matching_candidates(vacancy_embedding, top_n=3):
    response = candidate_table.scan()
    candidates = response.get("Items", [])
    scored = []

    for c in candidates:
        if "Embedding" not in c:
            continue
        cand_embedding = from_decimal_list(c["Embedding"])
        score = compute_cosine_similarity(vacancy_embedding, cand_embedding)
        scored.append({
            "CandidateID": c["CandidateID"],
            "Name": c.get("Name", "Unknown"),
            "Similarity": Decimal(str(round(score, 3)))
        })

    scored.sort(key=lambda x: x["Similarity"], reverse=True)
    return scored[:top_n]

def get_skill_coverage(skillset):
    response = candidate_table.scan()
    candidates = response.get("Items", [])
    count = 0
    for skill in skillset:
        if any(skill in c.get("Skillset", []) for c in candidates):
            count += 1
    return round((count / len(skillset)) * 100, 2) if skillset else 0.0

def count_popular_roles(role_name):
    response = candidate_table.scan()
    return sum(
        role_name.lower() in c.get("RoleAppliedFor", "").lower()
        for c in response.get("Items", [])
    )

# ───────────────────────────────────────────────────────────────
# Main Seeding Logic
# ───────────────────────────────────────────────────────────────

def seed_vacancies():
    projects = get_all_projects()
    inserted = 0

    for project in projects:
        project_id = project["ProjectID"]
        project_name = project["Name"]
        start_date = project["StartDate"]

        for member in project.get("Team", []):
            if member.get("Vacant") and "Embedding" in member:
                role = member.get("Role", "Unknown Role")
                skillset = member.get("Skillset", [])
                embedding = member["Embedding"]
                float_embedding = from_decimal_list(embedding)

                top_matches = get_top_matching_candidates(float_embedding, top_n=3)
                skill_coverage = get_skill_coverage(skillset)
                popularity = count_popular_roles(role)

                vacancy_item = {
                    "VacancyID": str(uuid.uuid4()),
                    "ProjectID": project_id,
                    "ProjectName": project_name,
                    "Role": role,
                    "Skillset": skillset,
                    "Embedding": embedding,
                    "StartDate": start_date,
                    "Status": "Open",
                    "TopCandidates": top_matches,
                    "SkillCoverage": Decimal(str(skill_coverage)),
                    "RolePopularity": popularity
                }

                vacancy_table.put_item(Item=vacancy_item)
                print(f"✅ Seeded vacancy: {role} in project {project_name}")
                inserted += 1

    print(f"\n🎯 Done. {inserted} vacancies seeded into the Vacancies table.")

# ───────────────────────────────────────────────────────────────
# Run
# ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    seed_vacancies()
