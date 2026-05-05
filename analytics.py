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
# INSIGHT 3: MARKET GAPS (PRICE vs REVENUE)
# ─────────────────────────────────────────────
def get_price_rating_gaps(products):
    """Identify Overpriced Strugglers and Volume Kings based on Price and Revenue."""
    df = pd.DataFrame(products)
    if df.empty:
        return {"overvalued": [], "undervalued": [], "avg_price": 0, "avg_rating": 0}
    
    avg_price = df['price'].median()
    avg_rev = df['Estimated Monthly Revenue (₹)'].median()

    # Overvalued (Struggling Premium): High price, but below average revenue
    overvalued = df[
        (df['price'] > avg_price) & (df['Estimated Monthly Revenue (₹)'] < avg_rev)
    ].sort_values('price', ascending=False).to_dict('records')
    
    # Undervalued (Volume Kings): Low price, but above average revenue
    undervalued = df[
        (df['price'] <= avg_price) & (df['Estimated Monthly Revenue (₹)'] > avg_rev)
    ].sort_values('Estimated Monthly Revenue (₹)', ascending=False).to_dict('records')
    
    # Fallback if empty
    if not overvalued:
        overvalued = df.sort_values(['price'], ascending=False).head(3).to_dict('records')
    if not undervalued:
        undervalued = df.sort_values(['Estimated Monthly Revenue (₹)'], ascending=False).head(3).to_dict('records')
    
    return {
        "overvalued": overvalued[:5],
        "undervalued": undervalued[:5],
        "avg_price": avg_price,
        "avg_rating": df['rating'].median()
    }


# ─────────────────────────────────────────────
# INSIGHT 4: DEMAND vs PRICE QUADRANT
# ─────────────────────────────────────────────
def get_quadrant_data(products):
    """Classify products into 4 quadrants based on Price and Revenue."""
    df = pd.DataFrame(products)
    if df.empty:
        return df

    median_price = df['price'].median()
    median_rev = df['Estimated Monthly Revenue (₹)'].median()

    def assign_quadrant(row):
        high_price = row['price'] >= median_price
        high_rev = row['Estimated Monthly Revenue (₹)'] >= median_rev
        
        if high_price and high_rev:
            return "💎 Premium Winners"
        elif not high_price and high_rev:
            return "👑 Volume Kings"
        elif high_price and not high_rev:
            return "⚠️ Overpriced Strugglers"
        else:
            return "📉 Bargain Bin"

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
    Generates the full strategic market report using Google Gemini.
    """
    # Build a rich data summary for the LLM
    top_products_text = "\n".join([
        f"  {i+1}. {p['title'][:60]} | Price: ₹{p['price']:,.0f} | Rating: {p['rating']} | Reviews: {p['reviews_count']} | Est. Revenue: ₹{p['Estimated Monthly Revenue (₹)']:,.0f}"
        for i, p in enumerate(sorted(products, key=lambda x: x['Estimated Monthly Revenue (₹)'], reverse=True)[:15])
    ])
    
    overvalued_text = "\n".join([f"  - {p['title'][:50]} (₹{p['price']:,.0f}, ⭐{p['rating']})" for p in gaps['overvalued']]) or "  None found"
    undervalued_text = "\n".join([f"  - {p['title'][:50]} (₹{p['price']:,.0f}, ⭐{p['rating']})" for p in gaps['undervalued']]) or "  None found"

    prompt = f"""
    ═══════════════════════════════════════════
    MARKET DATA SUMMARY
    ═══════════════════════════════════════════
    - Category Overview: {overview['product_count']} Products
    - Total Market Revenue: ₹{overview['total_revenue']:,.0f}
    - Average Price: ₹{overview['avg_price']:,.0f}
    - Average Rating: {overview['avg_rating']:.2f}
    - Market Saturation Score: {saturation['score']:.1f}/100

    TOP PERFORMANCE DATA:
    {top_products_text}

    INEFFICIENCY DATA:
    - Overvalued (Struggling Premium): {overvalued_text}
    - Undervalued (Volume Kings): {undervalued_text}
    - Median Price: ₹{gaps['avg_price']:,.0f}
    - Median Rating: {gaps['avg_rating']:.2f}

    ═══════════════════════════════════════════
    YOUR TASK: STRUCTURED DECISION REPORT
    ═══════════════════════════════════════════
    Convert the provided market analysis into a highly structured business report.
    A founder must be able to read it in 30-60 seconds and decide what to do.

    CRITICAL INSTRUCTION: You MUST include a blank line before and after EVERY table, otherwise the markdown parser will break.

    Use EXACTLY this format, with tables, emojis, and clear insights:

    📊 MARKET INTELLIGENCE REPORT
    🧾 Category: [Infer from data]
    📅 Snapshot: Current Best Sellers

    1. 📌 Market Summary

    | Metric | Value |
    | :--- | :--- |
    | Estimated Market Revenue | ₹{overview['total_revenue']:,.0f} |
    | Avg Price | ₹{overview['avg_price']:,.0f} |
    | Median Price | ₹{gaps['avg_price']:,.0f} |
    | Avg Rating | {overview['avg_rating']:.2f} |
    | Saturation Level | {saturation['label']} |

    👉 Insight: [One sentence insight on market competitiveness and demand]

    2. 🏆 Market Leaders

    | Brand / Product | Revenue | Strategy |
    | :--- | :--- | :--- |
    | [Name 1] | [Revenue] | [Strategy] |
    | [Name 2] | [Revenue] | [Strategy] |
    | [Name 3] | [Revenue] | [Strategy] |

    👉 Insight: [One sentence on what dominates the market]

    3. 💰 Pricing Intelligence

    | Segment | Range | Behavior |
    | :--- | :--- | :--- |
    | Budget | [Range] | [Behavior] |
    | Premium | [Range] | [Behavior] |

    👉 Insight: [One sentence mapping volume vs revenue to price]

    4. ⚠️ Market Inefficiencies (THIS IS GOLD)
    Overvalued Products (High price, poor performance)
    - [List 1-2 products]

    👉 Opportunity: [How to disrupt]

    Undervalued Products (Low price, high volume/rating)
    - [List 1-2 products]

    👉 Opportunity: [How to dominate]

    5. 🧠 Opportunity Zones
    🟢 High-Potential Opportunities
    - [Idea 1 based on gaps]
    - [Idea 2 based on gaps]

    👉 Insight: [One sentence on what the market lacks]

    6. 🎯 Ideal Product Strategy

    | Parameter | Recommendation |
    | :--- | :--- |
    | Price | [Range] |
    | Target Rating | [Score] |
    | Strategy | [Core focus] |

    👉 Insight: [One sentence on the winning formula]

    7. 🚀 Launch Strategy
    Step-by-step:
    1. [Step 1]
    2. [Step 2]
    3. [Step 3]
    4. [Step 4]

    8. 🧾 FINAL VERDICT (MOST IMPORTANT)
    [1-2 bold sentences summarizing the market efficiency/inefficiency]

    👉 Best Entry Strategy:
    - [Bullet 1]
    - [Bullet 2]
    - [Bullet 3]

    🔥 Why This Works: [One powerful closing sentence]
    """

    return call_gemini(prompt)


# Keep backward compatibility
def analyze_reviews_with_gemini(reviews_list):
    return call_gemini("\n".join(reviews_list))
