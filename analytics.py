import os
import json
import boto3
from dotenv import load_dotenv

load_dotenv()

def estimate_revenue(price, reviews_count, bsr=None):
    """
    Naive revenue estimation.
    In a real app, this would use a complex BSR-to-sales curve lookup.
    Here we use a simple proxy: assume a certain number of monthly sales based on review velocity.
    Rule of thumb proxy: total sales could be ~10x to 50x the number of total reviews.
    Let's assume monthly sales = reviews_count * 0.5 (just for demo purposes).
    """
    estimated_monthly_sales = reviews_count * 0.5
    estimated_revenue = estimated_monthly_sales * price
    return estimated_revenue

def analyze_reviews_with_bedrock(reviews_list):
    """
    Uses AWS Bedrock (Claude 3 Haiku) to identify key purchase criteria from reviews.
    Ensure AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, and AWS_REGION are in .env or environment.
    """
    if not reviews_list:
        return "No reviews provided for analysis."
        
    prompt = f"""
You are an expert product analyst. Review the following customer reviews for an Amazon product.
Identify the customers' key purchase criteria (the most important factors driving them to buy this product).
Provide a concise summary with bullet points.

Reviews:
{json.dumps(reviews_list[:50])} # limiting to 50 for token limits
"""

    try:
        # Initialize Bedrock client
        # It will automatically pick up AWS credentials from the environment
        region = os.getenv("AWS_DEFAULT_REGION", "us-east-1")
        client = boto3.client('bedrock-runtime', region_name=region)
        
        # Claude 3 format
        body = json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 1000,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        })
        
        model_id = 'anthropic.claude-3-haiku-20240307-v1:0'
        
        response = client.invoke_model(
            body=body,
            modelId=model_id,
            accept='application/json',
            contentType='application/json'
        )
        
        response_body = json.loads(response.get('body').read())
        return response_body['content'][0]['text']
        
    except Exception as e:
        print(f"Error calling AWS Bedrock: {e}")
        return f"Error analyzing reviews: {e}\nPlease check your AWS credentials and model access in Bedrock."
