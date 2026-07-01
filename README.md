# GitHub Release Dashboard

Dashboard para fazer o **de/para** entre releases de vários sistemas usando as APIs do GitHub:

- Seleciona um sistema e um intervalo de releases (ex: `5.0.0` → `7.0.0`)
- Lista todos os **commits** entre as duas tags
- Faz o **diff do Swagger/OpenAPI** (endpoints novos/removidos/alterados e schemas)
- Detecta **filas/tópicos** (Kafka, RabbitMQ, SQS...) novos e removidos via regex configurável
- Permite **agendar releases futuras** (ex: `8.0.0`) com itens planejados (CNPJ alfanumérico, códigos de rejeição, etc.)

## Stack

- **Backend:** FastAPI + SQLAlchemy + MySQL (httpx para a API do GitHub)
- **Frontend:** React + Vite + TypeScript
- **Infra:** docker-compose (MySQL + backend + frontend)

## Como rodar

### Opção A — Local sem Docker (SQLite + dados mock) — para visualizar rápido

Não precisa de Docker, MySQL nem token do GitHub. Usa SQLite (arquivo `backend/dev.db`)
e dados fake. Já vem com os sistemas de exemplo *Pagamentos*, *Cadastro* e *Faturamento*.

```powershell
# 1ª vez: cria o venv e instala as deps (Python 3.10+)
py -3.14 -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
cd frontend; npm install; cd ..

# subir tudo
powershell -ExecutionPolicy Bypass -File run-local.ps1
```

O modo mock é ligado pelo `backend/.env` (`USE_MOCK=true`, `DATABASE_URL=sqlite:///./dev.db`).
Para usar GitHub de verdade com SQLite, coloque `USE_MOCK=false` e `GITHUB_TOKEN=...` nesse arquivo.

### Opção B — Docker (MySQL, produção)

```bash
cp backend/.env.example backend/.env   # ajuste GITHUB_TOKEN
export GITHUB_TOKEN=ghp_...            # ou defina no .env / ambiente
docker compose up --build
```

- Frontend: http://localhost:5173
- API (Swagger UI): http://localhost:8000/docs

### Rodar só o backend localmente

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Configuração por sistema

Ao cadastrar um sistema você informa:

| Campo | Exemplo | Descrição |
|-------|---------|-----------|
| `owner/repo` | `minha-org/servico-pagamentos` | repositório no GitHub |
| `tag_pattern` | `v{ver}` | como a versão vira tag (`v{ver}` → `v5.0.0`) |
| `swagger_path` | `src/main/resources/openapi.yaml` | caminho do contrato OpenAPI no repo |
| `queue_config` | JSON | `globs` + `patterns` (regex) para detectar filas/tópicos |

Se `queue_config` ficar vazio, é usada uma configuração padrão que cobre anotações
Spring (`@KafkaListener`, `@RabbitListener`) e propriedades comuns em YAML/properties.

## Endpoints principais

- `GET /systems` · `POST /systems` · `DELETE /systems/{id}`
- `GET /systems/{id}/tags` — lista tags do repo
- `GET /systems/{id}/compare?base=5.0.0&head=7.0.0` — o de/para completo
- `GET /schedules?system_id=` · `POST /schedules` · `DELETE /schedules/{id}`

## GitHub Enterprise

Defina `GITHUB_API_URL` (ex: `https://github.minhaempresa.com/api/v3`).
