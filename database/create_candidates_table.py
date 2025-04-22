import boto3

# Create a DynamoDB client
dynamodb = boto3.client('dynamodb')

# Create the Candidates table
try:
    response = dynamodb.create_table(
        TableName='Candidates',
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
        BillingMode='PAY_PER_REQUEST'  # No capacity provisioning needed
    )

    print("Creating Candidates table...")
    print("Table status:", response['TableDescription']['TableStatus'])

except dynamodb.exceptions.ResourceInUseException:
    print("Candidates table already exists.")

