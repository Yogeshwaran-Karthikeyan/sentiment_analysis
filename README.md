# 🔥 SentimentStream — Real-Time Social Media Sentiment Analysis

> A production-ready streaming pipeline that ingests social media data via **Apache Kafka**, processes it with **Apache Spark Structured Streaming**, classifies sentiment using **HuggingFace DistilBERT**, and displays results on a modern **React** dashboard with **WebSocket** real-time updates.

---

## Architecture

```
┌───────────────────────────────────────────────────────────────────────────┐
│                        SentimentStream Architecture                      │
├───────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│  ┌──────────────┐     ┌─────────────┐     ┌──────────────────────────┐   │
│  │   Producers   │     │    Kafka    │     │   Spark Structured       │   │
│  │              │     │   Broker    │     │     Streaming            │   │
│  │ mock_producer ├────►│             ├────►│                          │   │
│  │ twitter_prod. │     │  Topic:     │     │  ┌──────────────────┐   │   │
│  │              │     │  social-    │     │  │ HuggingFace      │   │   │
│  └──────────────┘     │  sentiment  │     │  │ DistilBERT       │   │   │
│                       │  (3 parts)  │     │  │ Sentiment Model  │   │   │
│                       └─────────────┘     │  └──────────────────┘   │   │
│                                           │           │              │   │
│                                           └───────────┼──────────────┘   │
│                                                       │                  │
│                                                       ▼                  │
│                                            ┌──────────────────┐          │
│                                            │     SQLite DB    │          │
│                                            │  sentiment.db    │          │
│                                            └────────┬─────────┘          │
│                                                     │                    │
│  ┌──────────────────┐                    ┌──────────┴─────────┐          │
│  │  React Frontend  │◄──── WebSocket ────│   FastAPI Backend  │          │
│  │                  │                    │                    │          │
│  │  • KPI Cards     │◄──── REST API ─────│  • /api/sentiment  │          │
│  │  • Line Chart    │                    │  • /ws/live        │          │
│  │  • Donut Chart   │                    │  • /health         │          │
│  │  • Live Feed     │                    │                    │          │
│  │  • Sidebar       │                    │  Port: 8000        │          │
│  │                  │                    └────────────────────┘          │
│  │  Port: 3000      │                                                    │
│  └──────────────────┘                                                    │
│                                                                           │
└───────────────────────────────────────────────────────────────────────────┘
```

## Tech Stack

| Layer              | Technology                                          |
| ------------------ | --------------------------------------------------- |
| Data Ingestion     | Apache Kafka (Confluent)                            |
| Stream Processing  | Apache Spark 3.5 Structured Streaming               |
| NLP Model          | HuggingFace DistilBERT (SST-2 fine-tuned)           |
| Storage            | SQLite (dev) / Cassandra (prod)                     |
| Backend API        | FastAPI + WebSocket                                 |
| Frontend           | React 18 + TailwindCSS + Recharts + ApexCharts      |
| Containerization   | Docker + Docker Compose                             |

---

## Prerequisites

- **Docker** & **Docker Compose** (v2.0+)
- **Python 3.10+**
- **Node.js 18+** & **npm**
- ~4 GB RAM (for Spark + ML model)

---

## Quick Start

### 1. Clone and Configure

```bash
git clone <your-repo-url> real-time-sentiment
cd real-time-sentiment

# Copy environment template
cp .env.example .env
```

### 2. Start Infrastructure (Docker)

```bash
# Spin up Kafka, Zookeeper, Spark, FastAPI, and React
docker-compose up --build -d

# Verify all services are running
docker-compose ps
```

### 3. Run Without Docker (Local Development)

```bash
# Install Python dependencies
pip install -r requirements.txt

# Initialize the database
python -c "from consumer.storage import init_db; init_db()"

# Start FastAPI backend (terminal 1)
python -m uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload

# Start mock data producer (terminal 2)
python producer/mock_producer.py

# Start Spark consumer (terminal 3)
python consumer/spark_consumer.py

# Start React frontend (terminal 4)
cd frontend
npm install
npm run dev
```

### 4. Access the Application

| Service            | URL                          |
| ------------------ | ---------------------------- |
| React Dashboard    | http://localhost:3000         |
| FastAPI Docs       | http://localhost:8000/docs    |
| API Health Check   | http://localhost:8000/health  |
| Spark Master UI    | http://localhost:8080         |
| Spark Worker UI    | http://localhost:8081         |

---

## Switching to Real Twitter Data

