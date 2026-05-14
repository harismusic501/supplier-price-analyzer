PROJECT BACKGROUND

This project is a production-style AI-assisted ETL pipeline for analyzing weekly fruit and vegetable supplier prices.

Business Problem:
Different suppliers send weekly price lists in multiple formats:

* PDF
* Excel
* Images/photos

Challenges:

* each supplier uses different layouts
* table structures vary
* item order changes weekly
* products may appear/disappear weekly
* multilingual product names:

  * English
  * Chinese
  * Malay
* inconsistent naming conventions
* some files are digital PDFs
* some files are scanned images/mobile photos

Main Objective:
Convert unstructured supplier documents into normalized structured data with high accuracy so the system can determine the cheapest supplier for each fruit and vegetable item on a given date.

This is NOT a chatbot project.
This is NOT a RAG/vector database project.

This is a backend AI-assisted ETL and analytics system.

Key architectural principle:

* deterministic extraction first
* AI semantic normalization second
* strict validation before database insertion

Accuracy and data quality are the highest priorities.

LLM responsibilities:

* multilingual understanding
* semantic normalization
* structured JSON generation

LLM should NOT:

* perform calculations
* perform analytics
* generate reports
* make database decisions

Python responsibilities:

* file processing
* OCR orchestration
* validation
* database persistence
* analytics
* Excel export
* cheapest supplier calculation

Database:
Use PostgreSQL relational database only.
Do NOT use vector database or graph database.

OCR strategy:

* Excel files should use pandas directly
* PDFs should use pdfplumber first
* PaddleOCR should only be used for scanned PDFs/images

Local AI requirements:

* use Ollama locally
* use qwen2.5:7b model
* no cloud AI dependency

Deployment:

* Docker Compose
* backend only
* batch processing
* local folder ingestion
* terminal commands only
* no GUI required
