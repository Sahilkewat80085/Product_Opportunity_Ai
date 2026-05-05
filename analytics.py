import os
import json
import boto3
from dotenv import load_dotenv

def estimate_revenue(price, reviews_count, bsr=None):
    """
    Proxy revenue estimation based on review count and price.
    Rule of thumb: monthly sales ≈ reviews_count * 0.5
    """
    estimated_monthly_sales = reviews_count * 0.5
    estimated_revenue = estimated_monthly_sales * price
    return estimated_revenue

def analyze_reviews_with_gemini(reviews_list):
    """
    Uses AWS Bedrock (Claude 3 Haiku) to identify key purchase criteria from reviews.
    Requires AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_DEFAULT_REGION in .env
    """
    load_dotenv(override=True)

    if not reviews_list:
        return "No reviews provided for analysis."

    sample_reviews = reviews_list[:100]
    reviews_text = "\n---\n".join(sample_reviews)

    prompt = f"""You are an expert Amazon product analyst and market researcher.

Below are customer reviews for an Amazon product. Your task is to:
1. **Identify the Top 5-7 Key Purchase Criteria** — the most important factors that drove customers to buy this product.
2. **Identify the Top Complaints / Pain Points** — recurring issues or disappointments.
3. **Sentiment Summary** — overall customer sentiment (Positive / Mixed / Negative).
4. **Opportunity Gaps** — based on the complaints, what improvements or alternative products could capture this market?

Be concise, structured, and use bullet points.

--- REVIEWS START ---
{reviews_text}
--- REVIEWS END ---
"""

    try:
        region = os.getenv("AWS_DEFAULT_REGION", "us-east-1")
        client = boto3.client(
            'bedrock-runtime',
            region_name=region,
            aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
            aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY")
        )

        body = json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 1500,
            "messages": [{"role": "user", "content": prompt}]
        })

        response = client.invoke_model(
            body=body,
            modelId='anthropic.claude-3-haiku-20240307-v1:0',
            accept='application/json',
            contentType='application/json'
        )

        response_body = json.loads(response.get('body').read())
        return response_body['content'][0]['text']

    except Exception as e:
        return f"❌ Error: {str(e)}"
