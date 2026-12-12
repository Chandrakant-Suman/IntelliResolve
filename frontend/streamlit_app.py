import os

import httpx
import streamlit as st
from dotenv import load_dotenv

load_dotenv()
url = os.getenv("API_URL", "http://127.0.0.1:8000").rstrip("/")
st.set_page_config(page_title="IntelliResolve")
st.title("IntelliResolve")
st.caption("Product and engineering workspace")
try:
    response = httpx.get(url + "/ready", timeout=4).raise_for_status()
    st.success("API and storage ready")
except httpx.HTTPError:
    st.error("Cannot reach the API or storage. Check the backend and retry.")
st.button("Refresh status")
