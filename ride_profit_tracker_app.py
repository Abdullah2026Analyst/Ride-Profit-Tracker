import os
from datetime import date
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Ride Profit Tracker", page_icon="🚗", layout="wide")

DATA_FILE = "ride_profit_data.csv"

COLUMNS = [
    "date", "platform", "rides", "earnings", "online_hours", "miles_driven",
    "gas_cost", "tolls", "maintenance_cost", "other_expenses",
    "total_expenses", "net_profit", "profit_per_ride", "profit_per_hour", "profit_per_mile"
]


def load_data():
    if os.path.exists(DATA_FILE):
        df = pd.read_csv(DATA_FILE)
        if "date" in df.columns:
            df["date"] = pd.to_datetime(df["date"], errors="coerce")
        return df
    return pd.DataFrame(columns=COLUMNS)


def save_data(df):
    df2 = df.copy()
    if "date" in df2.columns:
        df2["date"] = pd.to_datetime(df2["date"], errors="coerce").dt.strftime("%Y-%m-%d")
    df2.to_csv(DATA_FILE, index=False)


def safe_divide(a, b):
    return a / b if b not in (0, 0.0) else 0.0


def money(value):
    return f"${value:,.2f}"


def calculate_fields(earnings, gas, tolls, maintenance, other, rides, hours, miles):
    expenses = gas + tolls + maintenance + other
    profit = earnings - expenses
    return {
        "total_expenses": expenses,
        "net_profit": profit,
        "profit_per_ride": safe_divide(profit, rides),
        "profit_per_hour": safe_divide(profit, hours),
        "profit_per_mile": safe_divide(profit, miles),
    }


def is_duplicate_entry(df, entry):
    if df.empty:
        return False

    temp_df = df.copy()
    temp_df["date"] = pd.to_datetime(temp_df["date"], errors="coerce").dt.strftime("%Y-%m-%d")
    entry_date = pd.to_datetime(entry["date"], errors="coerce").strftime("%Y-%m-%d")

    for _, row in temp_df.iterrows():
        if (
            str(row["date"]) == entry_date
            and str(row["platform"]) == str(entry["platform"])
            and int(row["rides"]) == int(entry["rides"])
            and float(row["earnings"]) == float(entry["earnings"])
            and float(row["online_hours"]) == float(entry["online_hours"])
            and float(row["miles_driven"]) == float(entry["miles_driven"])
            and float(row["gas_cost"]) == float(entry["gas_cost"])
            and float(row["tolls"]) == float(entry["tolls"])
            and float(row["maintenance_cost"]) == float(entry["maintenance_cost"])
            and float(row["other_expenses"]) == float(entry["other_expenses"])
        ):
            return True
    return False


def prepare_uploaded_csv(uploaded_df):
    df = uploaded_df.copy()
    df.columns = [str(col).strip().lower() for col in df.columns]

    rename_map = {
        "hours": "online_hours",
        "miles": "miles_driven",
        "gas": "gas_cost",
        "maintenance": "maintenance_cost",
        "other": "other_expenses",
    }
    df = df.rename(columns=rename_map)

    required_input_cols = [
        "date", "platform", "rides", "earnings", "online_hours", "miles_driven",
        "gas_cost", "tolls", "maintenance_cost", "other_expenses"
    ]

    missing = [col for col in required_input_cols if col not in df.columns]
    if missing:
        raise ValueError(f"Missing columns: {', '.join(missing)}")

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    numeric_cols = [
        "rides", "earnings", "online_hours", "miles_driven",
        "gas_cost", "tolls", "maintenance_cost", "other_expenses"
    ]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    calc = df.apply(
        lambda row: pd.Series(
            calculate_fields(
                row["earnings"], row["gas_cost"], row["tolls"], row["maintenance_cost"], row["other_expenses"],
                row["rides"], row["online_hours"], row["miles_driven"]
            )
        ),
        axis=1,
    )

    df = pd.concat([df, calc], axis=1)
    return df[COLUMNS]


st.title("🚗 Ride Profit Tracker (Upgraded)")
st.caption("Track earnings, expenses, profit, charts, filters, edit saved entries, and upload CSV data.")

