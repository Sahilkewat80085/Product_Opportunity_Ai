# 🎯 Product Opportunity AI (Amazon Market Intelligence Engine)

![Python](https://img.shields.io/badge/Python-3.8%2B-blue)
![Streamlit](https://img.shields.io/badge/Streamlit-App-FF4B4B)
![Plotly](https://img.shields.io/badge/Plotly-Interactive-3F4F75)
![Gemini](https://img.shields.io/badge/AI-Gemini%202.5%20Flash-8E75B2)

**Product Opportunity AI** is a powerful, automated market intelligence dashboard designed to give e-commerce entrepreneurs, Amazon sellers, and data analysts an unfair advantage. By simply pasting an Amazon Category or Best Sellers URL, you can instantly extract, visualize, and analyze market data to uncover hidden product opportunities.

## ✨ Features

- **🚀 One-Click Market Extraction**: Scrape Amazon Best Sellers pages in seconds to gather pricing, ratings, and review volumes.
- **💰 Revenue Estimation**: Automatically calculate estimated monthly revenue to gauge market size and potential.
- **📊 Executive Summary & Market Concentration**: Understand the competitive landscape at a glance. See if a market is dominated by a few major players or open for new entrants.
- **📈 Interactive Data Visualizations**: Beautiful, high-contrast Plotly charts detailing competitor revenues, market share (Top 3 vs Others), and demand vs. price distribution.
- **🧠 Strategic Opportunity Mapping**: Automatically segments the market into actionable quadrants:
  - *Premium Winners* (High price, high demand)
  - *Volume Kings* (Low price, high sales volume)
  - *Overpriced Strugglers* (High price, low demand)
  - *Bargain Bin* (Low price, low demand)
- **gap Value Analysis**: Identifies overvalued products (high price, low rating) ripe for disruption, and undervalued products (low price, high rating) that pose strong competitive threats.
- **🤖 AI-Powered Strategy Recommendations**: Integrates with Google Gemini 2.5 Flash to generate a comprehensive, automated structural market analysis report.

## 🛠️ Technology Stack

- **Frontend/Framework**: [Streamlit](https://streamlit.io/)
- **Data Manipulation**: [Pandas](https://pandas.pydata.org/), [NumPy](https://numpy.org/)
- **Data Visualization**: [Plotly Express & Graph Objects](https://plotly.com/python/)
- **AI Integration**: Google Gemini 2.5 Flash
- **Web Scraping**: Custom Python scrapers

## 🚀 Getting Started

### Prerequisites

Ensure you have Python 3.8+ installed.

### Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/Sahilkewat80085/Product_Opportunity_Ai.git
   cd Product_Opportunity_Ai
   ```

2. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Set up your environment variables:
   Create a `.env` file in the root directory and add your necessary API keys (e.g., for Gemini AI):
   ```env
   GEMINI_API_KEY=your_api_key_here
   ```

### Running the App

Launch the Streamlit dashboard locally:

```bash
streamlit run app.py
```

The application will open in your default web browser at `http://localhost:8501`.

## 💡 How to Use

1. Navigate to your desired Amazon Best Sellers or Category page.
2. Copy the URL from your browser.
3. Paste the URL into the **Market Intelligence Dashboard** input field.
4. Click **Run Analysis**.
5. Wait 20-30 seconds for the engine to scrape, process, and visualize the data.
6. Explore the insights, quadrants, and generate an AI Strategy Report!

## 🤝 Contributing

Contributions, issues, and feature requests are welcome! Feel free to check the [issues page](https://github.com/Sahilkewat80085/Product_Opportunity_Ai/issues).

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.
