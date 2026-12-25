import json
import os
import boto3
import logging
from botocore.exceptions import ClientError
import datetime
import decimal

logger = logging.getLogger()
logger.setLevel(logging.INFO)

dynamodb = boto3.resource('dynamodb')
table_name = os.environ.get("RECOMMENDATION_LOG_TABLE", "RecommendationLog")
table = dynamodb.Table(table_name)

def lambda_handler(event, context):
    """
    Logs the final recommendation or skipped action to DynamoDB.
    Implements idempotency using farmer_id and run_date.
    """
    try:
        farmer_data = event.get('farmer', {})
        farmer_id = farmer_data.get('farmer_id')
        run_date_str_raw = event.get('run_date', datetime.date.today().isoformat())
        run_date_str = run_date_str_raw[:10]
        
        # Output from TimingDispatchAgent or fallback
        dispatch_result = event.get('dispatch_result', {})
        action = dispatch_result.get('recommendation', {}).get('action', dispatch_result.get('action', 'ERROR'))
        
        if not farmer_id:
            raise ValueError("farmer_id missing from event payload")
            
        item_raw = {
            'farmer_id': farmer_id,
            'run_date': run_date_str,
            'action': action,
            'dispatch_result': dispatch_result,
            'timestamp': datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'crop': farmer_data.get('crop')
        }
        item = json.loads(json.dumps(item_raw), parse_float=decimal.Decimal)
        
        # Idempotency: conditional write on farmer_id + run_date
        try:
            table.put_item(
                Item=item,
                ConditionExpression='attribute_not_exists(farmer_id) AND attribute_not_exists(run_date)'
            )
            logger.info(f"Successfully logged recommendation for {farmer_id} on {run_date_str}")
        except ClientError as e:
            if e.response['Error']['Code'] == 'ConditionalCheckFailedException':
                logger.info(f"Idempotency hit: Log for {farmer_id} on {run_date_str} already exists.")
            else:
                raise
                
        return {
            'statusCode': 200,
            'status': 'LOGGED',
            'farmer_id': farmer_id
        }
        
    except Exception as e:
        logger.error(f"Internal Error: {type(e).__name__} - {e}")
        # Not throwing here so the Map state Catch block can record pipeline failure cleanly
        return {
            'statusCode': 500,
            'error': str(e)
        }
