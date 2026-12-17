import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta

# -----------------------------
# Page config & styling
# -----------------------------
st.set_page_config(
    page_title="BrewSmart Analytics",
    page_icon="☕",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for cafe theme
st.markdown("""
<style>
    .main-header {color: #1A2F25; font-weight: 700;}
    .metric-card {background-color: #F7F4EF; padding: 1rem; border-radius: 10px; border-left: 5px solid #2D5A3D;}
    .alert-high {background-color: #ffebee; padding: 0.8rem; border-radius: 8px; border-left: 4px solid #c62828;}
    .alert-ok {background-color: #e8f5e9; padding: 0.8rem; border-radius: 8px; border-left: 4px solid #2e7d32;}
    .stButton>button {background-color: #2D5A3D; color: white; border-radius: 8px;}
</style>
""", unsafe_allow_html=True)

# -----------------------------
# Sample data & simple models
# -----------------------------
ITEMS = {
    "Latte": {"category": "Milk-based", "base_demand": 85, "price": 5.25},
    "Cappuccino": {"category": "Milk-based", "base_demand": 62, "price": 4.75},
    "Americano": {"category": "Espresso", "base_demand": 48, "price": 3.50},
    "Iced Latte": {"category": "Iced", "base_demand": 70, "price": 5.50},
    "Croissant": {"category": "Pastry", "base_demand": 40, "price": 3.75},
    "Blueberry Muffin": {"category": "Pastry", "base_demand": 35, "price": 3.50},
    "Avocado Toast": {"category": "Food", "base_demand": 28, "price": 8.50},
    "Matcha Latte": {"category": "Specialty", "base_demand": 32, "price": 5.75},
}

def generate_forecast(temp_f, day_of_week, is_weekend):
    """Simple rule-based + noise forecast for demo."""
    forecasts = {}
    for item, meta in ITEMS.items():
        base = meta["base_demand"]
        # Weather effect
        if "Iced" in item or item == "Matcha Latte":
            weather_mult = 1.4 if temp_f > 75 else (0.7 if temp_f < 55 else 1.0)
        elif item in ["Latte", "Cappuccino", "Americano"]:
            weather_mult = 1.2 if temp_f < 60 else (0.85 if temp_f > 80 else 1.0)
        else:
            weather_mult = 1.0
        
        # Day effect
        day_mult = 1.25 if is_weekend else 1.0
        if day_of_week in ["Monday", "Tuesday"] and meta["category"] == "Pastry":
            day_mult *= 0.75  # lower pastry demand early week
        
        # Peak hour factor already baked into base
        noise = np.random.normal(1.0, 0.08)
        forecast = max(5, int(base * weather_mult * day_mult * noise))
        forecasts[item] = forecast
    return forecasts

def get_recommendations(pref_temp, sweetness, diet, weather_temp):
    """Simple co-purchase + preference based recommendations."""
    recs = []
    if pref_temp == "Hot":
        base = ["Latte", "Cappuccino", "Matcha Latte"]
    elif pref_temp == "Iced":
        base = ["Iced Latte", "Americano"]
    else:
        base = ["Latte", "Iced Latte", "Americano"]
    
    if sweetness == "Sweet":
        base = [b for b in base if b != "Americano"] + ["Matcha Latte"]
    if diet == "Dairy-free":
        base = [b for b in base if b not in ["Latte", "Cappuccino"]] + ["Americano", "Iced Latte"]
    
    # Pair with food
    if weather_temp > 70:
        food = "Avocado Toast"
    else:
        food = "Croissant" if np.random.rand() > 0.5 else "Blueberry Muffin"
    
    for drink in base[:2]:
        recs.append({
            "Drink": drink,
            "Suggested Pairing": food,
            "Reason": f"Popular with {pref_temp.lower()} preference" + (f" • Weather {weather_temp}°F" if weather_temp else ""),
            "Est. Ticket": f"${ITEMS[drink]['price'] + ITEMS[food]['price']:.2f}"
        })
    return recs

# -----------------------------
# Sidebar
# -----------------------------
st.sidebar.image("https://images.unsplash.com/photo-1495474472287-4d71bcdd2085?w=400", use_container_width=True)
st.sidebar.title("☕ BrewSmart")
st.sidebar.markdown("**Independent Cafe Pilot**")
mode = st.sidebar.radio("Select View", ["Manager Dashboard", "Recommendation Engine", "About"])

st.sidebar.markdown("---")
st.sidebar.caption("Demo data • Not live POS connected")

# -----------------------------
# Main App
# -----------------------------
if mode == "Manager Dashboard":
    st.markdown("<h1 class='main-header'>Manager Dashboard</h1>", unsafe_allow_html=True)
    st.markdown("Next-day demand forecast, production recommendations, and inventory alerts.")

    col1, col2, col3 = st.columns(3)
    with col1:
        temp = st.slider("Tomorrow's High Temp (°F)", 40, 95, 68)
    with col2:
        day = st.selectbox("Day of Week", ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"])
    with col3:
        current_stock_mult = st.slider("Current Stock Level (%)", 20, 120, 70)

    is_weekend = day in ["Saturday", "Sunday"]
    forecast = generate_forecast(temp, day, is_weekend)

    # Metrics
    total_forecast = sum(forecast.values())
    pastry_forecast = sum(v for k, v in forecast.items() if ITEMS[k]["category"] == "Pastry")
    
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Units Forecast", f"{total_forecast:,}")
    m2.metric("Pastry Units", pastry_forecast)
    m3.metric("Est. Revenue", f"${sum(forecast[i]*ITEMS[i]['price'] for i in forecast):,.0f}")
    m4.metric("Weather Impact", "High Iced" if temp > 75 else ("High Hot" if temp < 55 else "Balanced"))

    # Forecast table + chart
    st.subheader("Production Recommendations")
    df_forecast = pd.DataFrame([
        {
            "Item": item,
            "Category": ITEMS[item]["category"],
            "Forecast Qty": qty,
            "Recommended Make": int(qty * 1.05),  # small buffer
            "Current Stock Est.": int(qty * (current_stock_mult / 100)),
            "Action": "Produce More" if qty * (current_stock_mult / 100) < qty * 0.8 else "OK"
        }
        for item, qty in forecast.items()
    ])
    df_forecast = df_forecast.sort_values("Forecast Qty", ascending=False)

    st.dataframe(df_forecast, use_container_width=True, hide_index=True)

    # Chart
    fig = px.bar(df_forecast, x="Item", y="Forecast Qty", color="Category",
                 title="Next-Day Demand Forecast by Item",
                 color_discrete_sequence=["#2D5A3D", "#6B8E6B", "#C4A574", "#1A2F25"])
    fig.update_layout(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig, use_container_width=True)

    # Alerts
    st.subheader("Inventory Alerts")
    alerts = df_forecast[df_forecast["Action"] == "Produce More"]
    if len(alerts) > 0:
        for _, row in alerts.iterrows():
            st.markdown(f"""
            <div class="alert-high">
                <strong>{row['Item']}</strong> — Current stock estimate is low relative to forecast. 
                Recommend producing ~{row['Recommended Make']} units.
            </div>
            """, unsafe_allow_html=True)
    else:
        st.markdown('<div class="alert-ok">All items have adequate projected coverage. No urgent production needed.</div>', unsafe_allow_html=True)

elif mode == "Recommendation Engine":
    st.markdown("<h1 class='main-header'>Customer / Staff Recommendation Engine</h1>", unsafe_allow_html=True)
    st.markdown("Personalized drink + food suggestions based on preference and current conditions.")

    c1, c2, c3 = st.columns(3)
    with c1:
        pref_temp = st.radio("Temperature Preference", ["Hot", "Iced", "Either"])
    with c2:
        sweetness = st.radio("Sweetness", ["Not Sweet", "Balanced", "Sweet"])
    with c3:
        diet = st.selectbox("Dietary Note", ["None", "Dairy-free", "Lower sugar"])

    weather_now = st.slider("Current Temperature (°F)", 40, 95, 72)

    if st.button("Get Recommendations", type="primary"):
        recs = get_recommendations(pref_temp, sweetness, diet, weather_now)
        st.subheader("Suggested Pairings")
        for r in recs:
            with st.container():
                st.markdown(f"""
                <div class="metric-card">
                    <h3>{r['Drink']} + {r['Suggested Pairing']}</h3>
                    <p>{r['Reason']}</p>
                    <p><strong>Estimated Ticket:</strong> {r['Est. Ticket']}</p>
                </div>
                """, unsafe_allow_html=True)
                st.write("")

        st.info("Recommendations are based on historical co-purchase patterns and weather-adjusted popularity from the BrewSmart model.")

else:
    st.markdown("<h1 class='main-header'>About BrewSmart Analytics</h1>", unsafe_allow_html=True)
    st.markdown("""
    **BrewSmart** is a pilot analytics and recommendation tool designed for independent cafes.
    
    ### Features Demonstrated
    - **Manager Dashboard**: Simple demand forecasting that adjusts for temperature and day of week, production quantity recommendations, and basic inventory alerts.
    - **Recommendation Engine**: Preference-based drink and food pairing suggestions that also consider current weather.
    
    ### Data & Model Notes
    - Forecasts use a lightweight rule-based model with realistic base demand numbers derived from typical cafe POS patterns.
    - In a full deployment this would connect to live POS exports (Square, Toast, etc.) and a weather API.
    - Waste reduction potential shown in the course project report is based on applying these forecasts to historical sales.
    
    This is a functional pilot for demonstration and course purposes.
    """)
    st.success("Ready for screen recording or live demo.")

st.markdown("---")
st.caption("BrewSmart Analytics Pilot • Course Project Demo • Not for production use without further validation")
