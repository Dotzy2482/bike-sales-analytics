"""Cross-checks the numbers in the deliverables against values recomputed from the clean data.

1. Recomputes the main figures straight from data/processed/sales_clean.csv (without src.analysis)
   and compares them with reports/key_numbers.json.
2. Checks that totals by category, country, age group, gender and year add up to the overall totals.
3. Extracts every number written in README, notebook markdown, report and slides and lists the
   ones that cannot be traced back to key_numbers.json.

Run from the project root:  python tests/check_numbers.py
"""

import json
import re
import sys
from pathlib import Path

import nbformat
import pandas as pd
from docx import Document
from pptx import Presentation

ROOT = Path(__file__).resolve().parents[1]
KEY = json.loads((ROOT / "reports" / "key_numbers.json").read_text(encoding="utf-8"))
problems = []


def close(a, b, tol=0.01):
    return abs(float(a) - float(b)) <= tol


def recompute() -> None:
    df = pd.read_csv(ROOT / "data" / "processed" / "sales_clean.csv")
    revenue, profit = df["Revenue"].sum(), df["Profit"].sum()
    expected = {
        "orders": len(df),
        "revenue": revenue,
        "profit": profit,
        "margin_pct": profit / revenue * 100,
        "units": df["Order_Quantity"].sum(),
    }
    for key, value in expected.items():
        if not close(KEY["overall"][key], value):
            problems.append(f"overall.{key}: json {KEY['overall'][key]} vs recomputed {value}")

    for column, section in [
        ("Product_Category", "category"),
        ("Country", "country"),
        ("Age_Group", "age_group"),
        ("Customer_Gender", "gender"),
    ]:
        groups = df.groupby(column)[["Revenue", "Profit", "Gross_Sales"]].sum()
        if groups["Revenue"].sum() != revenue or groups["Profit"].sum() != profit:
            problems.append(f"{column}: group totals do not add up")
        for name, row in groups.iterrows():
            stored = KEY[section][str(name)]
            checks = {
                "Revenue": row["Revenue"],
                "Profit": row["Profit"],
                "Margin_Pct": row["Profit"] / row["Revenue"] * 100,
                "Revenue_Share_Pct": row["Revenue"] / revenue * 100,
                "Profit_Share_Pct": row["Profit"] / profit * 100,
                "Discount_Pct": (row["Gross_Sales"] - row["Revenue"]) / row["Gross_Sales"] * 100,
            }
            for field, value in checks.items():
                if not close(stored[field], value):
                    problems.append(f"{section}.{name}.{field}: json {stored[field]} vs recomputed {value}")

    yearly = df.groupby("Year")["Revenue"].sum()
    if yearly.sum() != revenue:
        problems.append("Year: totals do not add up")


def collect_numbers(obj, out: set) -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            collect_numbers(k, out)
            collect_numbers(v, out)
    elif isinstance(obj, list):
        for v in obj:
            collect_numbers(v, out)
    elif isinstance(obj, bool):
        return
    elif isinstance(obj, (int, float)):
        out.add(float(obj))
    elif isinstance(obj, str):
        for token in re.findall(r"\d+(?:\.\d+)?", obj):
            out.add(float(token))


def allowed_strings() -> set:
    values = set()
    collect_numbers(KEY, values)
    q = KEY["quality"]
    values.add(float(sum(v["rows_with_twin"] for v in q["twin_rows"].values())))
    values.add(float(q["day_mismatch"] + q["month_mismatch"] + q["year_mismatch"]))
    values.add(round(sum(v["rows_with_twin"] for v in q["twin_rows"].values()) / q["rows"] * 100))
    values.add(round(100 / 12, 1))
    mix = KEY["country_category_mix_pct"]["Canada"]
    values.add(round(mix["Accessories"] + mix["Clothing"], 1))
    values.add(min(KEY["country_cost_pct_of_list"].values()))
    values.add(max(KEY["country_cost_pct_of_list"].values()))
    out = set()
    for v in values:
        for scale in (1, 1e-3, 1e-6):
            x = v * scale
            out.update({f"{x:.0f}", f"{x:.1f}", f"{x:.2f}", f"{x:.3f}"})
        if v < 1:  # correlations, ratios
            out.update({f"{abs(v):.2f}", f"{abs(v):.3f}"})
    # small counts, years, age-group bounds and other plain constants in the text
    out.update(str(i) for i in range(0, 33))
    out.update(str(y) for y in range(2011, 2017))
    out.update(
        {"2026", "35", "64", "25", "34", "50", "100", "1.5", "15", "20", "15000", "1280", "720", "1920", "1080", "16", "9"}
    )
    return out


def numbers_in(text: str) -> list[str]:
    text = re.sub(r"https?://\S+|github\.com/\S+|Dotzy2482", " ", text)
    text = re.sub(r"#[0-9a-fA-F]{6}", " ", text)  # colours
    text = re.sub(r"\d+, \d+, \d+, \d+", " ", text)  # visual positions in the build guide
    text = re.sub(r"Python \d+\.\d+", " ", text)
    text = re.sub(r"\b(?:Road|Mountain|Touring|Sport|Bike Wash|Water Bottle)-?\s?\d+[\w-]*", " ", text)
    text = re.sub(r"\b\d{4}-\d{2}(?:-\d{2})?\b", " ", text)  # dates
    text = re.sub(r"\b[A-Z]{3}\d{3}\b|\b\d{11}\b", " ", text)  # course code, student number
    found = []
    for raw in re.findall(r"\d[\d,]*(?:\.\d+)?", text):
        found.append(raw.replace(",", "").rstrip("."))
    return found


def check_text(name: str, text: str, allowed: set) -> None:
    for token in numbers_in(text):
        if token not in allowed:
            problems.append(f"{name}: number {token} not found in key_numbers.json")


def deliverable_texts() -> dict[str, str]:
    texts = {"README.md": (ROOT / "README.md").read_text(encoding="utf-8")}
    nb = nbformat.read(ROOT / "notebooks" / "analysis.ipynb", as_version=4)
    texts["notebook markdown"] = "\n".join(c.source for c in nb.cells if c.cell_type == "markdown")
    report = ROOT / "reports" / "Project_Report_Sarp_Kaya.docx"
    if report.exists():
        doc = Document(report)
        parts = [p.text for p in doc.paragraphs]
        for t in doc.tables:
            for row in t.rows:
                parts.extend(c.text for c in row.cells)
        # skip the template's own text (cover, instructions, proposal box)
        joined = "\n".join(parts)
        texts["report"] = joined[joined.find("PROJECT SUMMARY") :]
    slides = ROOT / "reports" / "presentation.pptx"
    if slides.exists():
        parts = []
        for slide in Presentation(slides).slides:
            for shape in slide.shapes:
                if shape.has_text_frame:
                    parts.append(shape.text_frame.text)
            parts.append(slide.notes_slide.notes_text_frame.text)
        texts["slides"] = "\n".join(parts)
    guide = ROOT / "powerbi" / "BUILD_GUIDE.md"
    texts["BUILD_GUIDE.md"] = guide.read_text(encoding="utf-8")
    return texts


def main() -> int:
    recompute()
    allowed = allowed_strings()
    for name, text in deliverable_texts().items():
        check_text(name, text, allowed)
    if problems:
        print(f"{len(problems)} problem(s):")
        for p in problems:
            print(" -", p)
        return 1
    print("All numbers match.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
