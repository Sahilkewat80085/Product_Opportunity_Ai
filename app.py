import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np

from scraper import get_page_content, parse_best_sellers
from analytics import (
    estimate_revenue,
    normalize_products,
    get_market_overview,
    get_market_concentration,
    get_price_rating_gaps,
    get_quadrant_data,
    get_saturation_score,
    get_ai_recommendation
)

# ─────────────────────────────────────────────
# PAGE CONFIG & STYLING
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="Amazon Market Intelligence Engine",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
    /* Force high contrast for readability */
    /* Removed global text color so Streamlit dark mode works properly */
    
    [data-testid="stSidebar"] { display: none; }
    
    .hero-title {
        font-size: 2.8rem;
        font-weight: 800;
        color: #FF6B35 !important;
        margin-bottom: 0.5rem;
    }
    .hero-sub {
        font-size: 1.1rem;
        color: #555 !important;
        margin-bottom: 2rem;
    }

    /* Section Headers */
    .section-header {
        font-size: 1.5rem;
        font-weight: 700;
        color: #1a1a2e !important;
        border-left: 5px solid #FF6B35;
        padding-left: 1rem;
        margin: 2.5rem 0 1.5rem 0;
    }

    /* Insight Boxes (Light bg, Dark text) */
    .insight-box {
        background-color: #ffffff !important;
        border: 1px solid #e2e8f0 !important;
        border-radius: 12px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        color: #1a1a2e !important;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
    }
    .insight-box b, .insight-box strong {
        color: #FF6B35 !important;
    }

    /* Verdict Box (Dark bg, White text) */
    .verdict-box {
        background: #1a1a2e !important;
        border-radius: 16px;
        padding: 2.5rem;
        color: #ffffff !important;
        text-align: left;
        line-height: 1.7;
        box-shadow: 0 10px 15px -3px rgba(0,0,0,0.1);
    }
    .verdict-box h1, .verdict-box h2, .verdict-box h3, .verdict-box h4 {
        color: #FF6B35 !important;
        margin-top: 1.5rem;
    }
    .verdict-box p, .verdict-box li {
        color: #ffffff !important;
    }

    /* Buttons */
    .stButton > button {
        background: #FF6B35 !important;
        color: white !important;
        border: none !important;
        border-radius: 8px !important;
        padding: 0.5rem 1.5rem !important;
        font-weight: 600 !important;
    }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────
# HERO SECTION
# ─────────────────────────────────────────────
st.markdown('<div class="hero-title">🎯 Amazon Market Intelligence Engine</div>', unsafe_allow_html=True)
st.markdown('<div class="hero-sub">Transform raw product data into actionable market strategy — powered by AWS Bedrock</div>', unsafe_allow_html=True)

col_input, col_btn = st.columns([5, 1])
with col_input:
    url = st.text_input("", placeholder="Paste Amazon Best Sellers / Category URL here...", label_visibility="collapsed")
with col_btn:
    st.write("")
    analyze_btn = st.button("🔍 Analyze", use_container_width=True)

if analyze_btn:
    if not url:
        st.warning("Please enter a URL to analyze.")
    else:
        with st.spinner("⏳ Scraping Amazon Best Sellers... this may take 20-30 seconds."):
            html, err = get_page_content(url)
            if not html:
                st.error(f"Failed to fetch URL. Error: {err}")
            else:
                products = parse_best_sellers(html)
                if not products:
                    st.error("No products could be parsed. The URL might be invalid or the page structure changed.")
                else:
                    # Normalize all numeric fields to proper floats
                    products = normalize_products(products)
                    for p in products:
                        p['Estimated Monthly Revenue (₹)'] = estimate_revenue(p['price'], p['reviews_count'])
                    st.session_state['products'] = products
                    st.success(f"✅ Successfully scraped {len(products)} products!")

