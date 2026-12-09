
import streamlit as st

st.set_page_config(
    page_title="Tarang Broadband Dashboard",
    page_icon="📊",
    layout="wide"
)

st.title("Tarang Broadband")

st.subheader("Customer Complaints and Service Performance")

st.markdown(
    "Monitor customer complaints, resolution times, "
    "repeat complaints and service performance across areas."
)

st.divider()
st.sidebar.header("Dashboard Filters")
start_date = st.sidebar.date_input("Start Date")

end_date = st.sidebar.date_input("End Date")
area = st.sidebar.selectbox(
    "Select Area",
    ["All Areas", "Area A", "Area B", "Area C"]
)

issue = st.sidebar.selectbox(
    "Select Issue Category",
    [
        "All Issues",
        "NO INTERNET",
        "LINK DOWN",
        "ONT FAULT",
        "FREQUENT DISCONNECTION",
        "SLOW SPEED",
        "WIFI ISSUE"
    ]
)



st.header("Key Performance Indicators")

col1, col2, col3 = st.columns(3)

col1.metric("Total Complaints", "30,000", border=True)

col2.metric("Closed Complaints", "27,000", border=True)

col3.metric("Open Backlog", "3,000", border=True)

col4, col5, col6 = st.columns(3)

col4.metric("Median Closure Time", "8.5 h", border=True)

col5.metric("90th Percentile Closure Time", "28.4 h", border=True)

col6.metric("Closed Within Time Allowed", "84.2%", border=True)

st.caption("Prototype — illustrative data only.")