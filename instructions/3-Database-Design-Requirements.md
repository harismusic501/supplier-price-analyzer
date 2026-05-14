# Database Design Requirements

## Overview

The PostgreSQL database is the central persistence layer for the supplier price analysis system.

The database must support:

* multilingual supplier product extraction
* normalized product catalog management
* weekly supplier price tracking
* cheapest supplier analytics
* auditability
* validation tracking
* historical reporting

The design must prioritize:

* data accuracy
* normalization
* maintainability
* query performance
* production reliability

---

# Database Technology

Use:

* PostgreSQL 16+

Do NOT use:

* vector databases
* graph databases
* NoSQL databases

This system is a relational transactional analytics system.

---

# Database Naming Conventions

Use:

* snake_case naming
* plural table names
* lowercase columns

Examples:

* weekly_prices
* supplier_contacts
* normalized_item_name

---

# Core Database Tables

## Table: suppliers

Purpose:
Store supplier master information.

### Columns

| Column Name    | Type               | Description               |
| -------------- | ------------------ | ------------------------- |
| id             | SERIAL PRIMARY KEY | Unique supplier ID        |
| supplier_name  | VARCHAR(255)       | Supplier business name    |
| contact_person | VARCHAR(255)       | Contact person            |
| contact_number | VARCHAR(100)       | Phone number              |
| email          | VARCHAR(255)       | Supplier email            |
| address        | TEXT               | Supplier address          |
| country        | VARCHAR(100)       | Supplier country          |
| created_at     | TIMESTAMP          | Record creation timestamp |
| updated_at     | TIMESTAMP          | Record update timestamp   |

---

## Table: supplier_files

Purpose:
Track uploaded supplier files for auditing and traceability.

### Columns

| Column Name           | Type               | Description                 |
| --------------------- | ------------------ | --------------------------- |
| id                    | SERIAL PRIMARY KEY | File record ID              |
| supplier_id           | INTEGER            | FK to suppliers             |
| file_name             | VARCHAR(500)       | Original file name          |
| file_type             | VARCHAR(50)        | PDF/XLSX/PNG/JPG            |
| file_path             | TEXT               | Local storage path          |
| processing_status     | VARCHAR(50)        | SUCCESS/FAILED/PENDING      |
| extraction_method     | VARCHAR(100)       | pdfplumber/PaddleOCR/pandas |
| extraction_confidence | NUMERIC(5,2)       | OCR confidence              |
| processed_at          | TIMESTAMP          | Processing timestamp        |
| created_at            | TIMESTAMP          | Record creation timestamp   |

---

## Table: master_product_catalog

Purpose:
Canonical product master table.

This is one of the MOST IMPORTANT tables in the system.

It normalizes multilingual and inconsistent supplier product names.

### Columns

| Column Name    | Type               | Description                   |
| -------------- | ------------------ | ----------------------------- |
| id             | SERIAL PRIMARY KEY | Product ID                    |
| canonical_name | VARCHAR(255)       | Standard English product name |
| category       | VARCHAR(100)       | Fruit/Vegetable               |
| default_unit   | VARCHAR(50)        | Standard unit                 |
| created_at     | TIMESTAMP          | Record creation timestamp     |
| updated_at     | TIMESTAMP          | Record update timestamp       |

---

## Table: product_aliases

Purpose:
Store multilingual aliases and variations.

### Columns

| Column Name | Type               | Description                  |
| ----------- | ------------------ | ---------------------------- |
| id          | SERIAL PRIMARY KEY | Alias ID                     |
| product_id  | INTEGER            | FK to master_product_catalog |
| alias_name  | VARCHAR(255)       | Raw supplier product name    |
| language    | VARCHAR(50)        | English/Chinese/Malay        |
| created_at  | TIMESTAMP          | Record creation timestamp    |

---

# Example Product Alias Records

| Alias Name | Canonical Product |
| ---------- | ----------------- |
| 苹果         | Apple             |
| Apple Fuji | Apple             |
| Fuji Apple | Apple             |
| 红苹果        | Apple             |

---

## Table: weekly_prices

Purpose:
Store extracted and normalized supplier pricing data.

This is the MAIN transactional table.

### Columns

