# Power BI dashboard: build guide

These steps rebuild `bike_sales_dashboard.pbix` from the processed data. It takes about 45 minutes in Power BI Desktop (Windows, free version).

Files used:

- `data/processed/model/bike_sales_model.xlsx` (one sheet per table, created by `python -m src.clean`)
- `powerbi/measures.dax` (all measures)
- `powerbi/bike_sales_theme.json` (colours that match the Python charts)

## 1. Load the data (5 min)

1. Open Power BI Desktop > **Blank report**.
2. **Home > Get data > Excel workbook** > choose `data/processed/model/bike_sales_model.xlsx`.
3. In the Navigator tick all five sheets: `fact_sales`, `dim_product`, `dim_customer_segment`, `dim_geography`, `dim_date`. Click **Transform Data**.
4. In Power Query check the column types (click the icon left of each header if needed):
   - `fact_sales[Date]` and `dim_date[Date]`: **Date** (not Date/Time)
   - all money and quantity columns in `fact_sales`: **Whole number**
   - `dim_date[Is_Repeated_Period]`: **True/False**
5. **Home > Close & Apply**.

## 2. Model (5 min)

1. Open **Model view** (third icon on the left). Power BI may already have created relationships; delete any that are not in this list and create the missing ones by dragging the key from the fact table onto the dimension:

   | From (many) | To (one) | Direction |
   |---|---|---|
   | `fact_sales[Product_Key]` | `dim_product[Product_Key]` | Single |
   | `fact_sales[Segment_Key]` | `dim_customer_segment[Segment_Key]` | Single |
   | `fact_sales[Geography_Key]` | `dim_geography[Geography_Key]` | Single |
   | `fact_sales[Date]` | `dim_date[Date]` | Single |

2. Select `dim_date` > **Table tools > Mark as date table** > Date column `Date`.
3. Sort orders (Data view, select the column, **Column tools > Sort by column**):
   - `dim_date[Month_Name]` and `dim_date[Month_Short]` sorted by `Month_Number`
   - `dim_customer_segment[Age_Group]` sorted by `Age_Group_Order`
4. Map categories (**Column tools > Data category**): `dim_geography[Country]` = **Country/Region**, `dim_geography[State]` = **State or Province**.
5. Hide the key columns in report view (right click > Hide in report view): all `*_Key` columns and `fact_sales[Sale_ID]`.

## 3. Measures (10 min)

1. Select the `fact_sales` table in the Data pane.
2. For each measure in `powerbi/measures.dax`: **Modeling > New measure**, paste the line(s) of one measure, press Enter, then set the format shown in the comment above it (**Measure tools > Format**).
3. Optional: put all measures in a display folder called `Measures` (Model view > select measure > Properties > Display folder).

## 4. Theme and page (2 min)

1. **View > Themes > Browse for themes** > `powerbi/bike_sales_theme.json`.
2. **Format page > Canvas settings**: Type 16:9 (1280 x 720). Page name: `Overview`.

## 5. Visuals (20 min)

Positions are a suggestion (x, y, width, height in pixels on the 1280 x 720 page).

| # | Visual | Fields | Position |
|---|---|---|---|
| 1 | Text box | Title "Bike Sales Analytics" and a second line "Revenue and profit by product, country, customer group and year" | 20, 10, 700, 60 |
| 2 | Slicer (Dropdown) | `dim_date[Year]` | 760, 15, 160, 50 |
| 3 | Slicer (Dropdown) | `dim_geography[Country]` | 930, 15, 160, 50 |
| 4 | Slicer (Dropdown) | `dim_product[Product_Category]` | 1100, 15, 160, 50 |
| 5 | Card | `Total Revenue` | 20, 80, 300, 90 |
| 6 | Card | `Total Profit` | 335, 80, 300, 90 |
| 7 | Card | `Profit Margin %` | 650, 80, 300, 90 |
| 8 | Card | `Orders` | 965, 80, 295, 90 |
| 9 | Line chart | X: `dim_date[Year_Month]`, Y: `Total Revenue` and `Total Profit` | 20, 185, 820, 250 |
| 10 | Clustered bar chart | Y: `dim_product[Product_Category]`, X: `Total Revenue`, `Total Profit` | 855, 185, 405, 250 |
| 11 | Clustered bar chart | Y: `dim_product[Product]`, X: `Total Profit`; Filters pane > Product > Filter type **Top N**, Show items Top 10 by `Total Profit` | 20, 450, 410, 260 |
| 12 | Filled map (or Clustered bar if maps are disabled) | Location: `dim_geography[Country]`, Tooltips: `Total Revenue`, `Profit Margin %`; colour saturation: `Profit Margin %` | 445, 450, 400, 260 |
| 13 | Clustered column chart | X: `dim_customer_segment[Age_Group]`, Legend: `dim_customer_segment[Customer_Gender]`, Y: `Total Profit` | 860, 450, 400, 260 |

Formatting tips:

- Line chart (9): X axis type **Categorical** so the empty months (Aug-Dec 2014) are visible as a gap. Add a subtitle: "2012 and 2015-16 repeat earlier periods; Aug-Dec 2014 has no data".
- Category bars (10): **Format > Bars > Colors**, set Bikes `#eb6834`, Accessories `#2a78d6`, Clothing `#1baf7a` (same as the Python charts).
- Revenue / profit pairs: Revenue `#9ec5f4`, Profit `#1c5cab`.
- Gender: F `#6250d6`, M `#eda100`.
- Turn on data labels on the bar charts with display units "Millions" and 1 decimal.
- Give every visual a title that states the point, for example "Bikes bring most of the profit" for visual 10.

Check: with no slicer selected the cards must show Total Revenue 84,714,629, Total Profit 32,017,088, Profit Margin 37.8% and Orders 112,034 (the same totals as `reports/key_numbers.json`).

## 6. Save and publish (5 min)

1. **File > Save as** > `powerbi/bike_sales_dashboard.pbix`.
2. **Home > Publish** > choose *My workspace* (needs a work or school Microsoft account).
3. In the Power BI service open the report > **File > Embed report > Publish to web (public)**. This creates the public link for the report.
   - Many university tenants disable *Publish to web*. If the option is greyed out or blocked, use one of these instead:
     - share the report inside the university with **Share** (only people with a university account can open it), or
     - rebuild the same views in **Tableau Public** (free) from `data/processed/model/*.csv`, which always gives a public link, or
     - export the page with **File > Export > PDF** and add it to the GitHub repo.
4. Paste the final link into the report (section "Dashboard") and into `README.md`.
