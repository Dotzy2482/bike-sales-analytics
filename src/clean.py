"""Data quality checks and cleaning for the Bike Sales in Europe dataset.

Run from the project root:  python -m src.clean
"""

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_FILE = ROOT / "data" / "raw" / "Sales.csv"
PROCESSED_DIR = ROOT / "data" / "processed"
MODEL_DIR = PROCESSED_DIR / "model"

MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]  # fmt: skip
AGE_GROUPS = ["Youth (<25)", "Young Adults (25-34)", "Adults (35-64)", "Seniors (64+)"]
AGE_BOUNDS = {
    "Youth (<25)": (0, 24),
    "Young Adults (25-34)": (25, 34),
    "Adults (35-64)": (35, 64),
    "Seniors (64+)": (65, 200),
}
CATEGORICAL_COLUMNS = [
    "Age_Group", "Customer_Gender", "Country", "State",
    "Product_Category", "Sub_Category", "Product",
]  # fmt: skip

# Later year -> earlier year it repeats (found in the investigation, see notebook 2.6)
REPEATED_YEARS = {2012: 2011, 2015: 2013, 2016: 2014}
TWIN_KEY = ["Customer_Age", "Customer_Gender", "Country", "State", "Product"]


def load_raw(path: Path = RAW_FILE) -> pd.DataFrame:
    return pd.read_csv(path)


def dominant_mapping(df: pd.DataFrame) -> pd.DataFrame:
    """Most frequent category and sub-category for each product."""
    return df.groupby("Product")[["Product_Category", "Sub_Category"]].agg(lambda s: s.mode().iloc[0])


def mislabelled_mask(df: pd.DataFrame) -> pd.Series:
    mapping = dominant_mapping(df)
    expected = df[["Product"]].join(mapping, on="Product")
    return (df["Product_Category"] != expected["Product_Category"]) | (
        df["Sub_Category"] != expected["Sub_Category"]
    )


def implausible_bike_mask(df: pd.DataFrame) -> pd.Series:
    """Bike rows with a quantity far above every correctly labelled bike order."""
    mapping = dominant_mapping(df)
    true_category = df["Product"].map(mapping["Product_Category"])
    is_bike = true_category == "Bikes"
    normal_max = df.loc[is_bike & ~mislabelled_mask(df), "Order_Quantity"].max()
    return is_bike & (df["Order_Quantity"] > normal_max)


def age_group_mismatch(df: pd.DataFrame) -> int:
    bounds = df["Age_Group"].map(AGE_BOUNDS)
    low = bounds.str[0]
    high = bounds.str[1]
    return int(((df["Customer_Age"] < low) | (df["Customer_Age"] > high)).sum())


def twin_rows(df: pd.DataFrame) -> dict:
    """Count rows in a later year that have a twin in an earlier year.

    A twin has the same day and month (shifted by the year gap), the same
    customer age, gender, state and product. Only quantity and money differ.
    """
    dates = pd.to_datetime(df["Date"])
    result = {}
    for later, earlier in REPEATED_YEARS.items():
        early = df[dates.dt.year == earlier].copy()
        early["Date"] = (dates[early.index] + pd.DateOffset(years=later - earlier)).dt.strftime("%Y-%m-%d")
        late = df[dates.dt.year == later]
        key = ["Date"] + TWIN_KEY
        counts = pd.concat([early.groupby(key).size(), late.groupby(key).size()], axis=1).fillna(0)
        result[str(later)] = {
            "repeats_year": earlier,
            "rows": int(len(late)),
            "rows_with_twin": int(counts.min(axis=1).sum()),
        }
    return result


