import os
import json
import boto3
import pandas as pd
import numpy as np
from dotenv import load_dotenv

def safe_float(val, default=0.0):
    """Safely convert a value to float."""
    try:
        return float(val)
    except (ValueError, TypeError):
        return default


def normalize_products(products):
    """Ensure all numeric fields are proper floats."""
    for p in products:
        p['price'] = safe_float(p.get('price', 0))
        p['rating'] = safe_float(p.get('rating', 0))
        p['reviews_count'] = safe_float(p.get('reviews_count', 0))
    return products


# ─────────────────────────────────────────────
# REVENUE ESTIMATION
# ─────────────────────────────────────────────
def estimate_revenue(price, reviews_count):
    """
    Proxy revenue estimation.
    Rule of thumb: monthly sales ≈ reviews_count * 0.5
    """
    price = safe_float(price)
    reviews_count = safe_float(reviews_count)
    estimated_monthly_sales = reviews_count * 0.5
    return estimated_monthly_sales * price


# ─────────────────────────────────────────────
# GEMINI LLM CALLER
# ─────────────────────────────────────────────
def call_gemini(prompt):
    """
    Calls Google Gemini 1.5 Flash using the GEMINI_API_KEY.
    """
    load_dotenv(override=True)
    import google.generativeai as genai
    
    gemini_key = os.getenv("GEMINI_API_KEY", "")
    if not gemini_key or gemini_key == "paste_your_key_here":
        return "❌ **Missing Gemini API Key.** Please add `GEMINI_API_KEY=your_key` to your `.env` file."
    
    try:
        genai.configure(api_key=gemini_key)
        model = genai.GenerativeModel("gemini-2.5-flash")
        response = model.generate_content(prompt)
        return response.text
            
    except Exception as gemini_err:
        return f"❌ **Gemini API Error:** {gemini_err}"


# ─────────────────────────────────────────────
# INSIGHT 1: MARKET SIZE ESTIMATION
# ─────────────────────────────────────────────
def get_market_overview(products):
    """Returns top-level KPIs."""
    total_revenue = sum(p['Estimated Monthly Revenue (₹)'] for p in products)
    avg_price = np.mean([p['price'] for p in products])
    avg_rating = np.mean([p['rating'] for p in products if p['rating'] > 0])
    avg_reviews = np.mean([p['reviews_count'] for p in products])
    return {
        "total_revenue": total_revenue,
        "avg_price": avg_price,
        "avg_rating": avg_rating,
        "avg_reviews": avg_reviews,
        "product_count": len(products)
    }


# ─────────────────────────────────────────────
# INSIGHT 2: MARKET CONCENTRATION
# ─────────────────────────────────────────────
def get_market_concentration(products):
    """Returns top 3 revenue share and top players."""
    sorted_products = sorted(products, key=lambda x: x['Estimated Monthly Revenue (₹)'], reverse=True)
    total_revenue = sum(p['Estimated Monthly Revenue (₹)'] for p in products)
    top3_revenue = sum(p['Estimated Monthly Revenue (₹)'] for p in sorted_products[:3])
    top3_share = (top3_revenue / total_revenue * 100) if total_revenue > 0 else 0
    return {
        "top3_share": top3_share,
        "top_players": sorted_products[:5],
        "total_revenue": total_revenue
    }


# ─────────────────────────────────────────────
# INSIGHT 3: PRICE vs RATING GAP
# ─────────────────────────────────────────────
def get_price_rating_gaps(products):
    """Identify overvalued and undervalued products."""
    df = pd.DataFrame(products)
    df = df[df['rating'] > 0]
    
    avg_price = df['price'].median() if not df.empty else 0
    avg_rating = df['rating'].median() if not df.empty else 0
    
    if df.empty:
        return {"overvalued": [], "undervalued": [], "avg_price": avg_price, "avg_rating": avg_rating}
    
    # Use ±10% bands around the median so more products qualify
    price_threshold_high = avg_price * 0.90   # >90% of median = "high price"
    price_threshold_low  = avg_price * 1.10   # <110% of median = "low price"
    rating_threshold_low = avg_rating - 0.1   # >0.1 below median = "low rating"
    rating_threshold_high = avg_rating + 0.0  # at or above median = "high rating"

    overvalued = df[
        (df['price'] >= price_threshold_high) & (df['rating'] <= rating_threshold_low)
    ].sort_values('price', ascending=False).to_dict('records')
    
    undervalued = df[
        (df['price'] <= price_threshold_low) & (df['rating'] >= rating_threshold_high)
    ].sort_values('rating', ascending=False).to_dict('records')
    
    # Fallback: if still empty, pick the extremes manually
    if not overvalued:
        overvalued = df.sort_values(['price'], ascending=False).head(3).to_dict('records')
    if not undervalued:
        undervalued = df.sort_values(['rating'], ascending=False).head(3).to_dict('records')
    
    return {
        "overvalued": overvalued[:5],
        "undervalued": undervalued[:5],
        "avg_price": avg_price,
        "avg_rating": avg_rating
    }


