-- =============================================================================
-- Supplier Price Analyzer — Database Initialization
-- PostgreSQL 16+
-- =============================================================================

-- ---------------------------------------------------------------------------
-- suppliers
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS suppliers (
    id              SERIAL PRIMARY KEY,
    supplier_name   VARCHAR(255) NOT NULL,
    contact_person  VARCHAR(255),
    contact_number  VARCHAR(100),
    email           VARCHAR(255),
    address         TEXT,
    country         VARCHAR(100),
    created_at      TIMESTAMP DEFAULT NOW(),
    updated_at      TIMESTAMP DEFAULT NOW(),
    CONSTRAINT uq_suppliers_name UNIQUE (supplier_name)
);

-- ---------------------------------------------------------------------------
-- supplier_files
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS supplier_files (
    id                     SERIAL PRIMARY KEY,
    supplier_id            INTEGER NOT NULL REFERENCES suppliers(id),
    file_name              VARCHAR(500) NOT NULL,
    file_type              VARCHAR(50),
    file_path              TEXT,
    processing_status      VARCHAR(50) DEFAULT 'PENDING',
    extraction_method      VARCHAR(100),
    extraction_confidence  NUMERIC(5, 2),
    processed_at           TIMESTAMP,
    created_at             TIMESTAMP DEFAULT NOW()
);

-- ---------------------------------------------------------------------------
-- master_product_catalog
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS master_product_catalog (
    id              SERIAL PRIMARY KEY,
    canonical_name  VARCHAR(255) NOT NULL,
    category        VARCHAR(100),
    default_unit    VARCHAR(50),
    created_at      TIMESTAMP DEFAULT NOW(),
    updated_at      TIMESTAMP DEFAULT NOW(),
    CONSTRAINT uq_product_catalog_canonical_name UNIQUE (canonical_name)
);

-- ---------------------------------------------------------------------------
-- product_aliases
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS product_aliases (
    id          SERIAL PRIMARY KEY,
    product_id  INTEGER NOT NULL REFERENCES master_product_catalog(id),
    alias_name  VARCHAR(255) NOT NULL,
    language    VARCHAR(50),
    created_at  TIMESTAMP DEFAULT NOW(),
    CONSTRAINT uq_product_aliases_alias_lang UNIQUE (alias_name, language)
);

CREATE INDEX IF NOT EXISTS idx_product_aliases_alias_name ON product_aliases(alias_name);

-- ---------------------------------------------------------------------------
-- weekly_prices
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS weekly_prices (
    id                     SERIAL PRIMARY KEY,
    supplier_id            INTEGER NOT NULL REFERENCES suppliers(id),
    supplier_file_id       INTEGER REFERENCES supplier_files(id),
    raw_item_name          VARCHAR(255),
    normalized_item_name   VARCHAR(255) NOT NULL,
    product_id             INTEGER REFERENCES master_product_catalog(id),
    quantity               NUMERIC(12, 2) DEFAULT 1,
    unit                   VARCHAR(50),
    normalized_unit        VARCHAR(50),
    price                  NUMERIC(12, 2) NOT NULL,
    currency               VARCHAR(20) DEFAULT 'MYR',
    extraction_confidence  NUMERIC(5, 2),
    source_language        VARCHAR(50),
    extracted_date         DATE NOT NULL,
    created_at             TIMESTAMP DEFAULT NOW(),
    CONSTRAINT chk_weekly_prices_price_positive CHECK (price > 0)
);

CREATE INDEX IF NOT EXISTS idx_weekly_prices_normalized_item ON weekly_prices(normalized_item_name);
CREATE INDEX IF NOT EXISTS idx_weekly_prices_extracted_date  ON weekly_prices(extracted_date);
CREATE INDEX IF NOT EXISTS idx_weekly_prices_supplier_id     ON weekly_prices(supplier_id);
CREATE INDEX IF NOT EXISTS idx_weekly_prices_product_id      ON weekly_prices(product_id);

-- ---------------------------------------------------------------------------
-- extraction_logs
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS extraction_logs (
    id          SERIAL PRIMARY KEY,
    file_name   VARCHAR(500),
    stage       VARCHAR(100),
    status      VARCHAR(50),
    message     TEXT,
    created_at  TIMESTAMP DEFAULT NOW()
);

-- =============================================================================
-- Seed Data — master_product_catalog
-- =============================================================================
INSERT INTO master_product_catalog (canonical_name, category, default_unit) VALUES
    ('Apple',      'Fruit',     'KG'),
    ('Banana',     'Fruit',     'KG'),
    ('Orange',     'Fruit',     'KG'),
    ('Mango',      'Fruit',     'KG'),
    ('Watermelon', 'Fruit',     'KG'),
    ('Papaya',     'Fruit',     'KG'),
    ('Tomato',     'Vegetable', 'KG'),
    ('Carrot',     'Vegetable', 'KG'),
    ('Cabbage',    'Vegetable', 'KG'),
    ('Spinach',    'Vegetable', 'BUNCH'),
    ('Cucumber',   'Vegetable', 'KG'),
    ('Potato',     'Vegetable', 'KG')
