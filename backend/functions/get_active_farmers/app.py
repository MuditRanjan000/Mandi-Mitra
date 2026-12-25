import json
import os
import boto3
import logging
from decimal import Decimal

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Global variables for reuse
dynamodb = boto3.resource('dynamodb')
table_name = os.environ.get("FARMER_PROFILES_TABLE", "FarmerProfiles")
table = dynamodb.Table(table_name)

class DecimalEncoder(json.JSONEncoder):
    def default(self, o):
        if isinstance(o, Decimal):
            return float(o)
        return super().default(o)

def lambda_handler(event, context):
    """
    AWS Lambda adapter for GetActiveFarmers.
    Scans the FarmerProfiles table and returns the active farmers.
    """
    try:
        logger.info(f"Scanning table {table_name} for active farmers")
        
        # Simple scan for MVP. In production, we'd use a GSI with active status.
        response = table.scan()
        items = response.get('Items', [])
        
        # Handle pagination if necessary
        while 'LastEvaluatedKey' in response:
            response = table.scan(ExclusiveStartKey=response['LastEvaluatedKey'])
            items.extend(response.get('Items', []))
            
        logger.info(f"Retrieved {len(items)} farmer profiles")
        
        # Convert Decimals to float for JSON serialization
        items = json.loads(json.dumps(items, cls=DecimalEncoder))
        
        return {
            'statusCode': 200,
            'active_farmers': items
        }
    except Exception as e:
        logger.error(f"Internal Error: {type(e).__name__} - {e}")
        return {
            'statusCode': 500,
            'error': "Failed to get active farmers"
        }
