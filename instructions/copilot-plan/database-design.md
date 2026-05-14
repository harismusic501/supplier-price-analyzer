# Database Design

> Condensed reference derived from `instructions/3-Database-Design-Requirements.md`

---

## Technology

- **PostgreSQL 16+**
- Relational model only
- No vector / graph / NoSQL databases

---

## Naming Conventions

- `snake_case` for all identifiers
- Plural table names
- Lowercase column names

---

## Schema Overview

```
suppliers
    │
    ├──< supplier_files
    │
    └──< weekly_prices >── master_product_catalog
                                   │
                                   └──< product_aliases

extraction_logs  (standalone audit table)
```

---

## Table Definitions

### `suppliers`
```sql
CREATE TABLE suppliers (
    id              SERIAL PRIMARY KEY,
    supplier_name   VARCHAR(255) NOT NULL UNIQUE,
    contact_person  VARCHAR(255),
    contact_number  VARCHAR(100),
    email           VARCHAR(255),
    address         TEXT,
    country         VARCHAR(100),
    created_at      TIMESTAMP DEFAULT NOW(),
    updated_at      TIMESTAMP DEFAULT NOW()
);
```

---

### `supplier_files`
```sql
CREATE TABLE supplier_files (
    id                     SERIAL PRIMARY KEY,
    supplier_id            INTEGER NOT NULL REFERENCES suppliers(id),
    file_name              VARCHAR(500) NOT NULL,
    file_type              VARCHAR(50),           -- PDF/XLSX/PNG/JPG
    file_path              TEXT,
    processing_status      VARCHAR(50) DEFAULT 'PENDING', -- SUCCESS/FAILED/PENDING
    extraction_method      VARCHAR(100),          -- pdfplumber/paddleocr/pandas
    extraction_confidence  NUMERIC(5,2),
    processed_at           TIMESTAMP,
    created_at             TIMESTAMP DEFAULT NOW()
);
```

---

### `master_product_catalog`
```sql
CREATE TABLE master_product_catalog (
    id              SERIAL PRIMARY KEY,
    canonical_name  VARCHAR(255) NOT NULL UNIQUE,
    category        VARCHAR(100),           -- Fruit/Vegetable
    default_unit    VARCHAR(50),
    created_at      TIMESTAMP DEFAULT NOW(),
    updated_at      TIMESTAMP DEFAULT NOW()
);
```

---

### `product_aliases`
```sql
CREATE TABLE product_aliases (
    id          SERIAL PRIMARY KEY,
    product_id  INTEGER NOT NULL REFERENCES master_product_catalog(id),
    alias_name  VARCHAR(255) NOT NULL,
    language    VARCHAR(50),                -- English/Chinese/Malay
    created_at  TIMESTAMP DEFAULT NOW(),
    UNIQUE(alias_name, language)
);

CREATE INDEX idx_product_aliases_alias_name ON product_aliases(alias_name);
```

---

### `weekly_prices`
```sql
CREATE TABLE weekly_prices (
    id                     SERIAL PRIMARY KEY,
    supplier_id            INTEGER NOT NULL REFERENCES suppliers(id),
    supplier_file_id       INTEGER REFERENCES supplier_files(id),
    raw_item_name          VARCHAR(255),
    normalized_item_name   VARCHAR(255) NOT NULL,
    product_id             INTEGER REFERENCES master_product_catalog(id),
    quantity               NUMERIC(12,2) DEFAULT 1,
    unit                   VARCHAR(50),
    normalized_unit        VARCHAR(50),
    price                  NUMERIC(12,2) NOT NULL CHECK (price > 0),
    currency               VARCHAR(20) DEFAULT 'MYR',
    extraction_confidence  NUMERIC(5,2),
    source_language        VARCHAR(50),
    extracted_date         DATE NOT NULL,
    created_at             TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_weekly_prices_normalized_item ON weekly_prices(normalized_item_name);
CREATE INDEX idx_weekly_prices_extracted_date  ON weekly_prices(extracted_date);
CREATE INDEX idx_weekly_prices_supplier_id     ON weekly_prices(supplier_id);
CREATE INDEX idx_weekly_prices_product_id      ON weekly_prices(product_id);
```

---

### `extraction_logs`
```sql
CREATE TABLE extraction_logs (
    id          SERIAL PRIMARY KEY,
    file_name   VARCHAR(500),
    stage       VARCHAR(100),   -- OCR/LLM/VALIDATION/DB
    status      VARCHAR(50),    -- SUCCESS/FAILED/WARNING
    message     TEXT,
    created_at  TIMESTAMP DEFAULT NOW()
);
```

---

## Key Constraints

| Table | Constraint |
|-------|-----------|
| `suppliers` | `UNIQUE(supplier_name)` |
| `product_aliases` | `UNIQUE(alias_name, language)` |
| `weekly_prices` | `CHECK (price > 0)` |
| `weekly_prices` | `NOT NULL` on `normalized_item_name`, `supplier_id`, `extracted_date`, `price` |

---

## Key Analytics Query

```sql
-- Cheapest supplier per item for a given week
SELECT
    wp.normalized_item_name,
    wp.normalized_unit,
    MIN(wp.price)       AS cheapest_price,
    s.supplier_name,
    s.contact_number,
    wp.currency,
    wp.extracted_date
FROM weekly_prices wp
JOIN suppliers s ON wp.supplier_id = s.id
WHERE wp.extracted_date = '2026-05-14'
GROUP BY
    wp.normalized_item_name,
    wp.normalized_unit,
    s.supplier_name,
    s.contact_number,
    wp.currency,
    wp.extracted_date
ORDER BY wp.normalized_item_name;
```

---

## Data Integrity Principles

1. Historical data is NEVER overwritten — each week adds new rows
2. LLM output NEVER bypasses validation before DB write
3. Every extraction is traceable to a source file via `supplier_file_id`
4. Confidence scores are stored for every record — enabling future review workflows
