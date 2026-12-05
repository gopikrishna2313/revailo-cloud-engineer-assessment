import os
import boto3
from botocore.exceptions import ClientError

dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(os.environ["RESULTS_TABLE"])


def lambda_handler(event, context):
    job_id = event["job_id"]
    page_no = int(event["page_no"])
    area_sqft = page_no * 10

    item = {
        "job_id": job_id,
        "page_no": page_no,
        "area_sqft": area_sqft,
    }

    # Deterministic key and value make retries/replays idempotent.
    try:
        table.put_item(
            Item=item,
            ConditionExpression=(
                "attribute_not_exists(job_id) "
                "AND attribute_not_exists(page_no)"
            ),
        )
    except ClientError as error:
        if error.response["Error"]["Code"] != "ConditionalCheckFailedException":
            raise

        existing = table.get_item(
            Key={"job_id": job_id, "page_no": page_no},
            ConsistentRead=True,
        ).get("Item")

        if existing != item:
            raise RuntimeError(
                f"Existing result differs for {job_id}, page {page_no}"
            )

    return item