with st.sidebar:
    st.header("Add New Entry")
    entry_date = st.date_input("Date", value=date.today(), key="new_date")
    platform = st.selectbox("Platform", ["Uber", "Lyft", "Other"], key="new_platform")
    rides = st.number_input("Rides", min_value=0, step=1, key="new_rides")
    earnings = st.number_input("Earnings ($)", min_value=0.0, step=1.0, key="new_earnings")
    hours = st.number_input("Hours", min_value=0.0, step=0.5, key="new_hours")
    miles = st.number_input("Miles", min_value=0.0, step=1.0, key="new_miles")
    gas = st.number_input("Gas ($)", min_value=0.0, step=1.0, key="new_gas")
    tolls = st.number_input("Tolls ($)", min_value=0.0, step=1.0, key="new_tolls")
    maintenance = st.number_input("Maintenance ($)", min_value=0.0, step=1.0, key="new_maintenance")
    other = st.number_input("Other ($)", min_value=0.0, step=1.0, key="new_other")

    preview = calculate_fields(earnings, gas, tolls, maintenance, other, rides, hours, miles)
    st.markdown("### Preview")
    st.write(f"Expenses: {money(preview['total_expenses'])}")
    st.write(f"Profit: {money(preview['net_profit'])}")

    if st.button("Save Entry", use_container_width=True):
        df = load_data()
        new = {
            "date": pd.to_datetime(entry_date),
            "platform": platform,
            "rides": int(rides),
            "earnings": float(earnings),
            "online_hours": float(hours),
            "miles_driven": float(miles),
            "gas_cost": float(gas),
            "tolls": float(tolls),
            "maintenance_cost": float(maintenance),
            "other_expenses": float(other),
            **preview,
        }

        if is_duplicate_entry(df, new):
            st.warning("Duplicate warning: this exact entry already exists. It was not saved again.")
        else:
            df = pd.concat([df, pd.DataFrame([new])], ignore_index=True)
            save_data(df)
            st.success("Entry saved.")
            st.rerun()

st.subheader("📤 CSV Upload")
st.caption("Upload a CSV with columns like: date, platform, rides, earnings, hours, miles, gas, tolls, maintenance, other")
uploaded_file = st.file_uploader("Choose a CSV file", type=["csv"])

if uploaded_file is not None:
    try:
        uploaded_df = pd.read_csv(uploaded_file)
        cleaned_upload = prepare_uploaded_csv(uploaded_df)
        existing_df = load_data()

        added_rows = 0
        skipped_rows = 0

        for _, row in cleaned_upload.iterrows():
            row_dict = row.to_dict()
            if is_duplicate_entry(existing_df, row_dict):
                skipped_rows += 1
            else:
                existing_df = pd.concat([existing_df, pd.DataFrame([row_dict])], ignore_index=True)
                added_rows += 1

        save_data(existing_df)
        st.success(f"CSV processed. Added {added_rows} rows and skipped {skipped_rows} duplicate rows.")

        with st.expander("Preview uploaded data"):
            preview_df = cleaned_upload.copy()
            preview_df["date"] = pd.to_datetime(preview_df["date"]).dt.strftime("%Y-%m-%d")
            st.dataframe(preview_df, use_container_width=True)

    except Exception as e:
        st.error(f"CSV upload error: {e}")


df = load_data()

if df.empty:
    st.info("No entries yet. Add your first entry from the left sidebar or upload a CSV.")