ON CONFLICT (canonical_name) DO NOTHING;

-- =============================================================================
-- Seed Data — product_aliases (Chinese & Malay)
-- =============================================================================
INSERT INTO product_aliases (product_id, alias_name, language) VALUES
    -- Apple
    ((SELECT id FROM master_product_catalog WHERE canonical_name = 'Apple'), '苹果',       'Chinese'),
    ((SELECT id FROM master_product_catalog WHERE canonical_name = 'Apple'), '富士苹果',   'Chinese'),
    ((SELECT id FROM master_product_catalog WHERE canonical_name = 'Apple'), 'Apple Fuji', 'English'),
    ((SELECT id FROM master_product_catalog WHERE canonical_name = 'Apple'), 'Fuji Apple', 'English'),
    ((SELECT id FROM master_product_catalog WHERE canonical_name = 'Apple'), 'Epal',       'Malay'),

    -- Banana
    ((SELECT id FROM master_product_catalog WHERE canonical_name = 'Banana'), '香蕉',   'Chinese'),
    ((SELECT id FROM master_product_catalog WHERE canonical_name = 'Banana'), 'Pisang', 'Malay'),

    -- Orange
    ((SELECT id FROM master_product_catalog WHERE canonical_name = 'Orange'), '橙',     'Chinese'),
    ((SELECT id FROM master_product_catalog WHERE canonical_name = 'Orange'), '橘子',   'Chinese'),
    ((SELECT id FROM master_product_catalog WHERE canonical_name = 'Orange'), 'Oren',   'Malay'),

    -- Mango
    ((SELECT id FROM master_product_catalog WHERE canonical_name = 'Mango'), '芒果',   'Chinese'),
    ((SELECT id FROM master_product_catalog WHERE canonical_name = 'Mango'), 'Mangga', 'Malay'),

    -- Watermelon
    ((SELECT id FROM master_product_catalog WHERE canonical_name = 'Watermelon'), '西瓜',       'Chinese'),
    ((SELECT id FROM master_product_catalog WHERE canonical_name = 'Watermelon'), 'Tembikai',   'Malay'),

    -- Papaya
    ((SELECT id FROM master_product_catalog WHERE canonical_name = 'Papaya'), '木瓜',   'Chinese'),
    ((SELECT id FROM master_product_catalog WHERE canonical_name = 'Papaya'), 'Betik',  'Malay'),

    -- Tomato
    ((SELECT id FROM master_product_catalog WHERE canonical_name = 'Tomato'), '番茄',    'Chinese'),
    ((SELECT id FROM master_product_catalog WHERE canonical_name = 'Tomato'), '西红柿',  'Chinese'),
    ((SELECT id FROM master_product_catalog WHERE canonical_name = 'Tomato'), 'Tomato',  'English'),
    ((SELECT id FROM master_product_catalog WHERE canonical_name = 'Tomato'), 'Tomato Cherry', 'English'),

    -- Carrot
    ((SELECT id FROM master_product_catalog WHERE canonical_name = 'Carrot'), '红萝卜',  'Chinese'),
    ((SELECT id FROM master_product_catalog WHERE canonical_name = 'Carrot'), '胡萝卜',  'Chinese'),
    ((SELECT id FROM master_product_catalog WHERE canonical_name = 'Carrot'), 'Lobak Merah', 'Malay'),

    -- Cabbage
    ((SELECT id FROM master_product_catalog WHERE canonical_name = 'Cabbage'), '包菜',    'Chinese'),
    ((SELECT id FROM master_product_catalog WHERE canonical_name = 'Cabbage'), '卷心菜',  'Chinese'),
    ((SELECT id FROM master_product_catalog WHERE canonical_name = 'Cabbage'), 'Kobis',   'Malay'),

    -- Spinach
    ((SELECT id FROM master_product_catalog WHERE canonical_name = 'Spinach'), '菠菜',    'Chinese'),
    ((SELECT id FROM master_product_catalog WHERE canonical_name = 'Spinach'), 'Bayam',   'Malay'),

    -- Cucumber
    ((SELECT id FROM master_product_catalog WHERE canonical_name = 'Cucumber'), '黄瓜',    'Chinese'),
    ((SELECT id FROM master_product_catalog WHERE canonical_name = 'Cucumber'), '青瓜',    'Chinese'),
    ((SELECT id FROM master_product_catalog WHERE canonical_name = 'Cucumber'), 'Timun',   'Malay'),

    -- Potato
    ((SELECT id FROM master_product_catalog WHERE canonical_name = 'Potato'), '土豆',    'Chinese'),
    ((SELECT id FROM master_product_catalog WHERE canonical_name = 'Potato'), '马铃薯',  'Chinese'),
    ((SELECT id FROM master_product_catalog WHERE canonical_name = 'Potato'), 'Kentang', 'Malay')

ON CONFLICT (alias_name, language) DO NOTHING;
