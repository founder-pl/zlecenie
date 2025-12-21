# 🏢 Zlecenie.net

> **Gdzie zlecenie staje się umową**

Portal B2B/B2C łączący zleceniodawców z wykonawcami, z systemem escrow i weryfikacją firm.

![License](https://img.shields.io/badge/license-MIT-green)
![Python](https://img.shields.io/badge/python-3.12-blue)
![React](https://img.shields.io/badge/react-18-cyan)
![Docker](https://img.shields.io/badge/docker-ready-blue)

## ✨ Funkcjonalności

- 🔐 **System Escrow** - bezpieczne płatności z depozytem i milestone'ami
- ✅ **Weryfikacja firm** - automatyczna przez REGON/KRS
- 🤖 **AI-powered** - inteligentne formularze, kategoryzacja, quality scoring
- 📊 **Quality Score** - ocena jakości ogłoszeń (0-100)
- 🏢 **B2B/B2C** - filtrowanie po typie użytkownika
- 💳 **Stripe** - płatności online i success fee
- 📧 **Powiadomienia** - email i push

## 🚀 Szybki start

### Wymagania
- Docker & Docker Compose
- Git

### Instalacja

```bash
# Klonuj repozytorium
git clone https://github.com/your-org/zlecenie.net.git
cd zlecenie.net

# Skopiuj i uzupełnij konfigurację
cp .env.example .env
# Edytuj .env i dodaj klucze API

# Uruchom
make dev
```

Aplikacja dostępna pod:
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Adminer (DB)**: http://localhost:8080
- **Mailhog (email)**: http://localhost:8025

## 📁 Struktura projektu

```
zlecenie.net/
├── backend/                 # FastAPI Python
│   ├── app/
│   │   ├── api/v1/         # REST endpoints
│   │   ├── core/           # Config, security, database
│   │   ├── models/         # SQLAlchemy models
│   │   ├── schemas/        # Pydantic schemas
│   │   ├── services/       # Business logic (AI, Escrow, Verification)
│   │   └── tasks/          # Celery background tasks
│   └── tests/              # Pytest tests
├── frontend/               # React + Vite + TypeScript
│   └── src/
│       ├── api/            # API client
│       ├── components/     # React components
│       ├── pages/          # Page components
│       ├── stores/         # Zustand stores
│       └── types/          # TypeScript types
├── nginx/                  # Reverse proxy config
├── scripts/                # Database init, deploy scripts
├── cli/                    # Command-line client
├── docker-compose.yml      # Docker orchestration
└── Makefile               # Development commands
```

## 🛠 Komendy

```bash
make help           # Pokaż wszystkie komendy
make dev            # Uruchom środowisko developerskie
make logs           # Pokaż logi
make test           # Uruchom testy
make shell          # Shell w kontenerze backend
make shell-db       # PostgreSQL shell
make cli            # Interaktywny klient CLI
```

## 🔌 API

### Endpointy

| Method | Endpoint | Opis |
|--------|----------|------|
| POST | `/api/v1/auth/register` | Rejestracja |
| POST | `/api/v1/auth/login` | Logowanie |
| GET | `/api/v1/orders` | Lista zleceń |
| POST | `/api/v1/orders` | Utwórz zlecenie |
| GET | `/api/v1/orders/{id}` | Szczegóły zlecenia |
| POST | `/api/v1/offers/{order_id}` | Złóż ofertę |
| POST | `/api/v1/escrow/fund` | Wpłać depozyt |

Pełna dokumentacja: http://localhost:8000/docs

### CLI Client

```bash
# Instalacja
pip install httpx rich typer prompt_toolkit

# Uruchomienie
python cli/zlecenie-cli.py

# Lub z DSL
zlecenie> login jan@example.com
zlecenie> orders list --category=it --limit=10
zlecenie> order create "Potrzebuję strony WWW" --budget=5000
zlecenie> offer 123 --price=4500 --message="Chętnie zrealizuję"
```

## 🔒 Bezpieczeństwo

- JWT authentication (access + refresh tokens)
- Password hashing (bcrypt)
- Rate limiting (nginx + slowapi)
- CORS configuration
- SQL injection protection (SQLAlchemy ORM)
- XSS protection (React + CSP headers)

## 🧪 Testy

```bash
# Wszystkie testy
make test

# Z coverage
make test-cov

# Konkretny plik
docker-compose exec backend pytest tests/test_auth.py -v
```

## 📦 Deploy

```bash
# Build produkcyjny
make prod-build

# Deploy
make prod-deploy
```

## 🔧 Konfiguracja

Wszystkie zmienne środowiskowe w `.env.example`:

| Zmienna | Opis |
|---------|------|
| `DATABASE_URL` | PostgreSQL connection string |
| `REDIS_URL` | Redis connection string |
| `SECRET_KEY` | JWT secret (min 32 chars) |
| `STRIPE_SECRET_KEY` | Stripe API key |
| `ANTHROPIC_API_KEY` | Claude AI API key |
| `REGON_API_KEY` | Polish REGON API key |

## 📄 Licencja

MIT License - zobacz [LICENSE](LICENSE)

## 🤝 Kontakt

- Email: kontakt@zlecenie.net
- GitHub Issues: [Zgłoś problem](https://github.com/your-org/zlecenie.net/issues)
