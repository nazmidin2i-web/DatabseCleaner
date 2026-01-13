import streamlit as st 
import numpy as np
import pandas as pd
import io
import warnings 
warnings.filterwarnings('ignore')


def highlight_filled(before, after):
    return after.ne(before) & before.isna()


st.set_page_config(page_title="Database Cleaner", page_icon="🔍", layout ="wide")

st.title(f"🔍 Let's Clean Your Data")
st.write("This app lets you modify, remove, and manage missing and duplicate data")

# for uploading file
uploaded_file = st.file_uploader("📂 Upload A **CSV** or An **EXCEL** Files to Start",type=["csv",'xlsx','xlsm','xlsb'])

if uploaded_file is not None:
    try:
            if uploaded_file.name.endswith(".csv"):
                df = pd.read_csv(uploaded_file)
            else:
                df = pd.read_excel(uploaded_file, engine="openpyxl")

    except Exception as e:
        st.error("Could Not Read Given File. Please Check the File Format")
        st.exception(e)
        st.stop()

    # -------------------------------
    # Initialize session state
    # -------------------------------
def init_session():

    # initialize ONLY ONCE
    if "df_clean" not in st.session_state:
        st.session_state.df_clean = df.copy()

    if "df_backup" not in st.session_state:
        st.session_state.df_backup = None

    df_clean = st.session_state.df_clean

    st.success("✔️ File Uploaded Successfully. ")
    st.write("### Preview of Data")
    st.dataframe(df_clean.head())

    st.write("### 🔍Data Overview")
    st.write("Number of Rows : ", df_clean.shape[0])
    st.write("Number of Columns : ", df_clean.shape[1])

    if df_clean.isnull().sum().sum() > 0:
        st.warning(f"Number of Missing Values : {df_clean.isnull().sum().sum()}")
    else:
        st.write("Number of Missing Values : 0")

    if df_clean.duplicated().sum() > 0:
        st.warning(f"Number of Duplicated Rows : {df_clean.duplicated().sum()}")
    else:
        st.write("Number of Duplicated Rows : 0")

    st.subheader("📊 Column Data Types (Detected)")
    st.dataframe(
        pd.DataFrame({
            "Column": df_clean.columns,
            "Current Type": df_clean.dtypes.astype(str)
        })
    )

    missing_df = pd.DataFrame({
        "Column": df_clean.columns,
        "Data Type": df_clean.dtypes.astype(str),
        "No of Empty Cells": df_clean.isnull().sum(),
        "Missing %": (df_clean.isnull().sum() / len(df_clean) * 100).round(2)
    })

    st.session_state.missing_df = missing_df[missing_df["No of Empty Cells"] > 0]

def EmptyData_Mgmt():
    df = st.session_state.df_clean
    before_df = df.copy()
    missing_df = st.session_state.missing_df
    affected_df = pd.DataFrame()

    if missing_df.empty:
        st.success("✅ No missing values detected")
    else:
        st.dataframe(missing_df)

        st.subheader("🧮 Fill Missing Values (Numeric Columns)")

        numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
        selected_numeric_cols = st.multiselect(
            "Select Numeric columns to View EMPTY Data",
            numeric_cols
            )
        # View Rows with Missing Values
        if selected_numeric_cols:
            affected_rows = before_df[selected_numeric_cols].isnull().any(axis=1)
            affected_df = before_df.loc[affected_rows, selected_numeric_cols]

            if affected_df.empty:
                st.success("✅ No missing values in selected columns.")
            else:
                st.subheader("🔍 Rows with Missing Values")
                st.dataframe(affected_df)
        else:
            st.info("Please select at least one numeric column.")

        # User to Choose Empty Cell Management
        fill_method = st.radio(
            "Choose Fill Method",
            ["Median", "Mean", "Custom Value"]
        )

        custom_value = None
        if fill_method == "Custom Value":
            custom_value = st.number_input(
                "Enter custom numeric value",
                value=0.0,
                step=1.0
            )

        if selected_numeric_cols and not affected_df.empty:
            preview_df = before_df.copy()

            for col in selected_numeric_cols:
                if fill_method == "Median":
                    preview_df[col] = preview_df[col].fillna(preview_df[col].median())
                elif fill_method == "Mean":
                    preview_df[col] = preview_df[col].fillna(preview_df[col].mean())
                elif fill_method == "Custom Value":
                    preview_df[col] = preview_df[col].fillna(custom_value)

            after_view = preview_df.loc[affected_rows, selected_numeric_cols]


            st.subheader("🔎 Preview: Before vs After")

            col_a, col_b = st.columns(2)

            with col_a:
                st.markdown("### ❌ Before")
                st.dataframe(
                    affected_df.style.apply(
                        lambda _: pd.DataFrame(
                            np.where(affected_df.isna(), 'background-color: #ffcccc', ''),
                            index=affected_df.index,
                            columns=affected_df.columns
                        ),
                        axis=None
                    )
                )

            with col_b:
                st.markdown("### ✅ After (Preview)")
                st.dataframe(
                    after_view.style.apply(
                        lambda _: pd.DataFrame(
                            np.where(
                                highlight_filled(affected_df, after_view),
                                'background-color: #ccffcc',
                                ''
                            ),
                            index=after_view.index,
                            columns=after_view.columns
                        ),
                        axis=None
                    )
                )

            if st.button("✅ Confirm & Apply Changes", key="apply_missing"):
                for col in selected_numeric_cols:
                    if fill_method == "Median":
                        df[col] = df[col].fillna(df[col].median())
                    elif fill_method == "Mean":
                        df[col] = df[col].fillna(df[col].mean())
                    elif fill_method == "Custom Value":
                        df[col] = df[col].fillna(custom_value)

                st.success("🎉 Missing values successfully filled!")
    st.session_state.df_clean = df