def quality_report(df: pd.DataFrame) -> dict:
    dates = pd.to_datetime(df["Date"])
    list_value = df["Unit_Price"] * df["Order_Quantity"]
    months_present = dates.dt.to_period("M").unique()
    all_months = pd.period_range(dates.min(), dates.max(), freq="M")
    return {
        "rows": int(len(df)),
        "columns": int(df.shape[1]),
        "exact_duplicates": int(df.duplicated().sum()),
        "missing_values": {c: int(n) for c, n in df.isna().sum().items()},
        "revenue_ne_price_x_qty": int((df["Revenue"] != list_value).sum()),
        "revenue_below_price_x_qty": int((df["Revenue"] < list_value).sum()),
        "revenue_above_price_x_qty": int((df["Revenue"] > list_value).sum()),
        "revenue_to_list_ratio_min": round(float((df["Revenue"] / list_value).min()), 4),
        "revenue_to_list_ratio_max": round(float((df["Revenue"] / list_value).max()), 4),
        "cost_ne_unit_cost_x_qty": int((df["Cost"] != df["Unit_Cost"] * df["Order_Quantity"]).sum()),
        "profit_ne_revenue_minus_cost": int((df["Profit"] != df["Revenue"] - df["Cost"]).sum()),
        "day_mismatch": int((dates.dt.day != df["Day"]).sum()),
        "month_mismatch": int((dates.dt.month_name() != df["Month"]).sum()),
        "year_mismatch": int((dates.dt.year != df["Year"]).sum()),
        "age_group_mismatch": age_group_mismatch(df),
        "mislabelled_category_rows": int(mislabelled_mask(df).sum()),
        "mislabelled_products": int(df.loc[mislabelled_mask(df), "Product"].nunique()),
        "implausible_bike_quantity_rows": int(implausible_bike_mask(df).sum()),
        "negative_profit_rows": int((df["Profit"] < 0).sum()),
        "products_with_several_prices": int((df.groupby("Product")["Unit_Price"].nunique() > 1).sum()),
        "first_date": dates.min().strftime("%Y-%m-%d"),
        "last_date": dates.max().strftime("%Y-%m-%d"),
        "months_without_sales": [str(p) for p in all_months.difference(months_present)],
        "last_sale_by_category": {
            str(c): d.strftime("%Y-%m-%d") for c, d in dates.groupby(df["Product_Category"]).max().items()
        },
        "rows_per_year": {str(y): int(n) for y, n in dates.dt.year.value_counts().sort_index().items()},
        "twin_rows": twin_rows(df),
    }


