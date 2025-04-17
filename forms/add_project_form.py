# forms/add_project_form.py

import streamlit as st
from datetime import date
import uuid
from utils.db_utils import add_project

def render_add_project_form():
    with st.expander("➕ Add New Project Form", expanded=True):
        with st.form("add_project_form"):
            project_id = st.text_input("Project ID", value=f"P{uuid.uuid4().hex[:4].upper()}")
            name = st.text_input("Project Name")
            description = st.text_area("Project Description", height=150)
            start_date = st.date_input("Start Date", value=date.today())

            st.markdown("### Add Initial Team Members")
            team = []
            for i in range(3):
                with st.expander(f"Team Member {i+1}", expanded=False):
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

            submitted = st.form_submit_button("Submit")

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
                        st.session_state["show_add_form"] = False
                    else:
                        st.error("❌ Failed to add project.")
