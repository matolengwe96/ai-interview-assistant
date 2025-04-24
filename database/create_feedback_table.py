import boto3

# Create a DynamoDB client
dynamodb = boto3.client('dynamodb')

# Create the Feedback table
try:
    response = dynamodb.create_table(
        TableName='Feedback',
        KeySchema=[
            {
                'AttributeName': 'CandidateID',
                'KeyType': 'HASH'  # Partition key
            }
        ],
        AttributeDefinitions=[
            {
                'AttributeName': 'CandidateID',
                'AttributeType': 'S'
            }
        ],
        BillingMode='PAY_PER_REQUEST'  # On-demand pricing, no provisioning needed
    )

    print("✅ Creating Feedback table...")
    print("Table status:", response['TableDescription']['TableStatus'])

except dynamodb.exceptions.ResourceInUseException:
    print("⚠️ Feedback table already exists.")
