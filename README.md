# FinSight AI

**A Personal Finance and Expense Tracking Platform**

FinSight AI is a web-based application designed to make expense tracking and receipt management easier. Users can upload receipts, invoices, and bank statements, keep their financial records organized, and gain a clearer understanding of their spending habits.

The application extracts information from uploaded documents, organizes transactions into categories, tracks monthly expenses, and highlights unusual spending activity. It also includes a conversational finance assistant that allows users to ask questions about their own financial records and receive answers based on stored data.

## Features

- **Receipt and Document Upload:** Upload receipts, e-invoices, and bank statements in JPG, PNG, WEBP, and PDF formats.
- **Automatic Data Extraction:** Extract merchant names, transaction dates, purchased items, prices, and total amounts using OCR and document-processing services.
- **Expense Categorization:** Organize transactions into categories such as Groceries, Food & Dining, Utilities, Transportation, Clothing, and Other.
- **Expense Dashboard:** View monthly spending, category distributions, recent receipts, and financial notifications.
- **Spending Anomaly Detection:** Identify unusually high expenses by comparing a transaction with previous spending in the same category.
- **AI Finance Assistant:** Ask questions about personal spending, categories, merchants, and purchased items using natural language.
- **Receipt History:** Review uploaded documents and their processing status.
- **Demo Mode:** Explore the application with sample financial records and a sample receipt.
- **Background Processing:** Process uploaded documents asynchronously without blocking the application.

## Technology Stack

| Layer | Technologies |
|---|---|
| Backend | Python 3.11, FastAPI |
| Database | PostgreSQL 16, pgvector |
| ORM and Migrations | SQLAlchemy, Alembic |
| Authentication | JWT Access and Refresh Tokens |
| Background Tasks | Celery, Redis |
| OCR | PaddleOCR |
| Language Processing | Google Gemini API |
| Vector Search | pgvector |
| Object Storage | MinIO (S3-compatible) |
| Frontend | Next.js 14, React, TypeScript |
| Styling | Tailwind CSS |
| Charts | Recharts |
| Icons | Lucide |
| Infrastructure | Docker, Docker Compose |

## Application Architecture

The application is organized into separate frontend, backend, database, storage, and background-processing services.

```mermaid
flowchart TD
    A[User] --> B[Next.js Frontend]
    B --> C[FastAPI Backend]

    C --> D[PostgreSQL]
    C --> E[MinIO Storage]
    C --> F[Redis Queue]

    F --> G[Celery Worker]
    G --> E
    G --> H[PaddleOCR]
    H --> I[Gemini API]
    I --> D

    C --> J[Finance Assistant]
    J --> D
    J --> I
```

### Receipt Processing

When a user uploads a document, the backend stores the original file in MinIO and creates a receipt record in the database. A background task is then queued through Redis and processed by a Celery worker.

The processing pipeline consists of:

1. Receiving and validating the uploaded document.
2. Storing the original file in MinIO.
3. Creating a receipt record with a processing status.
4. Extracting text using PaddleOCR.
5. Converting the extracted information into structured receipt data.
6. Validating the extracted fields.
7. Saving the receipt details and individual items in PostgreSQL.
8. Generating embeddings for supported document searches.
9. Checking whether the transaction represents unusual spending.
10. Updating the receipt status.

The frontend periodically checks the processing status and displays the result when it becomes available.

### Finance Assistant and Data Retrieval

The finance assistant combines database queries with vector-based document retrieval.

When a user submits a question, the system identifies relevant information such as the requested date range, spending category, or merchant.

Financial calculations are performed using database queries rather than estimated values. Relevant receipt records can also be retrieved through vector similarity search and used as additional context.

The response is then generated using the available financial information, with related receipts displayed as sources where applicable.

### Spending Anomaly Detection

The application compares a receipt's total amount with the average spending for the same category over the previous 90 days.

A notification is generated when the current transaction exceeds that average by the configured threshold. At least two previous receipts are required to perform the comparison.

The default threshold is 50%, and the behavior can be adjusted through the application settings.

