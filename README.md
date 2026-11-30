# ElectroPro - Electronics & Electrical Shop Billing & Inventory Management Software

**ElectroPro** is a modern, professional, high-performance Billing, Inventory, POS, and Business Management Software built with **Django, Bootstrap 5, Vanilla JavaScript, and Chart.js**, specifically engineered for **Electronics and Electrical Shops**.

---

## ⚡ Key Highlights & Features

### 1. Electronics-Specific Dynamic Quantity Billing
- **Cut-to-Length Products**: Specially handles wires, cables, PVC conduit pipes, and flexible tubing with fractional decimal quantities (e.g., 7.5 metres of wire @ ₹50 = ₹375.00, 5.5 feet of pipe @ ₹30 = ₹165.00).
- **Standard Products**: Discrete units like LED Bulbs, Modular Switches, MCBs, Fans, and Inverters.
- **Supported Units**: `Piece`, `Metre`, `Feet`, `Kilogram`, `Gram`, `Litre`, `Box`, `Roll`, `Set`.
- **Decimal Financial Integrity**: Uses Python `Decimal` and Django `DecimalField` exclusively across all calculations to prevent floating-point errors.
- **Instant JavaScript Math**: Real-time frontend subtotal, GST percentage tax, line discounts, round-off, and change return calculations.

### 2. Custom Glassmorphism Admin Login
- Dedicated single admin portal with circuit backdrop and glowing ambient radial gradients.
- Show/Hide password toggle.
- "Remember me" session persistence (14-day duration vs. browser-session).
- Blocked public registration to protect internal store data.

### 3. Business Intelligence Dashboard
- **8 Core Real-Time KPI Cards**:
  - Today's Sales
  - Total Revenue
  - Estimated Gross Profit (calculated from historical purchase costs)
  - Pending Khata Credit
  - Total Inventory Products & Valuation
  - Registered Customers
  - Low Stock Alerts
  - Out of Stock Alerts
- **Live Asia/Kolkata Clock & Dynamic Greeting**:
  - Automatically displays "Good Morning", "Good Afternoon", or "Good Evening" based on actual `Asia/Kolkata` local time.
  - Live digital time with seconds and weekday date.
- **Interactive Visual Charts (Chart.js)**:
  - 7-Day Daily Sales Trend (smooth spline curve)
  - Annual Monthly Sales Trend (bar chart)
- **Actionable Panels**: Low stock notifications, overdue Khata alerts, best-selling products, and recent invoice feed.

### 4. Fast POS Counter & Invoice Management
- Quick search by product name, item code (`PRD-1001`), or barcode scanner (`SKU`).
- Automatic wholesale pricing toggle when selecting a wholesale contractor or B2B enterprise.
- Walk-in cash customer support without mandatory registration.
- Atomic stock deduction upon checkout.
- Multi-format receipt generation:
  - **A4 GST Tax Invoice** (browser printable)
  - **80mm Compact Thermal Slip** (instant window.print() for POS receipt printers)
  - **A4 PDF Download** (generated via ReportLab)
- Safe Invoice Cancellation with automatic inventory stock restoration.

### 5. Inventory & Stock Valuation
- Real-time stock valuation at cost and at potential retail price.
- Immutable **Stock Movement Audit Log (`StockTransaction`)** for every sale, inward purchase, and adjustment.
- **Manual Stock Adjustments**: Record damaged goods, physical count discrepancies, or loss with built-in validation preventing negative stock.

### 6. Customer & Wholesale Khata Management
- Separate Retail vs. Wholesale accounts.
- Credit limits, lifetime purchases, total paid, and outstanding balances.
- Partial payment collections and Money Receipt Vouchers (`RCT-YYYYMMDD-XXXX`).

### 7. Supplier & Purchase Management
- Track vendor distributors (Havells, Polycab, Philips, Anchor, etc.).
- Multi-line inward purchase orders with automatic stock incrementation.
- Track supplier payables and outward disbursements.

### 8. Business & Financial Reports
- Date-filtered Sales & Gross Profit Reports (presets: Today, Yesterday, This Week, This Month, This Year).
- Product-wise performance breakdown (Quantity sold, revenue, inward cost, gross profit).
- Best-sellers, slow-moving items, and dormant zero-sales products.
- Stock valuation report and Customer Khata aging report.
- One-click **CSV export** and printable views.

---

## 🛠️ Technology Stack

- **Backend**: Python 3.13, Django 6.1 (Class-Based Views, Generic Views, Custom Mixins, Django ORM)
- **Database**: SQLite (default, zero configuration), MySQL compatible
- **Frontend**: Bootstrap 5.3.3, Bootstrap Icons 1.11, Vanilla JavaScript, Chart.js 4.4
- **PDF Engine**: ReportLab 5.1
- **Architecture**: 12 Modular Django Apps (`core`, `accounts`, `dashboard`, `categories`, `products`, `customers`, `suppliers`, `inventory`, `purchases`, `billing`, `payments`, `reports`)

---

## 🚀 Quick Setup & Run Instructions

### 1. Activate the Virtual Environment
The virtual environment is already created under `.env`:

On Windows PowerShell:
```powershell
.\.env\Scripts\activate
```

On Linux / macOS:
```bash
source .env/bin/activate
```

### 2. Apply Database Migrations (already completed)
```powershell
python manage.py migrate
```

### 3. Seed Initial Demo Data (already completed)
Populates demo electrical products, categories, suppliers, customers, and admin account:
```powershell
python manage.py seed_data
```

### 4. Run the Development Server
```powershell
python manage.py runserver
```
Open your browser at **[http://127.0.0.1:8000/auth/login/](http://127.0.0.1:8000/auth/login/)** or **[http://127.0.0.1:8000/](http://127.0.0.1:8000/)**.

---

## 🔑 Default Administrator Credentials

| Field | Value |
|---|---|
| **Username** | `admin` |
| **Password** | `admin123` |
| **Access URL** | `http://127.0.0.1:8000/auth/login/` |

---

## 🧪 Running Automated Tests

Run the complete test suite verifying dynamic decimal calculations, stock reduction, wholesale pricing, invoice cancellation, and PDF generation:

```powershell
python manage.py test
```
Result: All tests pass with zero warnings!
