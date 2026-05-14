# Supplier Price Analyzer

A fully local, AI-assisted ETL pipeline that ingests weekly supplier price documents (PDF, Excel, Images), extracts structured pricing data, stores it in PostgreSQL, and generates an Excel report identifying the cheapest supplier per item.

---

## Starting and Stopping

**Start all services:**
```bash
docker compose up -d --scale ollama=0
```

**Stop all services** (data is preserved):
```bash
docker compose down
```

**Stop and wipe all data** (destructive):
```bash
docker compose down -v
```

**Check running status:**
```bash
docker compose ps
```

**View logs:**
```bash
docker compose logs app         # app logs
docker compose logs postgres    # database logs
docker compose logs -f app      # live follow
```

---

## Loading Documents into the Database

1. Create a folder under `input/` named after the week date:
   ```
   input/weekly_YYYY_MM_DD/
   ```

2. Drop your supplier files into that folder (PDF, XLSX, PNG — any mix).

3. Run the process command:
   ```bash
   docker compose exec app python app/main.py process --input ./input/weekly_YYYY_MM_DD
   ```

The date is auto-detected from the folder name. Duplicate files for the same supplier and date are automatically skipped.

---

## Generating a Report

Generate an Excel report showing the cheapest price per item across all suppliers for a given date:

```bash
docker compose exec app python app/main.py report --date YYYY-MM-DD
```

Report is saved to:
```
output/reports/cheapest_YYYY-MM-DD.xlsx
```

---

## Process and Report in One Command

```bash
docker compose exec app python app/main.py process --input ./input/weekly_YYYY_MM_DD --report
```

This loads all documents from the folder into the database **and** generates the report in a single step.

---

## Example Workflow

```bash
# 1. Start services
docker compose up -d --scale ollama=0

# 2. Place supplier files in the input folder
#    e.g. input/weekly_2026_05_21/supplier_alpha.pdf
#         input/weekly_2026_05_21/supplier_green.xlsx

# 3. Process files and generate report
docker compose exec app python app/main.py process --input ./input/weekly_2026_05_21 --report

# 4. Find your report at
#    output/reports/cheapest_2026-05-21.xlsx

# 5. Stop services when done
docker compose down
```

---

## Supported File Types

| Format | Extraction Method |
|--------|------------------|
| PDF    | pdfplumber (text-based), EasyOCR fallback for scanned PDFs |
| XLSX   | openpyxl / pandas |
| PNG / JPG / Image | EasyOCR |

---

## Report Output Columns

| Column | Description |
|--------|-------------|
| Item | Raw item name from the document |
| Normalized Item | Standardized English product name |
| Cheapest Price | Lowest price found across all suppliers |
| Supplier | Supplier with the cheapest price |
| Contact | Supplier contact number (if available) |
| Email | Supplier email (if available) |
| Quantity | Quantity as stated in the document |
| Unit | Standardized unit (KG, PCS, BOX, etc.) |
| Currency | Currency code (defaults to MYR) |
| Date | Week date of the price list |

----------




docker compose exec app python app/main.py process --input ./input/weekly_2026_05_12

docker compose exec app python app/main.py report --date 2026-05-12


-----------


docker compose exec app python app/main.py process --input ./input/weekly_2026_05_13

docker compose exec app python app/main.py report --date 2026-05-13


-----------









