import streamlit as st
import boto3
import pandas as pd
from datetime import date
import uuid
from utils.db_utils import get_all_projects, add_project
from forms.add_project_form import render_add_project_form

# Set up DynamoDB connection
dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table('Projects')

# Function to fetch all projects
projects = get_all_projects()

# Sidebar navigation
# st.sidebar.title("📊 Project Dashboard")
# page = st.sidebar.radio("Navigate", [
#     "📋 View Projects & Vacancies",
#      "➕ Add New Project"
# #     "👥 View Team Directory (Coming Soon)",
# #     "📊 Reporting Overview (Coming Soon)"
# ])

# Initialize session state
if "show_add_form" not in st.session_state:
    st.session_state["show_add_form"] = False

# Title
st.title("📋 Projects & Vacancies")

# Button to toggle Add Project form
if st.button("➕ Add New Project"):
    st.session_state["show_add_form"] = not st.session_state["show_add_form"]

# Show Add Project Form
if st.session_state["show_add_form"]:
    with st.form("add_project_form"):
        st.subheader("➕ Add New Project")

        project_id = st.text_input("Project ID", value=f"P{uuid.uuid4().hex[:4].upper()}")
        name = st.text_input("Project Name")
        description = st.text_area("Project Description", height=150)
        start_date = st.date_input("Start Date", value=date.today())

        st.markdown("### Add Initial Team Members")

        team = []
        for i in range(3):
            st.markdown(f"#### Team Member {i+1}")
            member_name = st.text_input(f"Name #{i+1}", key=f"name_{i}")
            member_role = st.text_input(f"Role #{i+1}", key=f"role_{i}")
            member_skillset = st.text_input(f"Skillset (comma-separated) #{i+1}", key=f"skill_{i}")
            member_vacant = st.checkbox(f"Is this position vacant? #{i+1}", key=f"vacant_{i}")

            if member_name or member_role or member_skillset:
                team.append({
                    "Name": member_name,
                    "Role": member_role,
                    "Skillset": [s.strip() for s in member_skillset.split(",") if s.strip()],
                    "Vacant": member_vacant
                })

        # Submit + Cancel buttons side by side
        col1, col2 = st.columns([1, 1])
        with col1:
            submitted = st.form_submit_button("Add Project")
        with col2:
            cancel = st.form_submit_button("Cancel")

        if submitted:
            if not name or not description:
                st.error("Please complete the required fields.")
            else:
                project_data = {
                    "ProjectID": project_id,
                    "Name": name,
                    "Description": description,
                    "StartDate": str(start_date),
                    "Team": team
                }
                success = add_project(project_data)
                if success:
                    st.success(f"✅ Project '{name}' added successfully!")
                    st.balloons()
                    st.session_state["show_add_form"] = False  # hide form again
                else:
                    st.error("❌ Failed to add project. Check logs or permissions.")

        # Cancel logic
        elif cancel:
            st.session_state["show_add_form"] = False
            st.warning("❌ Project creation cancelled.")
            st.experimental_rerun()



# Show Projects Table
projects = get_all_projects()
if not projects:
    st.warning("No projects found.")
else:
    data = []
    for project in projects:
        vacancies = [m.get('Role', 'Unknown Role') for m in project.get('Team', []) if m.get('Vacant')]
        skillset_set = {s for m in project.get('Team', []) for s in m.get('Skillset', [])}
        data.append({
            'Project ID': project['ProjectID'],
            'Name': project['Name'],
            'Start Date': project['StartDate'],
            'Vacancies': ", ".join(vacancies) if vacancies else "None",
            'Skillset': ", ".join(sorted(skillset_set)) if skillset_set else "None"
        })

    df = pd.DataFrame(data)
    with st.expander("📋 View All Projects (Scrollable Table)", expanded=True):
        st.dataframe(df, use_container_width=False, height=300)

# # View Projects Page
# if page == "📋 View Projects & Vacancies":
#     st.title("📋 Projects & Vacancies")

#     projects = get_all_projects()

#     if not projects:
#         st.warning("No projects found.")
#     else:
#         # Create a dataframe from projects
#         data = []
#         for project in projects:
#             # Collect vacancies
#             vacancies = []
#             for member in project.get('Team', []):
#                 if member.get('Vacant'):
#                     vacancies.append(member.get('Role', 'Unknown Role'))

#             # Collect and flatten skillsets from all team members
#             skillset_set = set()  # use set to avoid duplicates
#             for member in project.get('Team', []):
#                 skillset_list = member.get('Skillset', [])
#                 skillset_set.update(skillset_list)

#             data.append({
#                 'Project ID': project['ProjectID'],
#                 'Name': project['Name'],
#                 'Start Date': project['StartDate'],
#                 'Vacancies': ", ".join(vacancies) if vacancies else "None",
#                 'Skillset': ", ".join(sorted(skillset_set)) if skillset_set else "None"
#             })

#         df = pd.DataFrame(data)
#         with st.expander("📋 View All Projects (Scrollable Table)", expanded=True):
#             st.dataframe(df, use_container_width=False, height=300)
# elif page == "➕ Add New Project":
#     st.title("➕ Add New Project")

#     with st.form("add_project_form"):
#         project_id = st.text_input("Project ID", value=f"P{uuid.uuid4().hex[:4].upper()}")
#         name = st.text_input("Project Name")
#         description = st.text_area("Project Description", height=150)
#         start_date = st.date_input("Start Date", value=date.today())

#         st.markdown("### Add Initial Team Members")

#         team = []
#         for i in range(3):
#             with st.expander(f"Team Member {i+1}", expanded=False):
#                 member_name = st.text_input(f"Name #{i+1}", key=f"name_{i}")
#                 member_role = st.text_input(f"Role #{i+1}", key=f"role_{i}")
#                 member_skillset = st.text_input(f"Skillset (comma-separated) #{i+1}", key=f"skill_{i}")
#                 member_vacant = st.checkbox(f"Is this position vacant? #{i+1}", key=f"vacant_{i}")

#                 if member_name or member_role or member_skillset:
#                     team.append({
#                         "Name": member_name,
#                         "Role": member_role,
#                         "Skillset": [s.strip() for s in member_skillset.split(",") if s.strip()],
#                         "Vacant": member_vacant
#                     })

#         submitted = st.form_submit_button("Add Project")

#         if submitted:
#             if not name or not description:
#                 st.error("Please complete the required fields.")
#             else:
#                 from utils.db_utils import add_project  # import only where needed
#                 project_data = {
#                     "ProjectID": project_id,
#                     "Name": name,
#                     "Description": description,
#                     "StartDate": str(start_date),
#                     "Team": team
#                 }
#                 success = add_project(project_data)
#                 if success:
#                     st.success(f"✅ Project '{name}' added successfully!")
#                     st.balloons()
#                 else:
#                     st.error("❌ Failed to add project. Check logs or permissions.")

# # Placeholder pages
# else:
#     st.title(page)
#     st.info("This feature is under construction. Stay tuned!")

