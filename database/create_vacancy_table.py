import boto3

# Create a DynamoDB client
dynamodb = boto3.client('dynamodb')

# Create the Vacancies table
try:
    response = dynamodb.create_table(
        TableName='Vacancies',
        KeySchema=[
            {
                'AttributeName': 'VacancyID',
                'KeyType': 'HASH'  # Partition key
            }
        ],
        AttributeDefinitions=[
            {
                'AttributeName': 'VacancyID',
                'AttributeType': 'S'
            }
        ],
        BillingMode='PAY_PER_REQUEST'  # On-demand billing (no throughput management)
    )

    print("Creating Vacancies table...")
    print("Table status:", response['TableDescription']['TableStatus'])

except dynamodb.exceptions.ResourceInUseException:
    print("Vacancies table already exists.")
