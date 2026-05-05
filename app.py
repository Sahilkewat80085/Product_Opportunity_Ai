import streamlit as st
import pandas as pd
import time
from scraper import get_page_content, parse_best_sellers
from analytics import estimate_revenue, analyze_market_data

st.set_page_config(page_title="Product Opportunity AI", page_icon="📈", layout="wide", initial_sidebar_state="collapsed")

st.markdown("""
<style>
    [data-testid="stSidebar"] { display: none; }
    .reportview-container { background: #f0f2f6; }
    .main-header { font-size: 32px; font-weight: bold; color: #1E3A8A; margin-bottom: 20px; }
    .insight-card { background-color: #ffffff; padding: 20px; border-radius: 10px; border-left: 5px solid #1E3A8A; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }
</style>
""", unsafe_allow_html=True)


st.markdown('<div class="main-header">📈 Product Opportunity AI — Expert Market Analysis</div>', unsafe_allow_html=True)
st.write("Analyze Amazon Best Sellers categories and get AI-powered strategic insights using AWS Bedrock.")

url = st.text_input("Amazon Best Sellers URL:", placeholder="https://www.amazon.in/gp/bestsellers/electronics/")

if st.button("Analyze Market"):
    if url:
        with st.spinner("Scraping market data..."):
            html, err = get_page_content(url)
            if html:
                products = parse_best_sellers(html)
                
                if not products:
                    st.error("No products could be parsed. Check the URL or ScraperAPI credits.")
                else:
                    # Calculate Revenues
                    total_market_revenue = 0
                    for p in products:
                        rev = estimate_revenue(p['price'], p['reviews_count'])
                        p['Estimated Monthly Revenue (₹)'] = rev
                        total_market_revenue += rev
                    
                    st.session_state['products'] = products
                    st.session_state['total_revenue'] = total_market_revenue
            else:
                st.error(f"Failed to fetch. Error: {err}")
    else:
        st.warning("Please enter a valid URL.")

# Display results if available
if 'products' in st.session_state:
    products = st.session_state['products']
    total_rev = st.session_state['total_revenue']
    
    # Header Metrics
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Market Size (Monthly)", f"₹{total_rev/1_000_000:.2f}M")
    col2.metric("Total Competitors", len(products))
    col3.metric("Avg. Product Revenue", f"₹{(total_rev/len(products))/1_000:.1f}K")
    
    st.markdown("---")
    
    # Main Table
    st.subheader("📊 Competitor Data")
    df = pd.DataFrame(products)
    df_display = df[['title', 'price', 'rating', 'reviews_count', 'Estimated Monthly Revenue (₹)']].copy()
    df_display['price'] = df_display['price'].apply(lambda x: f"₹{x:,.0f}")
    df_display['Estimated Monthly Revenue (₹)'] = df_display['Estimated Monthly Revenue (₹)'].apply(lambda x: f"₹{x:,.0f}")
    st.dataframe(df_display, use_container_width=True)
    
    # Strategic Insights Section
    st.markdown("---")
    st.subheader("🧠 Strategic AI Insights (Powered by AWS Bedrock)")
    
    if st.button("Generate Market Opportunity Report"):
        with st.spinner("AI is analyzing market trends and gaps..."):
            insights = analyze_market_data(products)
            st.markdown(f'<div class="insight-card">{insights}</div>', unsafe_allow_html=True)
            
    st.subheader("Revenue Breakdown")
    chart_df = df.set_index('title')['Estimated Monthly Revenue (₹)']
    st.bar_chart(chart_df)