# ─────────────────────────────────────────────
# RESULTS
# ─────────────────────────────────────────────
if 'products' in st.session_state:
    products = st.session_state['products']

    overview     = get_market_overview(products)
    concentration = get_market_concentration(products)
    gaps         = get_price_rating_gaps(products)
    saturation   = get_saturation_score(products)
    quadrant_df  = get_quadrant_data(products)

    # ── SECTION 1: MARKET OVERVIEW ──────────────────────────────────────
    st.markdown('<div class="section-header">📊 Section 1 — Market Overview</div>', unsafe_allow_html=True)

    c1, c2, c3, c4, c5 = st.columns(5)
    rev_m = overview['total_revenue'] / 1_000_000
    c1.metric("Total Market (Monthly)", f"₹{rev_m:.2f}M")
    c2.metric("Products Analyzed", overview['product_count'])
    c3.metric("Avg. Price", f"₹{overview['avg_price']:,.0f}")
    c4.metric("Avg. Rating", f"{overview['avg_rating']:.2f} ⭐")
    c5.metric("Saturation Score", f"{saturation['score']:.0f}/100")

    st.markdown(f"**Market Saturation:** {saturation['label']}")

    # ── SECTION 2: COMPETITIVE LANDSCAPE ────────────────────────────────
    st.markdown('<div class="section-header">🏆 Section 2 — Competitive Landscape</div>', unsafe_allow_html=True)

    col_left, col_right = st.columns([1.2, 1])

    with col_left:
        # Revenue breakdown bar chart
        df_sorted = pd.DataFrame(products).sort_values('Estimated Monthly Revenue (₹)', ascending=False).head(15)
        df_sorted['short_title'] = df_sorted['title'].str[:35] + '...'
        fig = px.bar(
            df_sorted,
            x='Estimated Monthly Revenue (₹)',
            y='short_title',
            orientation='h',
            color='Estimated Monthly Revenue (₹)',
            color_continuous_scale='Oranges',
            template='plotly_white',
            labels={'short_title': '', 'Estimated Monthly Revenue (₹)': 'Est. Monthly Revenue (₹)'},
            title="Top 15 — Estimated Monthly Revenue"
        )
        fig.update_layout(
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            yaxis={'categoryorder': 'total ascending'},
            font=dict(color="#1a1a2e"),
            showlegend=False,
            coloraxis_showscale=False,
            height=450
        )
        st.plotly_chart(fig, use_container_width=True)

    with col_right:
        # Top 3 market share
        top3 = concentration['top_players'][:3]
        others_rev = overview['total_revenue'] - sum(p['Estimated Monthly Revenue (₹)'] for p in top3)
        labels = [p['title'][:25] + '...' for p in top3] + ['All Others']
        values = [p['Estimated Monthly Revenue (₹)'] for p in top3] + [max(others_rev, 0)]
        fig_pie = go.Figure(data=[go.Pie(
            labels=labels, values=values,
            hole=0.5,
            marker=dict(colors=['#FF6B35', '#e85d04', '#c44b03', '#94a3b8']),
        )])
        fig_pie.update_layout(
            template='plotly_white',
            title=f"Revenue Share — Top 3 hold {concentration['top3_share']:.1f}%",
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            font=dict(color="#1a1a2e"),
            height=350,
            legend=dict(font=dict(size=10, color="#1a1a2e"))
        )
        st.plotly_chart(fig_pie, use_container_width=True)

        st.markdown(f"""
        <div class="insight-box">
        <b>🏆 Market Concentration</b><br>
        The top 3 products control <b>{concentration['top3_share']:.1f}%</b> of estimated revenue.
        {'This is a <b>winner-takes-most</b> market.' if concentration['top3_share'] > 50 else 'Revenue is <b>relatively spread</b> — room for new entrants.'}
        </div>
        """, unsafe_allow_html=True)

    # ── SECTION 3: OPPORTUNITY INSIGHTS ─────────────────────────────────
    st.markdown('<div class="section-header">🎯 Section 3 — Opportunity Insights</div>', unsafe_allow_html=True)

    col_a, col_b = st.columns(2)

    with col_a:
        # Price vs Rating scatter
        df_all = pd.DataFrame(products)
        df_all = df_all[df_all['rating'] > 0]
        df_all['short_title'] = df_all['title'].str[:30] + '...'
        df_all['rev_size'] = df_all['Estimated Monthly Revenue (₹)'].clip(lower=1000)

        fig_scatter = px.scatter(
            df_all, x='price', y='rating',
            size='rev_size', color='Estimated Monthly Revenue (₹)',
            hover_name='short_title',
            color_continuous_scale='Oranges',
            template='plotly_white',
            labels={'price': 'Price (₹)', 'rating': 'Rating (⭐)', 'rev_size': 'Revenue'},
            title='💡 Price vs Rating Gap Map (bubble = revenue)'
        )
        # Add quadrant lines
        fig_scatter.add_hline(y=df_all['rating'].median(), line_dash='dash', line_color='gray', opacity=0.5)
        fig_scatter.add_vline(x=df_all['price'].median(), line_dash='dash', line_color='gray', opacity=0.5)
        fig_scatter.update_layout(
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            font=dict(color="#1a1a2e"),
            coloraxis_showscale=False,
            height=380
        )
        st.plotly_chart(fig_scatter, use_container_width=True)


    with col_b:
        # Demand vs Competition Quadrant table
        st.subheader("🗺️ Demand vs Competition Quadrant")
        if not quadrant_df.empty:
            quad_summary = quadrant_df.groupby('Quadrant').agg(
                Products=('title', 'count'),
                Avg_Revenue=('Estimated Monthly Revenue (₹)', 'mean'),
                Avg_Rating=('rating', 'mean')
            ).reset_index()
            quad_summary['Avg_Revenue'] = quad_summary['Avg_Revenue'].apply(lambda x: f"₹{x:,.0f}")
            quad_summary['Avg_Rating'] = quad_summary['Avg_Rating'].round(2)
            st.dataframe(quad_summary, use_container_width=True, hide_index=True)

            st.markdown("""
            <div class="insight-box">
            <b>Legend:</b><br>
            🟢 <b>Opportunity</b> — High rating, low reviews. Enter here.<br>
            🟡 <b>Competitive</b> — Popular & well-rated. Hard to enter cheap.<br>
            🔴 <b>Saturated</b> — High reviews, poor quality. Avoid or massively differentiate.<br>
            🔴 <b>Avoid</b> — Low demand, poor quality.
            </div>
            """, unsafe_allow_html=True)

    # Price vs Rating gap cards
    col_ov, col_uv = st.columns(2)
    with col_ov:
        st.markdown("""<div class="insight-box">
        <b>⚠️ Overvalued Products</b> — High price, Low rating<br>
        <small>These are <b>disruption opportunities</b> — customers are paying more and getting less.</small><br><br>""" +
        "".join([f"• {p['title'][:50]}... (₹{p['price']:,.0f}, ⭐{p['rating']})<br>" for p in gaps['overvalued']] or ["• None found"]) +
        "</div>", unsafe_allow_html=True)
    with col_uv:
        st.markdown("""<div class="insight-box">
        <b>💎 Undervalued Products</b> — Low price, High rating<br>
        <small>These are <b>strong competitors</b> — they win on value. Study them.</small><br><br>""" +
        "".join([f"• {p['title'][:50]}... (₹{p['price']:,.0f}, ⭐{p['rating']})<br>" for p in gaps['undervalued']] or ["• None found"]) +
        "</div>", unsafe_allow_html=True)

    # ── SECTION 4: AI RECOMMENDATION ────────────────────────────────────
    st.markdown('<div class="section-header">🧠 Section 4 — AI Strategic Recommendation</div>', unsafe_allow_html=True)

    st.info("Click below to generate your personalized Market Intelligence Report powered by **AWS Bedrock (Claude 3 Haiku)**.")

    if st.button("🚀 Generate Market Intelligence Report"):
        with st.spinner("🤖 AWS Bedrock is analyzing market patterns and generating your report..."):
            report = get_ai_recommendation(products, overview, gaps, saturation)
            st.session_state['ai_report'] = report

    if 'ai_report' in st.session_state:
        st.markdown("---")
        st.markdown("### 🤖 Market Intelligence Report")
        st.markdown(st.session_state['ai_report'])
        st.markdown("---")

    # ── FULL DATA TABLE ──────────────────────────────────────────────────
    with st.expander("📋 Full Raw Product Data"):
        df_full = pd.DataFrame(products)[['title', 'price', 'rating', 'reviews_count', 'Estimated Monthly Revenue (₹)']].copy()
        df_full['price'] = df_full['price'].apply(lambda x: f"₹{x:,.0f}")
        df_full['Estimated Monthly Revenue (₹)'] = df_full['Estimated Monthly Revenue (₹)'].apply(lambda x: f"₹{x:,.0f}")
        st.dataframe(df_full, use_container_width=True, hide_index=True)
