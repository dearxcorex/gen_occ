import io
import zipfile
from datetime import datetime
from pathlib import Path

import streamlit as st

from gen_occ import generate, get_stations

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"

st.set_page_config(page_title="Gen Occupancy", page_icon="📡")
st.title("📡 Occupancy CSV Generator")

# --- Inputs ---
stations = get_stations(DATA_DIR)
if not stations:
    st.error("No station folders found in data/")
    st.stop()

col1, col2 = st.columns(2)
with col1:
    station = st.selectbox("Station", stations)
with col2:
    date_input = st.date_input("Start Date", value=datetime(2026, 3, 10))

# --- Generate ---
if st.button("Generate", type="primary", use_container_width=True):
    base_date = datetime.combine(date_input, datetime.min.time())
    month_name = base_date.strftime("%b")

    with st.spinner("Generating..."):
        logs = generate(DATA_DIR, OUTPUT_DIR, station, base_date)

    st.success(f"Done! Station: {station} | Month: {month_name}")

    for log in logs:
        st.text(log)

    # Create ZIP for download
    output_path = OUTPUT_DIR / station / month_name
    if output_path.exists():
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
            for csv_file in sorted(output_path.rglob("*.csv")):
                arcname = csv_file.relative_to(OUTPUT_DIR)
                zf.write(csv_file, arcname)
        zip_buffer.seek(0)

        st.download_button(
            label=f"Download {station}_{month_name}.zip",
            data=zip_buffer,
            file_name=f"{station}_{month_name}.zip",
            mime="application/zip",
            use_container_width=True,
        )
