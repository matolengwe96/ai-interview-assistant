import boto3

# Initialize DynamoDB client
dynamodb = boto3.resource('dynamodb')

# Table name
table_name = 'InterviewQuestionsAndAnswers'

# Create the table
try:
    table = dynamodb.create_table(
        TableName=table_name,
        KeySchema=[
            {
                'AttributeName': 'CandidateID',
                'KeyType': 'HASH'  # Partition key
            }
        ],
        AttributeDefinitions=[
            {
                'AttributeName': 'CandidateID',
                'AttributeType': 'S'  # UUID as string
            }
        ],
        BillingMode='PAY_PER_REQUEST',  # On-demand billing
    )

    print(f"Creating table '{table_name}'...")
    table.meta.client.get_waiter('table_exists').wait(TableName=table_name)
    print(f"Table '{table_name}' created successfully.")

except Exception as e:
    print(f"Error creating table: {e}")
