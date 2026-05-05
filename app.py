import streamlit as st
import pandas as pd
import time
from scraper import get_page_content, parse_best_sellers, parse_product_reviews
from analytics import estimate_revenue, analyze_reviews_with_gemini

st.set_page_config(page_title="Product Opportunity AI", page_icon="📈", layout="wide")

st.markdown("""
<style>
    .reportview-container { background: #f0f2f6; }
    .big-font { font-size:20px !important; font-weight: bold; }
</style>
""", unsafe_allow_html=True)

st.title("📈 Product Opportunity AI — Market Size Estimator")
st.write("Paste the URL of an Amazon Best Sellers page to estimate the monthly revenue of the market and analyze competitor reviews.")

url = st.text_input("Amazon Best Sellers URL:", placeholder="https://www.amazon.in/gp/bestsellers/electronics/")

if st.button("Estimate Market Size"):
    if url:
        with st.spinner("Fetching data from Amazon... (this might take a minute)"):
            html, err = get_page_content(url)
            if html:
                products = parse_best_sellers(html)
                
                if not products:
                    st.error("No products could be parsed. The page structure might have changed or CAPTCHA blocked the request.")
                else:
                    st.session_state['products'] = products
            else:
                st.error(f"Failed to fetch the URL. Error: {err}")
    else:
        st.warning("Please enter a valid URL.")

# Display results if we have products in session state
if 'products' in st.session_state and st.session_state['products']:
    products = st.session_state['products']
    
    st.success(f"Successfully scraped {len(products)} products!")
    
    # Calculate Revenues
    total_market_revenue = 0
    for p in products:
        rev = estimate_revenue(p['price'], p['reviews_count'])
        p['Estimated Monthly Revenue (₹)'] = rev
        total_market_revenue += rev
    
    # Big metrics at the top
    revenue_in_millions = total_market_revenue / 1_000_000
    col1, col2 = st.columns(2)
    col1.metric("Total Market Size (Monthly)", f"₹{revenue_in_millions:.2f}M")
    col2.metric("Total Products Scraped", len(products))
    
    st.markdown("---")
    
    # Data table
    df = pd.DataFrame(products)
    df = df[['title', 'price', 'rating', 'reviews_count', 'Estimated Monthly Revenue (₹)', 'url']]
    df['price'] = df['price'].apply(lambda x: f"₹{x:,.2f}")
    df['Estimated Monthly Revenue (₹)'] = df['Estimated Monthly Revenue (₹)'].apply(lambda x: f"₹{x:,.2f}")
    
    st.subheader("📊 Top Products")
    st.dataframe(df, use_container_width=True)
    
    # Bar chart
    st.subheader("Top Competitor Breakdown")
    chart_df = df.set_index('title')['Estimated Monthly Revenue (₹)'].apply(lambda x: float(x.replace('₹','').replace(',','')))
    st.bar_chart(chart_df)
    
    # --- Review Analytics Section ---
    st.markdown("---")
    st.subheader("🔍 Review Analytics — Analyze Any Product Above")
    
    product_titles = [p['title'] for p in products]
    selected_product = st.selectbox("Select a product to analyze reviews:", product_titles)
    
    if st.button("Analyze Reviews for Selected Product"):
        selected = next((p for p in products if p['title'] == selected_product), None)
        
        if selected:
            with st.spinner(f"Fetching reviews for: {selected['title'][:60]}..."):
                product_url = selected.get('url', '')
                if not product_url:
                    st.error("No URL available for this product.")
                    st.stop()
                
                html, err = get_page_content(product_url, is_review_request=True)
                if html:
                    reviews = parse_product_reviews(html)
                else:
                    reviews = []
                    st.error(f"Failed to fetch reviews. {err}")
                
                if reviews:
                    st.success(f"Successfully loaded {len(reviews)} reviews!")
                    st.write("**Sample review:**", reviews[0][:150] + "...")
                    
                    st.markdown("---")
                    st.subheader("🧠 Key Purchase Criteria (Powered by AWS Bedrock)")
                    
                    with st.spinner("Analyzing reviews with AI... This may take a moment."):
                        criteria = analyze_reviews_with_gemini(reviews)
                        st.markdown(criteria)
                else:
                    st.warning("No reviews found. Amazon might be blocking the request or the product has no reviews.")