1. Get a **Twitter API v2 Bearer Token** from the [Twitter Developer Portal](https://developer.twitter.com/)
2. Add to `.env`:
   ```
   TWITTER_BEARER_TOKEN=your_actual_token_here
   ```
3. Run the Twitter producer instead of mock:
   ```bash
   python producer/twitter_producer.py
   ```
4. Customize keywords in `.env`:
   ```
   TWITTER_KEYWORDS=AI,ChatGPT,crypto,blockchain
   ```

---

## Switching to Cassandra (Production)

For production deployments, replace SQLite with Apache Cassandra:

1. **Add Cassandra to Docker Compose**:
   ```yaml
   cassandra:
     image: cassandra:4.1
     ports:
       - "9042:9042"
     networks:
       - sentiment-net
   ```

2. **Update `consumer/storage.py`**:
   - Replace `sqlite3` with `cassandra-driver`
   - Use `cassandra.cluster.Cluster` for connection
   - Create keyspace: `CREATE KEYSPACE sentiment WITH replication = {...}`
   - Tables use same schema but with Cassandra types

3. **Update requirements.txt**:
   ```
   cassandra-driver==3.29.1
   ```

4. **Environment variable**:
   ```
   CASSANDRA_HOSTS=cassandra
   CASSANDRA_KEYSPACE=sentiment
   ```

---

## Running Tests

```bash
# Run all tests
python -m pytest tests/ -v

# Run specific test files
python -m pytest tests/test_sentiment_model.py -v
python -m pytest tests/test_storage.py -v
python -m pytest tests/test_api.py -v
python -m pytest tests/test_producer.py -v
```

---

## Project Structure

```
real-time-sentiment/
├── docker-compose.yml          # Full infrastructure setup
├── Dockerfile.backend          # FastAPI container
├── requirements.txt            # Python dependencies
├── .env.example                # Environment template
├── README.md
│
├── producer/                   # Kafka data producers
│   ├── mock_producer.py        # Simulated 500 posts/min
│   ├── twitter_producer.py     # Real Twitter stream
│   └── config.py               # Environment config loader
│
├── consumer/                   # Stream processing
│   ├── spark_consumer.py       # Spark Structured Streaming
│   ├── sentiment_model.py      # HuggingFace DistilBERT
│   └── storage.py              # SQLite storage layer
│
├── api/                        # FastAPI backend
│   ├── main.py                 # App entry point
│   ├── routes/
│   │   ├── sentiment.py        # REST endpoints
│   │   └── websocket.py        # WebSocket endpoint
│   ├── services/
│   │   └── db_service.py       # Database service
│   └── models/
│       └── schemas.py          # Pydantic models
│
├── frontend/                   # React dashboard
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   ├── Dockerfile.frontend     # Multi-stage Nginx build
│   ├── nginx.conf
│   └── src/
│       ├── App.jsx
│       ├── main.jsx
│       ├── index.css
│       ├── components/
│       │   ├── Header.jsx
│       │   ├── KPICards.jsx
│       │   ├── SentimentLineChart.jsx
│       │   ├── SentimentDonutChart.jsx
│       │   ├── LiveFeedTable.jsx
│       │   └── Sidebar.jsx
│       ├── hooks/
│       │   └── useWebSocket.js
│       └── services/
│           └── api.js
│
├── config/
│   ├── kafka_config.yml
│   └── spark_config.yml
│
└── tests/
    ├── test_sentiment_model.py
    ├── test_producer.py
    ├── test_storage.py
    └── test_api.py
```

---

## Troubleshooting

### Kafka Issues
- **Broker not reachable**: Ensure Kafka is fully started before producers. Wait 30s after `docker-compose up`.
- **Topic not created**: Check `docker logs kafka-init`. Manually create with:
  ```bash
  docker exec kafka kafka-topics --create --topic social-sentiment --partitions 3 --bootstrap-server localhost:9092
  ```

### CORS Errors
- Verify FastAPI CORS middleware includes your frontend URL
- In dev, the Vite proxy at `vite.config.js` handles API requests
- Check browser DevTools Network tab for blocked requests

### WebSocket Not Connecting
- Ensure FastAPI is running on port 8000
- Check browser console for WebSocket errors
- Verify no firewall blocking WS connections
- The hook auto-retries 5 times with 3s delay

### Sentiment Model Slow
- First run downloads ~260 MB model (cached after)
- Use GPU if available: install `torch` with CUDA support
- Reduce batch size in `sentiment_model.py` if running on low RAM
- Model loads once and is cached for subsequent calls

### Spark Errors
- Ensure Java 11+ is installed for PySpark
- Check Spark UI at http://localhost:8080 for job details
- If checkpoint errors occur, delete `./checkpoints/` directory

---

## API Endpoints

| Method | Endpoint                          | Description                      |
| ------ | --------------------------------- | -------------------------------- |
| GET    | `/health`                         | Health check                     |
| GET    | `/api/sentiment/recent`           | Last N records (filterable)      |
| GET    | `/api/sentiment/stats`            | Aggregate statistics             |
| GET    | `/api/sentiment/trend`            | Time-bucketed trend data         |
| GET    | `/api/sentiment/kpis`             | Dashboard KPI metrics            |
| POST   | `/api/sentiment/batch-update`     | Trigger WS broadcast             |
| WS     | `/ws/live`                        | Real-time WebSocket feed         |

---

## License

MIT License — see [LICENSE](LICENSE) for details.