# ─────────────────────────────────────────────
# INSIGHT 4: DEMAND vs COMPETITION QUADRANT
# ─────────────────────────────────────────────
def get_quadrant_data(products):
    """Classify products into 4 quadrants based on rating and reviews."""
    df = pd.DataFrame(products)
    df = df[df['rating'] > 0]
    if df.empty:
        return df

    median_reviews = df['reviews_count'].median()
    median_rating = df['rating'].median()

    def assign_quadrant(row):
        high_reviews = row['reviews_count'] >= median_reviews
        high_rating = row['rating'] >= median_rating
        if high_reviews and high_rating:
            return "🟡 Competitive"
        elif not high_reviews and high_rating:
            return "🟢 Opportunity"
        elif high_reviews and not high_rating:
            return "🔴 Saturated"
        else:
            return "🔴 Avoid"

    df['Quadrant'] = df.apply(assign_quadrant, axis=1)
    return df


# ─────────────────────────────────────────────
# INSIGHT 5: MARKET SATURATION SCORE
# ─────────────────────────────────────────────
def get_saturation_score(products):
    """Returns a market saturation score from 0-100."""
    avg_reviews = np.mean([p['reviews_count'] for p in products])
    # Normalize: < 200 = low saturation, > 2000 = high
    score = min(100, (avg_reviews / 2000) * 100)
    if score < 33:
        label = "🟢 Low — Great Opportunity"
    elif score < 66:
        label = "🟡 Medium — Competitive but winnable"
    else:
        label = "🔴 High — Very Saturated"
    return {"score": score, "label": label, "avg_reviews": avg_reviews}


# ─────────────────────────────────────────────
# INSIGHT 6 + BONUS: AI FINAL RECOMMENDATION
# ─────────────────────────────────────────────
def get_ai_recommendation(products, overview, gaps, saturation):
    """
    Generates the full strategic market report using AWS Bedrock.
    """
    # Build a rich data summary for the LLM
    top_products_text = "\n".join([
        f"  {i+1}. {p['title'][:60]} | Price: ₹{p['price']:,.0f} | Rating: {p['rating']} | Reviews: {p['reviews_count']} | Est. Revenue: ₹{p['Estimated Monthly Revenue (₹)']:,.0f}"
        for i, p in enumerate(sorted(products, key=lambda x: x['Estimated Monthly Revenue (₹)'], reverse=True)[:15])
    ])
    
    overvalued_text = "\n".join([f"  - {p['title'][:50]} (₹{p['price']:,.0f}, ⭐{p['rating']})" for p in gaps['overvalued']]) or "  None found"
    undervalued_text = "\n".join([f"  - {p['title'][:50]} (₹{p['price']:,.0f}, ⭐{p['rating']})" for p in gaps['undervalued']]) or "  None found"

    prompt = f"""
You are a world-class Amazon Market Intelligence Analyst and product launch strategist.
I have scraped real-time data from an Amazon Best Sellers page. Here is the full analysis:

═══════════════════════════════════════════
MARKET OVERVIEW
═══════════════════════════════════════════
- Total Products Analyzed: {overview['product_count']}
- Total Market Revenue (Monthly Est.): ₹{overview['total_revenue']:,.0f}
- Average Product Price: ₹{overview['avg_price']:,.0f}
- Average Rating: {overview['avg_rating']:.2f} / 5.0
- Average Review Count: {overview['avg_reviews']:,.0f}
- Market Saturation Score: {saturation['score']:.1f}/100 ({saturation['label']})

═══════════════════════════════════════════
TOP 15 PRODUCTS BY ESTIMATED REVENUE
═══════════════════════════════════════════
{top_products_text}

═══════════════════════════════════════════
PRICE-QUALITY GAP ANALYSIS
═══════════════════════════════════════════
OVERVALUED (High Price, Low Rating — Vulnerable to disruption):
{overvalued_text}

UNDERVALUED (Low Price, High Rating — Strong competitors):
{undervalued_text}

Median Price: ₹{gaps['avg_price']:,.0f}
Median Rating: {gaps['avg_rating']:.2f}

═══════════════════════════════════════════
YOUR TASK
═══════════════════════════════════════════
Generate a professional, actionable market intelligence report with the following sections.
Be specific, use the real data provided. Format in clean Markdown.

## 🏆 1. Who Is Winning This Market?
(Identify dominant players and WHY based on price, rating, and revenue share)

## 💰 2. Price Sensitivity Analysis
(Is this a budget-driven or premium market? Where is the sweet spot?)

## 🎯 3. Market Opportunity Gaps
(What specific gaps exist? Which overvalued players can be disrupted?)

## 🗺️ 4. Ideal Product Positioning
(Exact price range, minimum rating to compete, and differentiation strategy)

## 🚀 5. Launch Strategy Recommendation
(3-5 concrete, actionable steps to enter and WIN this market)

End with one bold, single-sentence "Market Verdict" summarizing the opportunity.
"""

    return call_gemini(prompt)


# Keep backward compatibility
def analyze_reviews_with_gemini(reviews_list):
    return call_gemini("\n".join(reviews_list))
