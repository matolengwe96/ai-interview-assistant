import boto3

# Don't run this code unless you want to delete all feedback items from the DynamoDB table.
# # Initialize DynamoDB
# dynamodb = boto3.resource("dynamodb")
# feedback_table = dynamodb.Table("Feedback")

# # Function to delete all feedback items
# def delete_all_feedback_items():
#     print("🔁 Deleting all items from Feedback table...")
#     response = feedback_table.scan()
#     items = response.get("Items", [])

#     with feedback_table.batch_writer() as batch:
#         for item in items:
#             batch.delete_item(Key={"CandidateID": item["CandidateID"]})

#     print(f"✅ Deleted {len(items)} feedback entries.")

# if __name__ == "__main__":
#     delete_all_feedback_items()
#     print("🗑️ All feedback items deleted successfully.")