---

## Getting Started

### Requirements

Before running the application, make sure you have:

- Docker Desktop
- Docker Compose V2
- Git
- An internet connection for downloading dependencies and OCR models
- Approximately 6 GB of available disk space for the initial setup

### 1. Clone the Repository

```bash
git clone <your-repository-url>
cd finsight-ai
```

### 2. Configure Environment Variables

Create a `.env` file from the example configuration.

**Windows PowerShell:**

```powershell
Copy-Item .env.example .env
```

**Linux / macOS:**

```bash
cp .env.example .env
```

Open the `.env` file and review the configuration values.

### 3. Start the Application

Run the following command from the project root:

```bash
docker compose up --build
```

Docker Compose builds the required images and starts the application services.

For subsequent runs, you can start the services in the background:

```bash
docker compose up -d
```

The first build may take several minutes because of the Python dependencies and OCR packages. The first OCR request may also take longer while the required models are downloaded.

### Application URLs

Once the services are running, the application is available at:

| Service | URL |
|---|---|
| FinSight AI | [http://localhost:3000](http://localhost:3000) |
| Backend API | [http://localhost:8000](http://localhost:8000) |
| Swagger API Documentation | [http://localhost:8000/docs](http://localhost:8000/docs) |
| MinIO Console | [http://localhost:9001](http://localhost:9001) |

Default MinIO console credentials:

```text
Username: minioadmin
Password: minioadmin
```

### Useful Docker Commands

Start the services:

```bash
docker compose up -d
```

Rebuild and start:

```bash
docker compose up -d --build
```

View running containers:

```bash
docker compose ps
```

View application logs:

```bash
docker compose logs -f
```

View background worker logs:

```bash
docker compose logs -f worker
```

Stop the services without deleting stored data:

```bash
docker compose down
```

> **Important:** `docker compose down -v` also deletes Docker volumes, including persistent database and storage data. Only use it when you intentionally want to remove the stored application data.

---

## Using the Application

### 1. Create an Account

Open [http://localhost:3000](http://localhost:3000) and register with an email address and password.

Each user has access to their own financial records.

### 2. Explore the Dashboard

The dashboard provides an overview of financial activity, including:

- Total spending for the current month
- Comparison with the previous month
- Highest spending category
- Monthly spending trends
- Category-based expense distribution
- Recent receipts
- Financial notifications

### 3. Load Sample Data

If you want to explore the application without uploading your own documents, use the **Load Demo Data** option.

The demo creates sample receipts across several months, allowing you to explore the dashboard, spending charts, and notification system.

### 4. Process a Sample Receipt

Select **Process Sample Receipt with OCR** to submit a sample receipt to the document-processing pipeline.

The receipt goes through storage, background processing, OCR, data extraction, database storage, and anomaly checking.

The first request may take 1–2 minutes while the OCR models are downloaded.

### 5. Upload Your Own Documents

Open the **Upload Receipt** page and select a JPG, PNG, WEBP, or PDF document.

The maximum supported file size is 10 MB.

After uploading, the application displays the processing status and shows the extracted receipt information when processing is complete.

### 6. Ask Questions About Your Spending

Open the **AI Assistant** page to ask questions about your financial records.

Example questions:

- How much did I spend on groceries last month, and what was my most expensive item?
- Which spending category did I spend the most on this month?
- How much did I spend at restaurants over the last three months?
- Which merchants did I spend the most money at?
- What were my most expensive purchases last month?

The assistant uses the available records associated with the logged-in account.

---

## Gemini API Configuration

FinSight AI supports Google Gemini for structured data extraction, text embeddings, and conversational responses.

To enable it, obtain an API key from:

[Google AI Studio](https://aistudio.google.com/apikey)

Add the key to your `.env` file:

```env
GEMINI_API_KEY=your_api_key_here
```

The application also supports operation without a Gemini API key through its fallback processing methods.

| Functionality | With Gemini | Without Gemini |
|---|---|---|
| Receipt extraction | Structured extraction using Gemini | Rule-based text parsing |
| Embeddings | Gemini embeddings | Hash-based fallback |
| Finance assistant | Context-based generated responses | Template-based responses |

After changing environment variables, recreate the relevant services:

```bash
docker compose up -d --force-recreate backend worker
```

**Note:** Changing the embedding method does not automatically regenerate embeddings that already exist in the database. Existing records may need to be reprocessed if you switch between embedding methods.

---

## API Overview

The backend exposes a REST API under `/api/v1`.

| Method | Endpoint | Description |
|---|---|---|
| POST | `/auth/register` | Register a new account |
| POST | `/auth/login` | Authenticate a user |
| POST | `/auth/refresh` | Refresh an access token |
| GET | `/auth/me` | Get the current user profile |
| POST | `/receipts/upload` | Upload a receipt |
| GET | `/receipts` | List user receipts |
| GET | `/receipts/{id}` | Get receipt details and status |
| DELETE | `/receipts/{id}` | Delete a receipt |
| POST | `/receipts/demo/seed` | Create sample financial data |
| POST | `/receipts/demo/ocr-sample` | Submit a sample receipt for OCR |
| GET | `/analytics/summary` | Retrieve spending summary |
| GET | `/analytics/categories` | Retrieve category statistics |
| GET | `/analytics/monthly` | Retrieve monthly spending data |
| GET | `/analytics/notifications` | Retrieve notifications |
| POST | `/notifications/read-all` | Mark notifications as read |
| POST | `/chat` | Submit a question to the finance assistant |

Interactive API documentation is available at:

[http://localhost:8000/docs](http://localhost:8000/docs)

For protected endpoints, use the **Authorize** button in Swagger UI and provide the access token returned by the login endpoint.

---

## Project Structure

```text
finsight-ai/
│
├── docker-compose.yml
├── .env.example
├── README.md
│
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── alembic.ini
│   ├── alembic/
│   │
│   ├── app/
│   │   ├── main.py
│   │   │
│   │   ├── core/
│   │   │   ├── config
│   │   │   ├── security
│   │   │   ├── database
│   │   │   └── s3
│   │   │
│   │   ├── models/
│   │   ├── schemas/
│   │   │
│   │   ├── api/
│   │   │   └── v1/
│   │   │       ├── auth
│   │   │       ├── receipts
│   │   │       ├── analytics
│   │   │       └── chat
│   │   │
│   │   ├── services/
│   │   │   ├── ocr_service
│   │   │   ├── ai_service
│   │   │   ├── rag_service
│   │   │   └── receipt_service
│   │   │
│   │   ├── demo/
│   │   └── worker/
│   │
│   └── tests/
│
└── frontend/
    ├── Dockerfile
    ├── package.json
    │
    └── src/
        ├── app/
        │   ├── dashboard/
        │   ├── upload/
        │   ├── chat/
        │   ├── login/
        │   └── register/
        │
        ├── components/
        │   ├── charts/
        │   ├── ui/
        │   ├── app-shell
        │   ├── chat-box
        │   ├── receipt-card
        │   └── demo-buttons
        │
        └── lib/
            ├── api-client
            └── auth-context
```

---

## Running Tests

Backend tests can be executed through Docker:

```bash
docker compose run --rm backend pytest -q
```

The test suite covers areas such as:

- Authentication and password handling
- Receipt parsing and fallback extraction
- Structured data validation
- Date and category detection
- Currency formatting
- API authorization

---

## Security and Deployment Notes

Before deploying the application to a production environment:

- Replace the default JWT secret with a strong, randomly generated value.
- Change the default PostgreSQL and MinIO credentials.
- Avoid exposing internal database, Redis, and storage ports publicly.
- Configure HTTPS and production CORS settings.
- Update the frontend API URL to the production backend address.
- Review token storage and refresh-token handling.
- Apply an appropriate privacy policy for uploaded financial documents and external processing services.

---

## License

This project is available under the license specified in the repository. If no license file is included, all rights are reserved by the author.

---

## Author

**Parwiz Abdul Hameed**