| Column Name           | Type               | Description                  |
| --------------------- | ------------------ | ---------------------------- |
| id                    | SERIAL PRIMARY KEY | Record ID                    |
| supplier_id           | INTEGER            | FK to suppliers              |
| supplier_file_id      | INTEGER            | FK to supplier_files         |
| raw_item_name         | VARCHAR(255)       | Original extracted name      |
| normalized_item_name  | VARCHAR(255)       | Canonical normalized name    |
| product_id            | INTEGER            | FK to master_product_catalog |
| quantity              | NUMERIC(12,2)      | Quantity value               |
| unit                  | VARCHAR(50)        | Original unit                |
| normalized_unit       | VARCHAR(50)        | Standardized unit            |
| price                 | NUMERIC(12,2)      | Product price                |
| currency              | VARCHAR(20)        | Currency code                |
| extraction_confidence | NUMERIC(5,2)       | AI/OCR confidence            |
| source_language       | VARCHAR(50)        | English/Chinese/Malay        |
| extracted_date        | DATE               | Supplier price date          |
| created_at            | TIMESTAMP          | Record creation timestamp    |

---

# Unit Normalization Examples

| Raw Unit | Normalized Unit |
| -------- | --------------- |
| kilogram | KG              |
| kg       | KG              |
| كيلو     | KG              |
| pcs      | PCS             |
| pieces   | PCS             |

---

## Table: extraction_logs

Purpose:
Track extraction pipeline activity and failures.

### Columns

| Column Name | Type               | Description           |
| ----------- | ------------------ | --------------------- |
| id          | SERIAL PRIMARY KEY | Log ID                |
| file_name   | VARCHAR(500)       | Source file           |
| stage       | VARCHAR(100)       | OCR/LLM/VALIDATION/DB |
| status      | VARCHAR(50)        | SUCCESS/FAILED        |
| message     | TEXT               | Error/details         |
| created_at  | TIMESTAMP          | Log timestamp         |

---

# Relationships

## suppliers → supplier_files

One supplier can have many uploaded files.

Relationship:

* One-to-Many

---

## suppliers → weekly_prices

One supplier can provide many weekly prices.

Relationship:

* One-to-Many

---

## master_product_catalog → product_aliases

One canonical product can have many aliases.

Relationship:

* One-to-Many

---

## master_product_catalog → weekly_prices

One canonical product can appear in many weekly price records.

Relationship:

* One-to-Many

---

# Database Constraints

Implement:

* NOT NULL constraints
* Foreign keys
* Unique constraints where appropriate
* Indexes for analytics queries

---

# Recommended Indexes

## weekly_prices

Create indexes on:

* normalized_item_name
* extracted_date
* supplier_id
* product_id

---

## product_aliases

Create index on:

* alias_name

---

# Recommended Unique Constraints

## suppliers

```sql
UNIQUE(supplier_name)
```

---

## product_aliases

```sql
UNIQUE(alias_name, language)
```

---

# Data Validation Rules

Before insertion:

Validate:

* price > 0
* quantity > 0
* currency exists
* normalized_item_name exists
* supplier exists
* duplicate detection

Reject invalid records.

---

# Historical Data Requirements

The system MUST preserve historical weekly pricing data.

Do NOT overwrite old prices.

This enables:

* trend analysis
* seasonal analysis
* supplier comparison history

---

# Cheapest Supplier Analytics Requirement

The database design must support efficient queries for:

* cheapest supplier by item
* cheapest supplier by date
* weekly comparisons
* historical price trends

---

# Example Analytics Query

```sql
SELECT
    normalized_item_name,
    MIN(price) AS cheapest_price
FROM weekly_prices
WHERE extracted_date = '2026-05-14'
GROUP BY normalized_item_name;
```

---

# Auditability Requirements

The system must support:

* traceability back to original supplier file
* extraction confidence tracking
* validation error tracking
* processing history

---

# Production Reliability Requirements

The database design should support:

* scalability
* modularity
* future analytics expansion
* reliable ETL processing
* multilingual normalization

---

# Important Architecture Principle

The database is the source of truth.

LLM output must NEVER bypass:

* validation
* normalization
* relational integrity

Always enforce:

* deterministic validation
* relational consistency
* structured persistence
