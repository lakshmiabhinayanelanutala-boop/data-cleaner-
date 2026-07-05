import streamlit as st
import pandas as pd
import plotly.express as px
import io

# --- PAGE CONFIGURATION ---
st.set_page_config(page_title="Automated Data Cleaner & Dashboard", layout="wide")
st.title("📊 Automated Data Cleaner & Dashboard")
st.markdown("Upload a messy Excel or CSV file. The app will automatically clean it and generate insights.")

# --- AUTOMATED CLEANING FUNCTION ---
def clean_data(df):
    """Automatically cleans the uploaded DataFrame."""
    # 1. Standardize column names (lowercase, replace spaces with underscores)
    df.columns = df.columns.str.strip().str.lower().str.replace(' ', '_').str.replace(r'[^\w\s]', '', regex=True)
    
    # 2. Drop completely empty rows and columns
    df = df.dropna(how='all', axis=0)
    df = df.dropna(how='all', axis=1)
    
    # 3. Handle Missing Values
    # Fill numeric columns with 0 (or you could use .mean())
    num_cols = df.select_dtypes(include=['number']).columns
    df[num_cols] = df[num_cols].fillna(0)
    
    # Fill categorical/text columns with "Unknown"
    cat_cols = df.select_dtypes(include=['object', 'category']).columns
    df[cat_cols] = df[cat_cols].fillna("Unknown")
    
    # 4. Attempt to convert any date-like columns to actual datetime objects
    for col in df.columns:
        if 'date' in col.lower() or 'time' in col.lower():
            try:
                df[col] = pd.to_datetime(df[col])
            except Exception:
                pass # If it fails, leave it as is
                
    return df

# --- FILE UPLOAD ---
uploaded_file = st.file_uploader("Upload your file (CSV or Excel)", type=["csv", "xlsx", "xls"])

if uploaded_file is not None:
    # 1. READ THE FILE
    try:
        if uploaded_file.name.endswith('.csv'):
            raw_df = pd.read_csv(uploaded_file)
        else:
            raw_df = pd.read_excel(uploaded_file)
            
        st.success("File uploaded successfully!")
        
        # 2. CLEAN THE DATA
        with st.spinner("Cleaning data..."):
            cleaned_df = clean_data(raw_df.copy())
            
        # --- UI: DATA PREVIEW TABS ---
        tab1, tab2 = st.tabs(["✨ Cleaned Data", "🗑️ Raw Data (For Comparison)"])
        with tab1:
            st.dataframe(cleaned_df.head(100), use_container_width=True)
            
            # Download button for the cleaned data
            buffer = io.BytesIO()
            with pd.ExcelWriter(buffer, engine='xlsxwriter') as writer:
                cleaned_df.to_excel(writer, index=False, sheet_name='Cleaned Data')
            st.download_button(
                label="📥 Download Cleaned Excel File",
                data=buffer,
                file_name=f"cleaned_{uploaded_file.name}",
                mime="application/vnd.ms-excel"
            )
            
        with tab2:
            st.dataframe(raw_df.head(100), use_container_width=True)

        st.divider()

        # 3. AUTOMATED DASHBOARD
        st.header("📈 Automated Insights Dashboard")
        
        # Isolate numeric and categorical columns for graphing
        numeric_columns = cleaned_df.select_dtypes(include=['number']).columns.tolist()
        categorical_columns = cleaned_df.select_dtypes(exclude=['number', 'datetime']).columns.tolist()

        if len(numeric_columns) > 0:
            # --- KPI Metrics ---
            st.subheader("Key Metrics")
            kpi_cols = st.columns(min(len(numeric_columns), 4))
            for i, col in enumerate(numeric_columns[:4]):
                with kpi_cols[i]:
                    st.metric(label=f"Total {col.replace('_', ' ').title()}", value=f"{cleaned_df[col].sum():,.2f}")
            
            st.write("") # Spacer

            # --- Interactive Charts ---
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("Distribution Analysis")
                if len(categorical_columns) > 0:
                    # Let user pick what to chart
                    x_axis = st.selectbox("Select Category (X-axis):", categorical_columns)
                    y_axis = st.selectbox("Select Value (Y-axis):", numeric_columns)
                    
                    # Group the data to avoid plotting 10,000 individual bars
                    summary_df = cleaned_df.groupby(x_axis)[y_axis].sum().reset_index()
                    fig = px.bar(summary_df, x=x_axis, y=y_axis, title=f"Total {y_axis} by {x_axis}")
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("No text/categorical columns found to group by.")
                    
            with col2:
                st.subheader("Trend Analysis / Scatter")
                if len(numeric_columns) >= 2:
                    scatter_x = st.selectbox("Select X-axis:", numeric_columns, index=0, key='scatter_x')
                    scatter_y = st.selectbox("Select Y-axis:", numeric_columns, index=1, key='scatter_y')
                    fig2 = px.scatter(cleaned_df, x=scatter_x, y=scatter_y, title=f"Correlation: {scatter_x} vs {scatter_y}")
                    st.plotly_chart(fig2, use_container_width=True)
                else:
                    st.info("Need at least two numeric columns for a scatter plot.")
                    
    except Exception as e:
        st.error(f"Error processing the file: {e}")
