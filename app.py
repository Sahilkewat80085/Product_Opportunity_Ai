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
        margin-bottom: 0.5rem;
    }
    .hero-sub {
        font-size: 1.1rem;
        opacity: 0.8;
        margin-bottom: 2rem;
    }

    /* Section Headers */
    .section-header {
        font-size: 1.5rem;
        font-weight: 600;
        border-left: 4px solid #2563EB;
        padding-left: 1rem;
        margin: 2.5rem 0 1.5rem 0;
        letter-spacing: -0.02em;
    }

    /* Insight Boxes (Light bg, Dark text) */
    .insight-box {
        background-color: #ffffff !important;
        border: 1px solid #e2e8f0 !important;
        border-radius: 8px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        color: #1a1a2e !important;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    }
    .insight-box b, .insight-box strong {
        color: #2563EB !important;
    }

    /* Verdict Box (Dark bg, White text) */
    .verdict-box {
        background: #0f172a !important;
        border-radius: 12px;
        padding: 2.5rem;
        color: #f8fafc !important;
        text-align: left;
        line-height: 1.7;
        box-shadow: 0 10px 15px -3px rgba(0,0,0,0.1);
        border: 1px solid #1e293b;
    }
    .verdict-box h1, .verdict-box h2, .verdict-box h3, .verdict-box h4 {
        color: #60A5FA !important;
        margin-top: 1.5rem;
    }
    .verdict-box p, .verdict-box li {
        color: #e2e8f0 !important;
    }

    /* Buttons */
    .stButton > button {
        background: #2563EB !important;
        color: white !important;
        border: none !important;
        border-radius: 6px !important;
        padding: 0.5rem 1.5rem !important;
        font-weight: 500 !important;
        transition: all 0.2s ease;
    }
    .stButton > button:hover {
        background: #1D4ED8 !important;
    }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────
# HERO SECTION
# ─────────────────────────────────────────────
st.markdown('<div class="hero-title">Market Intelligence Dashboard</div>', unsafe_allow_html=True)
st.markdown('<div class="hero-sub">Automated quantitative extraction and strategic analysis of Amazon category datasets.</div>', unsafe_allow_html=True)

col_input, col_btn = st.columns([5, 1])
with col_input:
    url = st.text_input("", placeholder="Enter Amazon Category or Best Sellers URL...", label_visibility="collapsed")
with col_btn:
    st.write("")
    analyze_btn = st.button("Run Analysis", use_container_width=True)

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
    st.markdown('<div class="section-header">Executive Summary</div>', unsafe_allow_html=True)

    c1, c2, c3, c4, c5 = st.columns(5)
    rev_m = overview['total_revenue'] / 1_000_000
    c1.metric("Total Market (Monthly)", f"₹{rev_m:.2f}M")
    c2.metric("Products Analyzed", overview['product_count'])
    c3.metric("Avg. Price", f"₹{overview['avg_price']:,.0f}")
    c4.metric("Avg. Rating", f"{overview['avg_rating']:.2f} / 5.0")
    c5.metric("Saturation Score", f"{saturation['score']:.0f}/100")

    st.markdown(f"**Market Saturation:** {saturation['label']}")

    # ── SECTION 2: COMPETITIVE LANDSCAPE ────────────────────────────────
    st.markdown('<div class="section-header">Competitive Landscape</div>', unsafe_allow_html=True)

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
            color_continuous_scale='Blues',
            template='plotly_white',
            labels={'short_title': '', 'Estimated Monthly Revenue (₹)': 'Est. Monthly Revenue (₹)'},
            title="Top 15 Competitors by Estimated Revenue"
        )
        fig.update_layout(
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            yaxis={'categoryorder': 'total ascending'},
            font=dict(color="white"),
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
            marker=dict(colors=['#1E3A8A', '#2563EB', '#60A5FA', '#CBD5E1']),
        )])
        fig_pie.update_layout(
            template='plotly_white',
            title=f"Revenue Concentration ({concentration['top3_share']:.1f}% Top 3)",
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            font=dict(color="white"),
            height=350,
            legend=dict(font=dict(color="white"))
        )
        st.plotly_chart(fig_pie, use_container_width=True)

        st.markdown(f"""
        <div class="insight-box">
        <b>Market Concentration Analysis</b><br>
        The top 3 products control <b>{concentration['top3_share']:.1f}%</b> of estimated revenue.
        {'This indicates a consolidated, winner-takes-most market structure.' if concentration['top3_share'] > 50 else 'Revenue is relatively spread, indicating room for new entrants.'}
        </div>
        """, unsafe_allow_html=True)

    # ── SECTION 3: OPPORTUNITY INSIGHTS ─────────────────────────────────
    st.markdown('<div class="section-header">Strategic Opportunity Mapping</div>', unsafe_allow_html=True)

    col_a, col_b = st.columns(2)

    with col_a:
        # Price vs Revenue scatter
        st.subheader("Demand vs. Price Map")
        df_all = pd.DataFrame(products)
        df_all['short_title'] = df_all['title'].str[:30] + '...'
        df_all['rev_size'] = df_all['Estimated Monthly Revenue (₹)'].clip(lower=1000)

        fig_scatter = px.scatter(
            df_all, x='price', y='Estimated Monthly Revenue (₹)',
            size='rev_size', color='Estimated Monthly Revenue (₹)',
            hover_name='short_title',
            color_continuous_scale='Blues',
            template='plotly_white',
            labels={'price': 'Price (₹)', 'Estimated Monthly Revenue (₹)': 'Revenue (₹)', 'rev_size': 'Volume'}
        )
        # Add quadrant lines
        fig_scatter.add_hline(y=df_all['Estimated Monthly Revenue (₹)'].median(), line_dash='dash', line_color='gray', opacity=0.5)
        fig_scatter.add_vline(x=df_all['price'].median(), line_dash='dash', line_color='gray', opacity=0.5)
        fig_scatter.update_layout(
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            font=dict(color="white"),
            coloraxis_showscale=False,
            height=380
        )
        st.plotly_chart(fig_scatter, use_container_width=True)


    with col_b:
        # Demand vs Price Quadrant table in a white box
        if not quadrant_df.empty:
            # Group and also collect titles for tooltips
            quad_summary = quadrant_df.groupby('Quadrant').agg({
                'title': [('Products', 'count'), ('ProductList', lambda x: "\n".join([f"• {t[:50]}..." for t in x[:10]]))],
                'Estimated Monthly Revenue (₹)': [('Avg_Revenue', 'mean')],
                'price': [('Avg_Price', 'mean')]
            })
            quad_summary.columns = quad_summary.columns.get_level_values(1)
            quad_summary = quad_summary.reset_index()

            # Construct the entire HTML string in one go
            full_html = '<div class="insight-box"><b>Demand vs. Price Quadrant</b>'
            full_html += '<table style="width:100%; border-collapse: collapse; margin-top: 10px; color: #1a1a2e; border: 1px solid #ddd;">'
            full_html += '<tr style="background-color: #f8f9fa;">'
            full_html += '<th style="padding: 8px; border: 1px solid #ddd; text-align: left;">Quadrant</th>'
            full_html += '<th style="padding: 8px; border: 1px solid #ddd; text-align: left;">Count</th>'
            full_html += '<th style="padding: 8px; border: 1px solid #ddd; text-align: left;">Avg Rev</th></tr>'
            
            for _, row in quad_summary.iterrows():
                full_html += '<tr>'
                full_html += f'<td style="padding: 8px; font-weight: 500; border: 1px solid #ddd;">{row["Quadrant"]}</td>'
                full_html += f'<td style="padding: 8px; cursor: help; color: #2563EB; font-weight: bold; border: 1px solid #ddd;" title="Top Products:\n{row["ProductList"]}">{row["Products"]}</td>'
                full_html += f'<td style="padding: 8px; border: 1px solid #ddd;">₹{row["Avg_Revenue"]:,.0f}</td></tr>'
            
            full_html += '</table>'
            full_html += '<div style="margin-top: 15px; font-size: 0.85rem; border-top: 1px solid #eee; padding-top: 10px; color: #1a1a2e;">'
            full_html += '<b>Quadrant Definitions:</b><br>'
            full_html += '• <b>Premium Winners</b>: High price, high demand.<br>'
            full_html += '• <b>Volume Kings</b>: Low price, high sales volume.<br>'
            full_html += '• <b>Overpriced Strugglers</b>: High price, low demand.<br>'
            full_html += '• <b>Bargain Bin</b>: Low price, low demand.</div>'
            full_html += '</div>'
            
            st.markdown(full_html, unsafe_allow_html=True)

    # Price vs Rating gap cards
    col_ov, col_uv = st.columns(2)
    with col_ov:
        st.markdown("""<div class="insight-box">
        <b>Overvalued Segment Analysis</b><br>
        <small>High price, lower than average rating. Potential disruption opportunities.</small><br><br>""" +
        "".join([f"• {p['title'][:50]}... (₹{p['price']:,.0f}, ⭐{p['rating']})<br>" for p in gaps['overvalued']] or ["• Insufficient data"]) +
        "</div>", unsafe_allow_html=True)
    with col_uv:
        st.markdown("""<div class="insight-box">
        <b>Undervalued Segment Analysis</b><br>
        <small>Low price, higher than average rating. Strong competitive threats.</small><br><br>""" +
        "".join([f"• {p['title'][:50]}... (₹{p['price']:,.0f}, ⭐{p['rating']})<br>" for p in gaps['undervalued']] or ["• Insufficient data"]) +
        "</div>", unsafe_allow_html=True)

    # ── SECTION 4: AI RECOMMENDATION ────────────────────────────────────
    st.markdown('<div class="section-header">Automated Strategy Analysis</div>', unsafe_allow_html=True)

    st.info("Execute automated market analysis using Google Gemini 2.5 Flash infrastructure.")

    if st.button("Generate Strategy Report"):
        with st.spinner("Compiling structural market analysis..."):
            report = get_ai_recommendation(products, overview, gaps, saturation)
            st.session_state['ai_report'] = report

    if 'ai_report' in st.session_state:
        st.markdown("---")
        st.markdown("### Strategic Analysis Output")
        st.markdown(st.session_state['ai_report'])
        st.markdown("---")

    # ── FULL DATA TABLE ──────────────────────────────────────────────────
    with st.expander("Full Dataset Export"):
        df_full = pd.DataFrame(products)[['title', 'price', 'rating', 'reviews_count', 'Estimated Monthly Revenue (₹)']].copy()
        df_full['price'] = df_full['price'].apply(lambda x: f"₹{x:,.0f}")
        df_full['Estimated Monthly Revenue (₹)'] = df_full['Estimated Monthly Revenue (₹)'].apply(lambda x: f"₹{x:,.0f}")
        st.dataframe(df_full, use_container_width=True, hide_index=True)
