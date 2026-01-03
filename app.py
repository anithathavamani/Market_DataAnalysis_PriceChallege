import streamlit as st
import pandas as pd
import plotly.express as px
import numpy as np


st.set_page_config(page_title="Market Data Analytics Dashboard", layout="wide")


st.title("📊 Market Data Analytics - Price Challenge Reporting")
st.markdown("""
This dashboard provides actionable insights into AAPL stock prices from different vendors (Yahoo Finance, Finnhub, Alpha Vantage), benchmark comparison, deviations, price challenges, anomalies, and vendor efficiency.
""")


@st.cache_data
def load_data():
    yahoo = pd.read_csv("vendor_yahoo.csv")
    finnhub = pd.read_csv("vendor_finnhub.csv")
    alpha = pd.read_csv("vendor_alpha.csv")
    challenge = pd.read_csv("price_challenge_report_1year.csv")

    
    market_data = pd.concat([yahoo, finnhub, alpha])
    market_data['Date'] = pd.to_datetime(market_data['Date'])
    
    
    benchmark = market_data.groupby('Date')['Price'].median().reset_index().rename(columns={'Price':'Benchmark_Price'})
    merged = market_data.merge(benchmark, on='Date')
    merged['Variance'] = abs(merged['Price'] - merged['Benchmark_Price'])
    merged['Deviation_%'] = (merged['Variance']/merged['Benchmark_Price'])*100
    
    
    merged['Z_Score'] = (merged['Price'] - merged['Price'].mean()) / merged['Price'].std()
    merged['Anomaly'] = merged['Z_Score'].abs() > 3
    
    return merged, challenge

merged, price_challenge = load_data()

# Sidebar filters
st.sidebar.header("Filters")
selected_vendor = st.sidebar.multiselect("Select Vendor(s):", merged['Vendor'].unique(), default=merged['Vendor'].unique())
selected_status = st.sidebar.multiselect("Select Status:", ['OK', 'Warning', 'Price_Challenge'], default=['OK', 'Warning', 'Price_Challenge'])

# Filter data
filtered_data = merged[(merged['Vendor'].isin(selected_vendor))]
price_challenge_filtered = price_challenge[price_challenge['Vendor'].isin(selected_vendor)]

# Vendor Prices vs Benchmark
st.subheader("📈 Vendor Prices vs Benchmark")
fig_price = px.line(filtered_data, x='Date', y='Price', color='Vendor', title="Vendor Prices Over Time")
fig_price.add_scatter(x=filtered_data['Date'], y=filtered_data['Benchmark_Price'], mode='lines', name='Benchmark', line=dict(color='black', dash='dash'))
st.plotly_chart(fig_price, use_container_width=True)

# Deviation % Chart
st.subheader("📊 Price Deviation (%)")
fig_dev = px.line(filtered_data, x='Date', y='Deviation_%', color='Vendor', title="Price Deviation Over Time")
st.plotly_chart(fig_dev, use_container_width=True)

# Price Challenge Table
st.subheader("⚠️ Price Challenge Report")
st.dataframe(price_challenge_filtered)

# Vendor Efficiency Metrics
st.subheader("🏆 Vendor Efficiency Metrics")
vendor_efficiency = (
    merged.groupby('Vendor')
    .agg(
        Avg_Deviation=('Deviation_%','mean'),
        Max_Deviation=('Deviation_%','max'),
        Anomaly_Count=('Anomaly','sum')
    )
    .reset_index()
)
vendor_efficiency['Efficiency_Score'] = 100 - vendor_efficiency['Avg_Deviation']
st.dataframe(vendor_efficiency)

# Anomalies
st.subheader("🚨 Detected Anomalies")
anomalies = merged[merged['Anomaly']]
st.dataframe(anomalies[['Date', 'Vendor', 'Price', 'Z_Score']])
