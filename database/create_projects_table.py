import boto3

dynamodb = boto3.client('dynamodb')

def create_projects_table():
    existing_tables = dynamodb.list_tables()['TableNames']
    if 'Projects' in existing_tables:
        print("✅ 'Projects' table already exists.")
        return

    dynamodb.create_table(
        TableName='Projects',
        KeySchema=[
            {'AttributeName': 'ProjectID', 'KeyType': 'HASH'}
        ],
        AttributeDefinitions=[
            {'AttributeName': 'ProjectID', 'AttributeType': 'S'}
        ],
        ProvisionedThroughput={
            'ReadCapacityUnits': 5,
            'WriteCapacityUnits': 5
        }
    )

    print("🛠️ 'Projects' table is being created...")

create_projects_table()
