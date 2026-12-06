# Bike Sales Analytics

Term project for YBS405 Big Data Management (Piri Reis University), Sarp Kaya.

I clean the Kaggle "Bike Sales in Europe" dataset with Python, analyse revenue, profit and margin by product, country, age group, gender and time, and prepare the data model for a Power BI dashboard. The goal is to find the most profitable products and customer groups.

- Dataset: [Bike Sales in Europe](https://www.kaggle.com/datasets/sadiqshah/bike-sales-in-europe) by Sadiq Shah on Kaggle, file `Sales.csv` (113,036 rows, 18 columns). The licence on Kaggle is listed as "Unknown"; the copy in `data/raw/` is only here so the project can be reproduced for the course.
- Report: [reports/Project_Report_Sarp_Kaya.pdf](reports/Project_Report_Sarp_Kaya.pdf)
- Slides: [reports/presentation.pptx](reports/presentation.pptx)
- Power BI dashboard: built in the Power BI service; "Publish to web" is disabled on the university account, so it is shared as a [PDF export](powerbi/bike_sales_dashboard.pdf) with two pages, Overview and World Map (build steps in [powerbi/BUILD_GUIDE.md](powerbi/BUILD_GUIDE.md))

![Power BI dashboard](reports/figures/16_powerbi_dashboard.png)

![Power BI world map page](reports/figures/17_powerbi_world_map.png)

## How to run

Python 3.12 or newer.

```
python -m venv .venv
.venv\Scripts\activate          # Windows (on macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python -m src.clean             # checks + cleaning, writes data/processed/
jupyter nbconvert --to notebook --execute --inplace notebooks/analysis.ipynb
python tests/check_numbers.py   # optional: checks the numbers in README, report and slides
```

The notebook writes all charts to `reports/figures/` and the numbers used in the report to `reports/key_numbers.json`.

## Folder structure

```
data/raw/               original Sales.csv from Kaggle (never modified)
data/processed/         sales_clean.csv, quality_report.json
data/processed/model/   star schema for Power BI (CSV files + bike_sales_model.xlsx)
src/clean.py            data quality checks, cleaning, star schema
src/analysis.py         aggregation, correlation and forecast helpers
src/plots.py            chart style and palette
notebooks/analysis.ipynb  the full analysis with explanations
powerbi/                DAX measures, theme, build guide, dashboard PDF export
reports/                report (docx + pdf), slides, figures, key_numbers.json
tests/check_numbers.py  cross-check of all written numbers
```

## Data issues I found

- 1,000 exact duplicate rows (dropped)
- Revenue is below price x quantity in 106,467 rows: it is a net figure after a discount, so I kept it and added `Gross_Sales` and `Discount`
- 24 rows with the wrong category for their product (22 relabelled, 2 impossible bike orders of 27 and 29 units dropped)
- no data from August to December 2014, and no bike sales in July 2014 and July 2016
- every row of 2012, 2015 and 2016 is a copy of an earlier row with a new quantity, so I use only 2011, 2013 and 2014 for trends and the forecast

After cleaning: 112,034 rows.

## Key results

- Bikes are 2.7% of units sold but 63.7% of profit; accessories have the best margin (58.6%).
- Jerseys (14.7%) and caps (14.2%) have very low margins compared with 37.8% overall.
- Margins by country follow the discount level: Australia 31.8% margin with 16.2% discount, Canada 46.8% with 1.0%.
- Adults aged 35-64 bring 50.6% of profit; margins by age group and gender are almost the same.
- Revenue jumped after accessories and clothing were added in July 2013 (January to June 2014 was 356% above the same months of 2013); December is the strongest month.
- A simple seasonal forecast did not beat a flat average on the 6-month holdout (MAPE 35.9% vs 10.9%), because there is too little data after the July 2013 change.