def DataType_Mgmt(): 
    df = st.session_state.df_clean

    st.subheader("🛠️ Modify Column Data Type")

    col_to_change = st.selectbox(
        "Select column",
        df.columns
    )

    allowed_types = {
    "Text": "object",
    "Whole Number": "int64",
    "Decimal Number": "float64",
    "Yes / No": "bool",
    "Date": "datetime64[ns]"
    }

    new_type_label = st.selectbox(
        "Select desired data type",
        list(allowed_types.keys())
    )

    st.write("Preview after conversion:")
    st.dataframe(df[[col_to_change]].head())

    if st.button("Apply Data Type Change"):
        try:
            target_type = allowed_types[new_type_label]

            if target_type.startswith("datetime"):
                st.session_state.df_clean[col_to_change] = pd.to_datetime(
                    df[col_to_change],
                    errors="coerce"
                )

            else:
                st.session_state.df_clean[col_to_change] = df[col_to_change].astype(target_type)

            st.success(
                f"Column '{col_to_change}' converted to {new_type_label}"
            )
            
            st.subheader("📊 Column Data Types (Updated)")
            st.dataframe(
                pd.DataFrame({
                    "Column": st.session_state.df_clean.columns,
                    "Current Type": st.session_state.df_clean.dtypes.astype(str)
                })
            )

            st.write(st.session_state.df_clean[col_to_change].dtype)


        except Exception as e:
            st.error(
                f"Conversion failed. Column contains incompatible values."
            )
            st.exception(e)
    
    
    st.write("### 🔍Complete Summary of Dataset")
    buffer = io.StringIO()
    df.info(buf=buffer)
    i = buffer.getvalue()
#    st.write(i) # unreadable output
    st.text(i)

    st.write("### 🔍Complete Statistical Summary of Dataset")
    st.dataframe(df.describe())

    st.write("### 🔍Complete Statistical Summary For Non-Numerical Feature")
    st.dataframe(df.describe(include=['bool','object']))

    st.session_state.df_clean = df

def Del_Col():
    df = st.session_state.df_clean

    #Delete unwanted Column
    st.title(f"This Section Let's You Delete irrelevant column")
    st.write("This will make permanent change to the data. Do ensure you have the orriginal back-up properly")
    st.write("### ✂️ Please Select The Desired Column To Be Removed")
    selected_columns = st.multiselect('Choose Columns',df.columns.tolist()) # data.columns = shows all column, .tolist - convert the column name to list

    if selected_columns:
        df = df.drop(selected_columns, axis=1)
        st.session_state.df_clean = df
        st.dataframe(st.session_state.df_clean.head())
    else:
        st.info("No Columns Selected. Showing Full Dataset")
        st.dataframe(st.session_state.df_clean.head())
    
    st.session_state.df_clean = df

