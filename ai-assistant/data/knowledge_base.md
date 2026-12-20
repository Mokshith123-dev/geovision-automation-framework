# Portfolio knowledge base (sample data)

## GeoVision Automation Framework
GeoVision is a geospatial automation-testing project. It validates GeoJSON and KML datasets, checking coordinate ranges, bounding boxes, placemarks and layers. It compares map-tile images with Pillow to detect visual changes and can run optional OCR on map labels. Test runs are stored in SQLite or PostgreSQL and reported through FastAPI REST endpoints.

## Excel-to-MySQL Data Validation Automation
This module reads Excel and CSV sheets with Pandas and openpyxl. It validates rows against a database, checking duplicates, missing fields, data types and values already present. Only validated rows are uploaded to MySQL, and invalid rows are reported with reasons.

## Bank Fraud and Debit Card Validation Service
This Django REST service checks transactions for missing debit card details, invalid formats and duplicates. It scores fraud risk with transparent rules and an optional scikit-learn IsolationForest anomaly model. It also demonstrates queues, dead-letter queues, idempotency and ledger integrity checks.

## Skills
The portfolio demonstrates Python, Django, Flask, FastAPI, REST APIs, microservices, MySQL, PostgreSQL, Pandas, NumPy, Docker, CI/CD with GitHub Actions, OCR, computer vision, NLP and machine learning. Generative AI, LLMs, RAG, LangChain, embeddings and vector databases are a learning focus demonstrated by this AI assistant module.

## How the AI assistant works
The assistant splits documents into chunks, embeds them with TF-IDF vectors, and retrieves the most similar chunks for a question using cosine similarity. This is the same retrieval idea behind RAG and vector databases, implemented locally so it runs without paid API keys. Optional OpenAI or LangChain integration can be enabled with environment variables.