else:
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.sort_values("date").reset_index(drop=True)

    st.subheader("📅 Filters")
    f1, f2, f3 = st.columns(3)
    with f1:
        min_date = df["date"].min().date()
        max_date = df["date"].max().date()
        start_date = st.date_input("Start date", value=min_date, min_value=min_date, max_value=max_date)
    with f2:
        end_date = st.date_input("End date", value=max_date, min_value=min_date, max_value=max_date)
    with f3:
        platform_filter = st.selectbox("Platform filter", ["All", "Uber", "Lyft", "Other"])

    filtered_df = df.copy()
    filtered_df = filtered_df[
        (filtered_df["date"].dt.date >= start_date) &
        (filtered_df["date"].dt.date <= end_date)
    ]

    if platform_filter != "All":
        filtered_df = filtered_df[filtered_df["platform"] == platform_filter]

    if filtered_df.empty:
        st.warning("No data matches your filters.")
    else:
        total_profit = filtered_df["net_profit"].sum()
        total_earnings = filtered_df["earnings"].sum()
        total_expenses = filtered_df["total_expenses"].sum()

        c1, c2, c3 = st.columns(3)
        c1.metric("Total Profit", money(total_profit))
        c2.metric("Total Earnings", money(total_earnings))
        c3.metric("Total Expenses", money(total_expenses))

        st.subheader("📊 Profit Over Time")
        st.line_chart(filtered_df.set_index("date")["net_profit"])

        st.subheader("📊 Earnings vs Expenses")
        st.line_chart(filtered_df.set_index("date")[["earnings", "total_expenses"]])

        best_day = filtered_df.loc[filtered_df["net_profit"].idxmax()]
        worst_day = filtered_df.loc[filtered_df["net_profit"].idxmin()]

        st.subheader("📈 Insights")
        i1, i2 = st.columns(2)
        i1.write(f"Best Day Profit: {money(best_day['net_profit'])}")
        i1.write(f"Date: {pd.to_datetime(best_day['date']).strftime('%Y-%m-%d')}")
        i2.write(f"Worst Day Profit: {money(worst_day['net_profit'])}")
        i2.write(f"Date: {pd.to_datetime(worst_day['date']).strftime('%Y-%m-%d')}")

        monthly_df = filtered_df.copy()
        monthly_df["month"] = monthly_df["date"].dt.to_period("M").astype(str)
        monthly = monthly_df.groupby("month")["net_profit"].sum().reset_index()
        st.subheader("📅 Monthly Profit")
        st.bar_chart(monthly.set_index("month"))

        st.subheader("✏️ Edit or Delete an Entry")
        selected_row = st.selectbox(
            "Choose an entry",
            options=filtered_df.index,
            format_func=lambda i: f"{i} | {df.loc[i, 'date'].strftime('%Y-%m-%d')} | {df.loc[i, 'platform']} | Profit {money(df.loc[i, 'net_profit'])}",
        )

        row = df.loc[selected_row]

        e1, e2 = st.columns(2)
        with e1:
            edit_date = st.date_input("Edit date", value=row["date"].date(), key="edit_date")
            edit_platform = st.selectbox("Edit platform", ["Uber", "Lyft", "Other"], index=["Uber", "Lyft", "Other"].index(row["platform"]), key="edit_platform")
            edit_rides = st.number_input("Edit rides", min_value=0, step=1, value=int(row["rides"]), key="edit_rides")
            edit_earnings = st.number_input("Edit earnings", min_value=0.0, step=1.0, value=float(row["earnings"]), key="edit_earnings")
            edit_hours = st.number_input("Edit hours", min_value=0.0, step=0.5, value=float(row["online_hours"]), key="edit_hours")
        with e2:
            edit_miles = st.number_input("Edit miles", min_value=0.0, step=1.0, value=float(row["miles_driven"]), key="edit_miles")
            edit_gas = st.number_input("Edit gas", min_value=0.0, step=1.0, value=float(row["gas_cost"]), key="edit_gas")
            edit_tolls = st.number_input("Edit tolls", min_value=0.0, step=1.0, value=float(row["tolls"]), key="edit_tolls")
            edit_maintenance = st.number_input("Edit maintenance", min_value=0.0, step=1.0, value=float(row["maintenance_cost"]), key="edit_maintenance")
            edit_other = st.number_input("Edit other", min_value=0.0, step=1.0, value=float(row["other_expenses"]), key="edit_other")

        edit_calc = calculate_fields(edit_earnings, edit_gas, edit_tolls, edit_maintenance, edit_other, edit_rides, edit_hours, edit_miles)
        st.write(f"Updated expenses preview: {money(edit_calc['total_expenses'])}")
        st.write(f"Updated profit preview: {money(edit_calc['net_profit'])}")

        b1, b2 = st.columns(2)
        with b1:
            if st.button("Update Selected Entry", use_container_width=True):
                df.loc[selected_row, "date"] = pd.to_datetime(edit_date)
                df.loc[selected_row, "platform"] = edit_platform
                df.loc[selected_row, "rides"] = int(edit_rides)
                df.loc[selected_row, "earnings"] = float(edit_earnings)
                df.loc[selected_row, "online_hours"] = float(edit_hours)
                df.loc[selected_row, "miles_driven"] = float(edit_miles)
                df.loc[selected_row, "gas_cost"] = float(edit_gas)
                df.loc[selected_row, "tolls"] = float(edit_tolls)
                df.loc[selected_row, "maintenance_cost"] = float(edit_maintenance)
                df.loc[selected_row, "other_expenses"] = float(edit_other)
                for col, val in edit_calc.items():
                    df.loc[selected_row, col] = float(val)
                save_data(df)
                st.success("Entry updated.")
                st.rerun()
        with b2:
            if st.button("Delete Selected Entry", use_container_width=True):
                df = df.drop(index=selected_row).reset_index(drop=True)
                save_data(df)
                st.warning("Entry deleted.")
                st.rerun()

        st.subheader("📋 Filtered Data")
        display_df = filtered_df.copy()
        display_df["date"] = pd.to_datetime(display_df["date"]).dt.strftime("%Y-%m-%d")
        st.dataframe(display_df, use_container_width=True)

    if st.button("Delete All Saved Data"):
        save_data(pd.DataFrame(columns=COLUMNS))
        st.warning("All data deleted.")
        st.rerun()
