import streamlit as st
import pandas as pd
import time
from scraper import get_page_content, parse_best_sellers, parse_product_reviews
from analytics import estimate_revenue, analyze_reviews_with_bedrock

st.set_page_config(page_title="Product Opportunity AI", page_icon="📈", layout="wide")

# Custom CSS for better look
st.markdown("""
<style>
    .reportview-container {
        background: #f0f2f6;
    }
    .big-font {
        font-size:20px !important;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

st.sidebar.title("Navigation")
page = st.sidebar.radio("Go to", ["Market Size Estimator", "Review Analytics"])

if page == "Market Size Estimator":
    st.title("📈 Market Size Estimator")
    st.write("Paste the URL of an Amazon Best Sellers page to get the estimated monthly revenue of the whole market and the top 10 products.")
    
    url = st.text_input("Amazon Best Sellers URL:", placeholder="https://www.amazon.com/Best-Sellers-Electronics/zgbs/electronics/")
    
    if st.button("Estimate Market Size"):
        if url:
            with st.spinner("Fetching data from Amazon... (this might take a minute if using Scraper API)"):
                html = get_page_content(url)
                if html:
                    products = parse_best_sellers(html)
                    
                    if not products:
                        st.error("No products could be parsed. The page structure might have changed or CAPTCHA blocked the request.")
                    else:
                        st.success(f"Successfully scraped {len(products)} products!")
                        
                        # Calculate Revenues
                        total_market_revenue = 0
                        for p in products:
                            rev = estimate_revenue(p['price'], p['reviews_count'])
                            p['Estimated Monthly Revenue ($)'] = rev
                            total_market_revenue += rev
                            
                        st.markdown(f"### Total Estimated Monthly Revenue (Top {len(products)}): **${total_market_revenue:,.2f}**")
                        
                        df = pd.DataFrame(products)
                        # Reorder and format columns
                        df = df[['title', 'price', 'rating', 'reviews_count', 'Estimated Monthly Revenue ($)', 'url']]
                        df['price'] = df['price'].apply(lambda x: f"${x:,.2f}")
                        df['Estimated Monthly Revenue ($)'] = df['Estimated Monthly Revenue ($)'].apply(lambda x: f"${x:,.2f}")
                        
                        st.dataframe(df, use_container_width=True)
                        
                        st.subheader("Top Competitor Breakdown")
                        st.bar_chart(df.set_index('title')['Estimated Monthly Revenue ($)'].apply(lambda x: float(x.replace('$','').replace(',',''))))
                else:
                    st.error("Failed to fetch the URL. Please check the URL or your Scraper API key.")
        else:
            st.warning("Please enter a valid URL.")

elif page == "Review Analytics":
    st.title("🔍 Review Analytics")
    st.write("Scrape a listing's reviews and identify the customers' key purchase criteria using AWS Bedrock.")
    
    url = st.text_input("Amazon Product URL:", placeholder="https://www.amazon.com/dp/B08N5WRWNW")
    
    if st.button("Analyze Reviews"):
        if url:
            with st.spinner("Fetching product reviews..."):
                html = get_page_content(url)
                if html:
                    reviews = parse_product_reviews(html)
                    
                    if not reviews:
                        st.error("No reviews found. Amazon might be blocking the request or the URL is invalid.")
                    else:
                        st.success(f"Successfully scraped {len(reviews)} reviews!")
                        st.write("Sample review:", reviews[0][:100] + "...")
                        
                        st.markdown("---")
                        st.subheader("Key Purchase Criteria (Powered by AWS Bedrock Claude 3)")
                        
                        with st.spinner("Analyzing with AI..."):
                            criteria = analyze_reviews_with_bedrock(reviews)
                            st.write(criteria)
                else:
                    st.error("Failed to fetch the URL.")
        else:
            st.warning("Please enter a valid URL.")

st.sidebar.markdown("---")
st.sidebar.info("Make sure to configure your `.env` file with `SCRAPER_API_KEY` and AWS credentials.")
