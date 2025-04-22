# import boto3

# dynamodb = boto3.resource('dynamodb')
# table = dynamodb.Table('Candidates')

# def delete_all_items():
#     scan = table.scan()
#     with table.batch_writer() as batch:
#         for item in scan['Items']:
#             batch.delete_item(Key={'CandidateID': item['CandidateID']})
#     print("All items deleted.")

# delete_all_items()
