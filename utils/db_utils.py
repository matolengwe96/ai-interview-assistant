import boto3
from botocore.exceptions import ClientError


#This function is used in the projects page to populate the data.
def get_all_projects():
    dynamodb = boto3.resource('dynamodb')
    table = dynamodb.Table('Projects')
    response = table.scan()
    return response.get('Items', [])

#This function is used in the projects page to add a new project.
def add_project(project_data):
    try:
        dynamodb = boto3.resource('dynamodb')
        table = dynamodb.Table('Projects')
        table.put_item(Item=project_data)
        return True
    except ClientError as e:
        print(f"Error: {e}")
        return False