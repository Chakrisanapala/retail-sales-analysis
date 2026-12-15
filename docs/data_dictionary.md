# RetailIQ — Data Dictionary

| Canonical Column | Type | Description |
|---|---|---|
| `Order_ID` | string | Unique order identifier (an order can contain multiple line items) |
| `Order_Date` | datetime | Transaction order date |
| `Ship_Date` | datetime | Shipment date (optional) |
| `Ship_Mode` | string | Shipping tier (e.g., Standard Class, Second Class, First Class, Same Day) |
| `Customer_ID` | string | Unique customer identifier |
| `Customer_Name` | string | Customer display name (optional) |
| `Segment` | string | Business segment (Consumer, Corporate, Home Office) |
| `Region` | string | Geographic sales region (West, East, Central, South) |
| `Category` | string | Top-level product category (Technology, Furniture, Office Supplies) |
| `Sub_Category` | string | Product sub-category (e.g., Phones, Chairs, Binders) |
| `Product_Name` | string | Product name / SKU description |
| `Sales` | float | Gross line-item revenue (negative values preserved as potential returns) |
| `Quantity` | int | Units sold in the line item |
| `Discount` | float | Discount rate normalized to `[0.0, 1.0]` |
| `Profit` | float | Net line-item profit (optional; disables profitability/ML modules if absent) |
| `Year` | int | Derived calendar year from `Order_Date` |
| `Month` | string | Derived `YYYY-MM` period |
| `Quarter` | string | Derived `YYYY-Qn` period |
| `Is_Loss` | bool | Derived flag (`Profit < 0`) |
| `Transaction_Margin_Pct` | float | Derived line-level margin (`Profit / Sales * 100`) |
