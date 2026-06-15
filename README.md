<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=gradient&customColorList=12,14,20,24&height=200&section=header&text=Personal%20Finance%20AI%20Assistant&fontSize=38&fontColor=ffffff&fontAlignY=38&desc=Bank%20Statement%20Analysis%20%7C%20Spending%20Insights%20%7C%20Budget%20Advice&descAlignY=58&descSize=16" />

<a href="https://git.io/typing-svg">
  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=22&pause=1000&color=A855F7&center=true&vCenter=true&width=600&lines=Personal+Finance+AI+Assistant;Upload+Statement+%E2%86%92+AI+Categorisation;Savings+Rate+%7C+Spending+Breakdown+%7C+Budget+Tips;FastAPI+Backend+%7C+React+%2B+Chart.js+Frontend" alt="Typing SVG" />
</a>

<br/>

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-18.3-61DAFB?style=for-the-badge&logo=react&logoColor=black)
![Chart.js](https://img.shields.io/badge/Chart.js-4.4-FF6384?style=for-the-badge&logo=chartdotjs&logoColor=white)
![Anthropic](https://img.shields.io/badge/Anthropic-Claude-7C3AED?style=for-the-badge&logo=anthropic&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-22C55E?style=for-the-badge)

</div>

---

## ✨ Features

- **📂 Upload CSV or PDF** bank statements — drag & drop or click to browse
- **🤖 AI Categorisation** — Claude 3.5 Haiku classifies every transaction into 10 spending categories
- **📊 Interactive Doughnut Chart** — visual breakdown of spending by category
- **💰 Savings Rate Gauge** — animated SVG gauge showing your savings percentage
- **📐 50/30/20 Rule Analysis** — compare your Needs / Wants / Savings against the ideal budget
- **🧠 Personalised Advice** — Claude 3.5 Sonnet writes bespoke budgeting guidance in markdown
- **⚡ Top 3 Actions** — concrete steps to improve your finances this month
- **🌙 Dark Purple UI** — elegant dark theme with smooth animations

---

## 🗂️ Project Structure

```
personal-finance-ai-assistant/
├── backend/
│   ├── main.py                  # FastAPI app — /upload, /analyse, /health
│   ├── finance/
│   │   ├── __init__.py
│   │   ├── parser.py            # CSV/PDF statement parser
│   │   ├── categoriser.py       # Claude Haiku spending categorisation
│   │   └── adviser.py           # Claude Sonnet budget advice generation
│   └── requirements.txt
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   └── src/
│       ├── main.jsx
│       ├── App.jsx              # Full React dashboard
│       └── App.css              # Dark purple theme
├── sample_statement.csv         # Example bank statement to try
└── README.md
```

---

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- An [Anthropic API key](https://console.anthropic.com/)

### 1. Clone the repository
```bash
git clone https://github.com/isamkhan1809/personal-finance-ai-assistant.git
cd personal-finance-ai-assistant
```

### 2. Backend setup
```bash
cd backend

# Create and activate a virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set your Anthropic API key
export ANTHROPIC_API_KEY=sk-ant-...    # Windows: set ANTHROPIC_API_KEY=sk-ant-...

# Start the API server
uvicorn main:app --reload --port 8000
```

The API will be available at **http://localhost:8000**  
Swagger docs at **http://localhost:8000/docs**

### 3. Frontend setup
```bash
cd frontend

# Install dependencies
npm install

# Start the dev server
npm run dev
```

Open **http://localhost:5173** in your browser.

---

## 📖 Usage

1. Start both the backend (port 8000) and frontend (port 5173)
2. Open the app in your browser
3. **Upload** `sample_statement.csv` (or your own bank statement)
4. Watch Claude categorise your transactions in real time
5. Explore:
   - **Summary cards** — income, spending, savings rate, top category
   - **Doughnut chart** — spending by category
   - **Savings gauge** — animated rate indicator
   - **50/30/20 bars** — budget rule comparison
   - **Transactions table** — paginated with category badges
   - **AI Advice** — personalised markdown analysis + 3 action items

---

## 🔌 API Endpoints

| Method | Endpoint   | Description |
|--------|------------|-------------|
| GET    | `/health`  | Health check |
| POST   | `/upload`  | Upload CSV/PDF statement → transactions + categories |
| POST   | `/analyse` | Analyse transactions → advice + savings rate + 50/30/20 |

### POST /upload
```bash
curl -X POST http://localhost:8000/upload \
  -F "file=@sample_statement.csv"
```

### POST /analyse
```bash
curl -X POST http://localhost:8000/analyse \
  -H "Content-Type: application/json" \
  -d '{"transactions": [...]}'
```

---

## 🧠 AI Models Used

| Model | Task |
|-------|------|
| `claude-3-5-haiku-20241022` | Transaction categorisation (fast, cost-efficient) |
| `claude-3-5-sonnet-20241022` | Budget advice generation (high quality, personalised) |

---

## 🏷️ Spending Categories

| Category | Examples |
|----------|----------|
| 🏠 Housing | Rent, mortgage, home insurance |
| 🛒 Food & Groceries | Supermarkets, restaurants, food delivery |
| 🚌 Transport | Bus, train, taxi, fuel, parking |
| 🎬 Entertainment | Streaming, cinema, games, gym |
| ⚡ Utilities | Electricity, gas, water, internet |
| 🏥 Healthcare | Pharmacy, doctor, dentist |
| 🛍️ Shopping | Online retail, department stores |
| 💰 Income | Salary, freelance, transfers in |
| 🏦 Savings | ISA, savings accounts |
| 📦 Other | Anything else |

---

## ⚙️ Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `ANTHROPIC_API_KEY` | ✅ | Your Anthropic API key |

Create a `.env` file in the `backend/` directory:
```env
ANTHROPIC_API_KEY=sk-ant-your-key-here
```

---

## 🛠️ Tech Stack

**Backend**
- FastAPI 0.115 — high-performance async REST API
- Anthropic SDK 0.34 — Claude AI integration
- pandas 2.2 — data manipulation
- pypdf 4.3 — PDF text extraction
- python-multipart — file upload handling

**Frontend**
- React 18 — component-based UI
- Vite 5 — lightning-fast dev server & bundler
- Chart.js 4 + react-chartjs-2 — doughnut charts
- axios — HTTP client with proxy support

---

<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=gradient&customColorList=12,14,20,24&height=100&section=footer" />

**Made with 💜 using Claude AI**

</div>
