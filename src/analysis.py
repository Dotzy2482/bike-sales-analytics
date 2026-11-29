"""Aggregations, correlation and forecast helpers used by the analysis notebook."""

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

from src.clean import AGE_GROUPS, MONTHS, PROCESSED_DIR


def load_clean() -> pd.DataFrame:
    df = pd.read_csv(PROCESSED_DIR / "sales_clean.csv", parse_dates=["Date"])
    df["Month"] = pd.Categorical(df["Month"], categories=MONTHS, ordered=True)
    df["Age_Group"] = pd.Categorical(df["Age_Group"], categories=AGE_GROUPS, ordered=True)
    return df


def summarize(df: pd.DataFrame, by) -> pd.DataFrame:
    """Orders, units, revenue, profit, margin and shares for any grouping."""
    table = df.groupby(by, observed=True).agg(
        Orders=("Revenue", "size"),
        Units=("Order_Quantity", "sum"),
        Gross_Sales=("Gross_Sales", "sum"),
        Revenue=("Revenue", "sum"),
        Cost=("Cost", "sum"),
        Profit=("Profit", "sum"),
    )
    table["Margin_Pct"] = table["Profit"] / table["Revenue"] * 100
    table["Discount_Pct"] = (table["Gross_Sales"] - table["Revenue"]) / table["Gross_Sales"] * 100
    for col in ["Units", "Revenue", "Profit"]:
        table[f"{col}_Share_Pct"] = table[col] / table[col].sum() * 100
    return table.sort_values("Revenue", ascending=False)


def totals(df: pd.DataFrame) -> dict:
    revenue = df["Revenue"].sum()
    profit = df["Profit"].sum()
    return {
        "orders": int(len(df)),
        "units": int(df["Order_Quantity"].sum()),
        "revenue": int(revenue),
        "cost": int(df["Cost"].sum()),
        "profit": int(profit),
        "margin_pct": float(profit / revenue * 100),
        "gross_sales": int(df["Gross_Sales"].sum()),
        "discount": int(df["Discount"].sum()),
    }


def high_volume_low_margin(products: pd.DataFrame, top_n: int = 25) -> pd.DataFrame:
    """Products among the top_n by units sold whose margin is below the overall margin."""
    overall_margin = products["Profit"].sum() / products["Revenue"].sum() * 100
    busiest = products.nlargest(top_n, "Units")
    return busiest[busiest["Margin_Pct"] < overall_margin].sort_values("Units", ascending=False)


def monthly(df: pd.DataFrame) -> pd.DataFrame:
    out = df.groupby(df["Date"].dt.to_period("M")).agg(
        Orders=("Revenue", "size"), Revenue=("Revenue", "sum"), Profit=("Profit", "sum")
    )
    return out


def same_period_by_year(df: pd.DataFrame, last_month: int) -> pd.DataFrame:
    """Totals per year using only January..last_month, so partial years compare fairly."""
    part = df[df["Date"].dt.month <= last_month]
    return summarize(part, part["Date"].dt.year.rename("Year")).sort_index()


def correlations(x: pd.Series, y: pd.Series) -> dict:
    return {
        "pearson": float(x.corr(y)),
        "spearman": float(x.corr(y, method="spearman")),
    }


def month_effect_features(index: pd.PeriodIndex, expansion: pd.Period) -> pd.DataFrame:
    """Month-of-year dummies plus a flag for months after the product range grew."""
    month = pd.Series(index.month, index=index)
    dummies = pd.get_dummies(month, prefix="m", drop_first=True).astype(float)
    for m in range(2, 13):
        dummies[f"m_{m}"] = dummies.get(f"m_{m}", 0.0)
    dummies = dummies[[f"m_{m}" for m in range(2, 13)]]
    dummies["expanded_range"] = (index >= expansion).astype(float)
    return dummies


def forecast_monthly_revenue(series: pd.Series, holdout_months: int, expansion: pd.Period) -> dict:
    """Fit log(revenue) on month effects + range-expansion flag; test on the last months.

    Two baselines are scored on the same holdout: the last observed month carried
    forward, and the average of all expanded-range months in the training data.
    """
    train, test = series.iloc[:-holdout_months], series.iloc[-holdout_months:]
    x_train = month_effect_features(train.index, expansion)
    x_test = month_effect_features(test.index, expansion)
    model = LinearRegression().fit(x_train, np.log(train.values))
    predicted = pd.Series(np.exp(model.predict(x_test)), index=test.index)

    naive = pd.Series(train.iloc[-1], index=test.index)
    level = pd.Series(train[train.index >= expansion].mean(), index=test.index)

    def score(pred: pd.Series) -> dict:
        error = test - pred
        return {
            "mae": float(error.abs().mean()),
            "mape_pct": float((error.abs() / test).mean() * 100),
        }

    return {
        "train": train,
        "test": test,
        "predicted": predicted,
        "naive": naive,
        "level": level,
        "scores": {
            "month_effect_model": score(predicted),
            "naive_last_month": score(naive),
            "expanded_period_mean": score(level),
        },
    }
