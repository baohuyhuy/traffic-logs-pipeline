import base64
import json
from google.cloud import language_v1
from google.cloud import bigquery

# Initialize clients
nlp_client = language_v1.LanguageServiceClient()
bq_client = bigquery.Client()

# Configuration
DATASET_ID = "analytics_ds"
TABLE_ID = "website_logs"

def process_logs(event, context):
    """Triggered from a Pub/Sub message."""
    # 1. Receive and Parse JSON payload
    pubsub_message = base64.b64decode(event['data']).decode('utf-8')
    log_data = json.loads(pubsub_message)
    
    # Initialize sentiment score to None
    sentiment_score = None
    
    # 2. Call Natural Language API if feedback exists 
    feedback_text = log_data.get("feedback")
    if feedback_text:
        document = language_v1.Document(
            content=feedback_text, 
            type_=language_v1.Document.Type.PLAIN_TEXT
        )
        sentiment = nlp_client.analyze_sentiment(request={'document': document}).document_sentiment
        sentiment_score = float(sentiment.score)
        
    # 3. Enrich the record
    log_data["sentiment_score"] = sentiment_score
    
    # 4. Save to BigQuery
    table_ref = f"{bq_client.project}.{DATASET_ID}.{TABLE_ID}"
    errors = bq_client.insert_rows_json(table_ref, [log_data])
    
    if errors == []:
        print(f"Successfully processed and saved record for: {log_data.get('user_id')}")
    else:
        print(f"Errors inserting into BigQuery: {errors}")