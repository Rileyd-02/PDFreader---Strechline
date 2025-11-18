import streamlit as st
import pdfplumber
import pandas as pd
import io
import re
st.set_page_config(page_title="Stretchline Data Extractor", page_icon="📄")
st.title("📄 Stretchline PO Data Extractor")
st.write("Upload one or more CAL PO PDFs to extract PO No, Cust Ref, and Delivery Dates.")
# -------------------------------
# Function to extract PO No
# -------------------------------
def extract_po_number(text):
   match = re.search(r"Po No\s*:\s*(\d+)", text, re.IGNORECASE)
   return match.group(1) if match else None
# -------------------------------
# Function to extract table rows (Cust Ref + Del Date)
# -------------------------------
def extract_rows_from_pdf(file):
   rows = []
   with pdfplumber.open(file) as pdf:
       full_text = ""
       for page in pdf.pages:
           full_text += page.extract_text() + "\n"
           table = page.extract_table()
           if table:
               df = pd.DataFrame(table)
               df.columns = df.iloc[0]
               df = df[1:]
               # Ensure only valid table rows are read
               if "Cust Ref" in df.columns and "Del Date" in df.columns:
                   for _, row in df.iterrows():
                       cust_ref = row["Cust Ref"]
                       del_date = row["Del Date"]
                       if cust_ref and del_date:
                           rows.append((cust_ref, del_date))
   po_no = extract_po_number(full_text)
   return po_no, rows
# -------------------------------
# UI – File Upload
# -------------------------------
uploaded_files = st.file_uploader("Upload CAL PO PDFs", type="pdf", accept_multiple_files=True)
if st.button("Extract Stretchline Data"):
   if not uploaded_files:
       st.warning("Please upload at least one PDF.")
       st.stop()
   all_records = []
   with st.spinner("Extracting data..."):
       for pdf_file in uploaded_files:
           po_no, rows = extract_rows_from_pdf(pdf_file)
           if not po_no:
               st.error(f"PO Number not found in {pdf_file.name}")
               continue
           for (cust_ref, del_date) in rows:
               all_records.append({
                   "PO No": po_no,
                   "Cust Ref": cust_ref,
                   "Del Date": del_date
               })
   if not all_records:
       st.error("No records extracted. Check PDF format.")
       st.stop()
   output_df = pd.DataFrame(all_records)
   st.success("Extraction complete!")
   st.dataframe(output_df)
   # Download Excel file
   excel_buffer = io.BytesIO()
   with pd.ExcelWriter(excel_buffer, engine="xlsxwriter") as writer:
       output_df.to_excel(writer, index=False, sheet_name="Stretchline Data")
   st.download_button(
       label="⬇️ Download Stretchline Data.xlsx",
       data=excel_buffer.getvalue(),
       file_name="Stretchline_Data.xlsx",
       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
   )