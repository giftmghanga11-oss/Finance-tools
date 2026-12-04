import hashlib
from pathlib import Path

import pandas as pd
import streamlit as st

from converter import build_workbook, load_branches, mapping_csv, output_name, process_zip

# This file lives in views/, so go up one level to the finance tools folder
ROOT_DIR = Path(__file__).resolve().parent.parent
ICON_PATH = ROOT_DIR / "mpesa_icon.png"

col_icon, col_title = st.columns([1, 12], vertical_alignment="center")
with col_icon:
    if ICON_PATH.exists():
        st.image(str(ICON_PATH), width=56)
    else:
        st.title("📒")
with col_title:
    st.title("M-Pesa statement consolidator")

st.caption("Upload a zip of branch statements and get one workbook with a sheet per branch.")

zf = st.file_uploader("Zipped folder of branch statements", type=["zip"])
if not zf:
    st.stop()

# ... rest of your code unchanged ...