def clean(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    log = {"rows_in": int(len(df))}

    df = df.drop_duplicates()
    log["dropped_exact_duplicates"] = log["rows_in"] - len(df)

    bad_bikes = implausible_bike_mask(df)
    df = df[~bad_bikes]
    log["dropped_implausible_bike_rows"] = int(bad_bikes.sum())

    relabel = mislabelled_mask(df)
    mapping = dominant_mapping(df)
    df = df.copy()
    df.loc[relabel, "Product_Category"] = df.loc[relabel, "Product"].map(mapping["Product_Category"])
    df.loc[relabel, "Sub_Category"] = df.loc[relabel, "Product"].map(mapping["Sub_Category"])
    log["relabelled_category_rows"] = int(relabel.sum())

    df["Date"] = pd.to_datetime(df["Date"])
    df["Month"] = pd.Categorical(df["Month"], categories=MONTHS, ordered=True)
    df["Age_Group"] = pd.Categorical(df["Age_Group"], categories=AGE_GROUPS, ordered=True)
    for col in CATEGORICAL_COLUMNS:
        if col != "Age_Group":
            df[col] = df[col].astype("category")

    # Revenue is below list value in most rows; Cost and Profit agree with Revenue,
    # so Revenue is kept as the net figure and the gap is stored as Discount.
    df["Gross_Sales"] = df["Unit_Price"] * df["Order_Quantity"]
    df["Discount"] = df["Gross_Sales"] - df["Revenue"]
    df["Is_Repeated_Period"] = df["Year"].isin(REPEATED_YEARS.keys())

    df = df.sort_values("Date", kind="stable").reset_index(drop=True)
    log["rows_out"] = int(len(df))
    return df, log


def build_model(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Star schema for Power BI: one fact table and four small dimensions."""
    product = (
        df[["Product", "Sub_Category", "Product_Category"]]
        .drop_duplicates()
        .astype(str)
        .sort_values(["Product_Category", "Sub_Category", "Product"])
        .reset_index(drop=True)
    )
    product.insert(0, "Product_Key", product.index + 1)

    segment = df[["Age_Group", "Customer_Gender"]].drop_duplicates().astype(str)
    segment["Age_Group_Order"] = segment["Age_Group"].map(AGE_GROUPS.index) + 1
    segment = segment.sort_values(["Age_Group_Order", "Customer_Gender"]).reset_index(drop=True)
    segment.insert(0, "Segment_Key", segment.index + 1)

    geography = (
        df[["Country", "State"]].drop_duplicates().astype(str).sort_values(["Country", "State"])
    ).reset_index(drop=True)
    geography.insert(0, "Geography_Key", geography.index + 1)

    days = pd.date_range(df["Date"].min(), df["Date"].max(), freq="D")
    date = pd.DataFrame({"Date": days})
    date["Year"] = date["Date"].dt.year
    date["Quarter"] = "Q" + date["Date"].dt.quarter.astype(str)
    date["Month_Number"] = date["Date"].dt.month
    date["Month_Name"] = date["Date"].dt.month_name()
    date["Month_Short"] = date["Date"].dt.strftime("%b")
    date["Year_Month"] = date["Date"].dt.strftime("%Y-%m")
    date["Is_Repeated_Period"] = date["Year"].isin(REPEATED_YEARS.keys())

    fact = df.astype({c: str for c in CATEGORICAL_COLUMNS})
    fact = (
        fact.merge(product, on=["Product", "Sub_Category", "Product_Category"])
        .merge(segment[["Segment_Key", "Age_Group", "Customer_Gender"]], on=["Age_Group", "Customer_Gender"])
        .merge(geography, on=["Country", "State"])
        .sort_values("Date", kind="stable")
        .reset_index(drop=True)
    )
    fact.insert(0, "Sale_ID", fact.index + 1)
    fact = fact[
        [
            "Sale_ID", "Date", "Product_Key", "Segment_Key", "Geography_Key",
            "Customer_Age", "Order_Quantity", "Unit_Cost", "Unit_Price",
            "Gross_Sales", "Discount", "Revenue", "Cost", "Profit",
        ]
    ]  # fmt: skip
    return {
        "fact_sales": fact,
        "dim_product": product,
        "dim_customer_segment": segment,
        "dim_geography": geography,
        "dim_date": date,
    }


def save_outputs(df: pd.DataFrame, model: dict[str, pd.DataFrame], report: dict) -> None:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(PROCESSED_DIR / "sales_clean.csv", index=False, date_format="%Y-%m-%d")
    for name, table in model.items():
        table.to_csv(MODEL_DIR / f"{name}.csv", index=False, date_format="%Y-%m-%d")
    with pd.ExcelWriter(MODEL_DIR / "bike_sales_model.xlsx") as writer:
        for name, table in model.items():
            table.to_excel(writer, sheet_name=name, index=False)
    with pd.ExcelWriter(MODEL_DIR / "bike_sales_flat.xlsx") as writer:
        flat_table(df).to_excel(writer, sheet_name="sales", index=False)
    with open(PROCESSED_DIR / "quality_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)


def flat_table(df: pd.DataFrame) -> pd.DataFrame:
    """One-sheet version for the Power BI service, which imports a single Excel table more easily."""
    flat = df.copy()
    flat["Month_Number"] = flat["Date"].dt.month
    flat["Year_Month"] = flat["Date"].dt.strftime("%Y-%m")
    flat["Age_Group_Order"] = flat["Age_Group"].map(AGE_GROUPS.index).astype(int) + 1
    columns = [
        "Date", "Year", "Month_Number", "Year_Month", "Customer_Age", "Age_Group",
        "Age_Group_Order", "Customer_Gender", "Country", "State", "Product_Category",
        "Sub_Category", "Product", "Order_Quantity", "Gross_Sales", "Revenue", "Cost",
        "Profit", "Is_Repeated_Period",
    ]  # fmt: skip
    return flat[columns]


def main() -> None:
    raw = load_raw()
    report = {"before": quality_report(raw)}
    cleaned, log = clean(raw)
    report["cleaning_log"] = log
    model = build_model(cleaned)
    report["model_rows"] = {name: int(len(t)) for name, t in model.items()}
    save_outputs(cleaned, model, report)
    print(json.dumps(log, indent=2))


if __name__ == "__main__":
    main()
