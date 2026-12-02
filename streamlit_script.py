import streamlit as st
import requests
import plotly.graph_objects as go
from main import app
import threading
import time

@st.cache_resource
def start_api():
    def run_api():
        app.run(host="127.0.0.1", port=5000, use_reloader=False)

    threading.Thread(target=run_api, daemon=True).start()
    time.sleep(2)

start_api()

API_URL = "http://127.0.0.1:5000/forcing_terms"


def show_data_individual(FT, BL, BT, PB, PC, PM, RQ, IC, RP, PS, WF, chart_key="default_chart"):
    FT = round(FT * 100, 2)
    BL = round(BL * 100, 2)
    BT = round(BT * 100, 2)
    PB = round(PB * 100, 2)
    PC = round(PC * 100, 2)

    color = '#006a4e' if FT > 60 else '#c32148'

    fig = go.Figure(go.Pie(values=[FT, 100-FT],
                           labels=['Retention', 'Churn'],
                           text =[f"{FT}%", ""],
                           textinfo="text",
                           hole=0.75,
                           showlegend=False,
                           marker_colors=[color, 'lightgray']
                           ), 
                    layout=go.Layout(
                        title="Customer Retention"
                        )
                    )
    st.plotly_chart(fig, key=chart_key)

    st.write("Hidden Layer 1")
    col1, col2 = st.columns(2)
    col1.write(f"Brand Love - {BL}%")
    col2.write(f"Brand Trust - {BT}%")
    col1.progress(BL / 100)
    col2.progress(BT / 100)

    st.write("Hidden Layer - 2")
    col1, col2 = st.columns(2)
    col1.write(f"Perceived Benefit - {PB}%")
    col2.write(f"Perceived Cost - {PC}%")
    col1.progress(PB / 100)
    col2.progress(PC / 100)

    st.write("Inputs")
    st.table({
        "Metric": ["Promotion", "Recommendation Quality", "Inconsistency", "Refund Policy", "Processing Speed", "Website Functionality"],
        "Value": [PM, RQ, IC, RP, PS, WF]
    })


st.title("Book Store Customer Retention Dashboard")
st.header("Current customers")

if "customers_data" not in st.session_state:
    st.session_state.customers_data = None
if "selected_cid" not in st.session_state:
    st.session_state.selected_cid = None

if st.button("Load customers"):
    r = requests.get(API_URL)
    st.session_state.customers_data = r.json()
    st.session_state.selected_cid = None

if st.session_state.customers_data is not None:
    data = st.session_state.customers_data

    col1, col2, col3, col4= st.columns([2.5, 6, 1.5, 1.5])
    col1.write("Customer ID")
    col4.write("Delete")
    col2.write("Customer Retention Chart")
    col3.write("Percentage")
    

    for cid, info in data.items():
        # print(info)
        percent = round(float(info['forcing_term']) * 100, 2)
        
        col1, col2, col3, col4 = st.columns([2.5, 6, 1.5, 1.5])
        if col1.button(str(cid), key=f"btn_{cid}", use_container_width=True):
            st.session_state.selected_cid = cid

        col2.progress(percent / 100)
        col3.write(f"{percent}%")

        if col4.button("Delete", key=f"del_{cid}", use_container_width=True):
            r = requests.delete(f"{API_URL}/{cid}")
            if r.status_code == 204:
                st.session_state.customers_data.pop(cid)
                if st.session_state.selected_cid == cid:
                    st.session_state.selected_cid = None
                st.rerun()
            else:
                st.error(r.text)

        if st.session_state.selected_cid == cid:
            cid = st.session_state.selected_cid
            info = data[cid]

            st.write(f"Customer ID: {cid}")
            FT = float(info['forcing_term'])
            BL = float(info['BL'])
            BT = float(info['BT'])
            PB = float(info['PB'])
            PC = float(info['PC'])
            PM = float(info['PM'])
            RQ = float(info['RQ'])
            IC = float(info['IC'])
            RP = float(info['RP'])
            PS = float(info['PS'])
            WF = float(info['WF'])
            show_data_individual(FT, BL, BT, PB, PC, PM, RQ, IC, RP, PS, WF, chart_key=f"customer_{cid}")

    with st.expander("Raw data (JSON)"):
        st.json(data)


st.header("Compute new forcing term")
col1, col2 = st.columns(2)

PM = col1.slider("Promotion", 0.0, 1.0, 0.5)
RQ = col1.slider("Recommendation Quality", 0.0, 1.0, 0.5)
IC = col1.slider("Inconsistency", 0.0, 1.0, 0.5)
RP = col2.slider("Refun Policy", 0.0, 1.0, 0.5)
PS = col2.slider("Processing Speed", 0.0, 1.0, 0.5)
WF = col2.slider("Website Functionality", 0.0, 1.0, 0.5)

if st.button("Compute"):
    payload = {"PM": PM, "RQ": RQ, "IC": IC, "RP": RP, "PS": PS, "WF": WF}
    r = requests.post(API_URL, json=payload)

    if r.status_code == 201:
        result = r.json()
        # print(result)
        cid = list(result.keys())[0]
        st.success("Created " + cid)
        FT = result[cid]["forcing_term"]
        BL = result[cid]["BL"]
        BT = result[cid]["BT"]
        PB = result[cid]["PB"]
        PC = result[cid]["PC"]
        show_data_individual(FT, BL, BT, PB, PC, PM, RQ, IC, RP, PS, WF, chart_key=f"compute_{cid}")
        
    else:
        st.error(r.text)