def Dup_Mgmt():
    df = st.session_state.df_clean

    st.title("🧹 Duplicate Management")

    # -------------------------------
    # STEP 1: Auto-detect duplicates (FULL ROW)
    # -------------------------------
    st.subheader("1️⃣ Duplicate Scan")

    total_duplicates = st.session_state.df_clean.duplicated().sum()

    if total_duplicates > 0:
        st.warning(f"⚠️ {total_duplicates} duplicate rows detected in this dataset")
    else:
        st.success(f"✅ No 100% duplicate rows detected (rows that is exactly identical to each other)")

    # -------------------------------
    # STEP 2: Column selection 
    # -------------------------------
    dup_summary = {
    col: st.session_state.df_clean[col].duplicated().sum()
    for col in st.session_state.df_clean.columns
    }

    st.write("No of Duplicate count per column (if any)")
    
    st.dataframe(
        pd.DataFrame.from_dict(
        dup_summary, orient="index", columns=["Duplicate Count"]
        ).query("`Duplicate Count` > 0").sort_values("Duplicate Count", ascending=False)
        )

    st.subheader("2️⃣ Choose Columns to Identify Duplicates")
    
    keywords = ["email", "emel", "invoice", "invois", "ic", "no", "phone", "telefon"]
    suggested_columns = []

    for col in st.session_state.df_clean.columns:
        col_lower = col.lower()

        has_keyword = any(k in col_lower for k in keywords)
        has_duplicates = st.session_state.df_clean[col].duplicated().sum() > 0

        if has_keyword and has_duplicates:
            suggested_columns.append(col)

    if suggested_columns:
        st.info(
        "💡 Suggested columns likely to contain duplicates: "
        + ", ".join(suggested_columns)
        )

    dedupe_columns = st.multiselect(
        "...",
        st.session_state.df_clean.columns.tolist(),
        default=suggested_columns
        )


    # -------------------------------
    # STEP 3: Preview duplicates by selected columns
    # -------------------------------
    if dedupe_columns:
        st.subheader("3️⃣ Duplicate Preview")

        dup_mask = st.session_state.df_clean.duplicated(
            subset=dedupe_columns,
            keep=False      # shows ALL rows involved in duplication
        )

        dup_rows = st.session_state.df_clean[dup_mask]

        if not dup_rows.empty:
            st.warning(f"⚠️ {len(dup_rows)} duplicate rows based on selected columns")
            st.dataframe(dup_rows)
        else:
            st.success("✅ No duplicates found using selected columns")

        # -------------------------------
        # STEP 4: Remove duplicates
        # -------------------------------
        st.subheader("4️⃣ Remove Duplicates")

        if st.button("🗑️ Remove Duplicates"):
            st.session_state.df_backup = st.session_state.df_clean.copy()

            before = len(st.session_state.df_clean)

            st.session_state.df_clean = st.session_state.df_clean.drop_duplicates(
                subset=dedupe_columns,
                keep="first"
            )

            removed = before - len(st.session_state.df_clean)

            st.success(f"✅ {removed} duplicate rows removed")
            st.dataframe(st.session_state.df_clean.head())

    # -------------------------------
    # STEP 5: Undo feature
    # -------------------------------
    st.subheader("↩️ Undo Last Action")

    if st.button("Undo Duplicate Removal"):
        if st.session_state.df_backup is not None:
            st.session_state.df_clean = st.session_state.df_backup
            st.session_state.df_backup = None
            st.success("Changes successfully reverted")
            st.dataframe(st.session_state.df_clean.head())
        else:
            st.info("No previous action to undo")

def Finish():
    df = st.session_state.df_clean

    st.subheader("⬇️ Download Cleaned Dataset")

    csv_data = df.to_csv(index=False).encode("utf-8")

    st.download_button(
        label="📄 Download as CSV",
        data=csv_data,
        file_name="cleaned_dataset.csv",
        mime="text/csv"
    )

    excel_buffer = io.BytesIO()
    with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Cleaned Data")

    st.download_button(
        label="📊 Download as Excel",
        data=excel_buffer.getvalue(),
        file_name="cleaned_dataset.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    st.session_state.df_clean = df

if uploaded_file is not None:
    try:
        init_session()
        EmptyData_Mgmt()
        DataType_Mgmt()
        Del_Col()
        Dup_Mgmt()
        Finish()
    except Exception as e:
        st.error("Error Running the Program. Contact the Administrator")
        st.exception(e)
        st.stop()
    
'''
Design a Data Cleaning App In Streamlit
a.) user can upload csv , excel   
b.) show missing values and duplicate records to the user
c.) provide a button to the user , for removing missing values
d.) provide a button to the user , for handling of missing values
e.) provide a button to the user , for removing duplicate values
f.) provide a clean file to the user
once we clean the file , user can download the cleaned file
'''
