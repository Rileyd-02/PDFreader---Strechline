import streamlit as st
import pdfplumber
import pandas as pd
import io
import re
st.set_page_config(page_title="Stretchline PO Extractor", page_icon="📄")
st.title("📄 Stretchline PO Data Extractor")
st.write("Upload CAL PO PDFs (same format as samples). The tool extracts: PO No, Cust Ref, and Delivery Dates.")
# ---------------------------------------------------------
# Extract PO Number
# ---------------------------------------------------------
def extract_po_number(text):
   match = re.search(r"Po No\s*:\s*(\d+)", text, re.IGNORECASE)
   return match.group(1) if match else None
# ---------------------------------------------------------
# Extract Cust Ref + Del Date using regex (works for your PDFs)
# ---------------------------------------------------------
def extract_rows_from_pdf(file):
   full_text = ""
   # Read full text from all pages
   with pdfplumber.open(file) as pdf:
       for page in pdf.pages:
           page_text = page.extract_text() or ""
           full_text += page_text + "\n"
   # ---- Extract PO Number ----
   po_no = extract_po_number(full_text)
   # ---- Extract Cust Ref + Delivery Date ----
   # Based on your PDFs:
   # CUST REF = 10 digits
   # DATE     = 9/5/2025 or 09/05/2025 etc.
   pattern = re.compile(r"(\d{10})\s+(\d{1,2}/\d{1,2}/\d{4})")
   matches = pattern.findall(full_text)
   rows = []
   for cust_ref, del_date in matches:
       rows.append((cust_ref, del_date))
   return po_no, rows
# ---------------------------------------------------------
# UI - File Upload
# ---------------------------------------------------------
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
           if not rows:
               st.error(f"No Cust Ref / Del Date pairs found in {pdf_file.name}")
               continue
           # Add extracted rows
           for cust_ref, del_date in rows:
               all_records.append({
                   "PO No": po_no,
                   "Cust Ref": cust_ref,
                   "Del Date": del_date
               })
   if not all_records:
       st.error("No records extracted. Check the PDF formatting.")
       st.stop()
   # Convert to DataFrame
   output_df = pd.DataFrame(all_records)
   st.success("Extraction complete! ✔")
   st.dataframe(output_df)
   # ---------------------------------------------------------
   # Download Excel
   # ---------------------------------------------------------
   excel_buffer = io.BytesIO()
   with pd.ExcelWriter(excel_buffer, engine="xlsxwriter") as writer:
       output_df.to_excel(writer, index=False, sheet_name="Stretchline Data")
   st.download_button(
       label="⬇️ Download Stretchline_Data.xlsx",
       data=excel_buffer.getvalue(),
       file_name="Stretchline_Data.xlsx",
       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
   )
