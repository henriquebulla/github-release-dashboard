from datetime import datetime

from sqlalchemy import String, JSON, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class System(Base):
    __tablename__ = "systems"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(120), unique=True)
    owner: Mapped[str] = mapped_column(String(120))
    repo: Mapped[str] = mapped_column(String(120))

    # ex: "v{ver}" -> tag v5.0.0 ; "{ver}" -> tag 5.0.0
    tag_pattern: Mapped[str] = mapped_column(String(60), default="v{ver}")

    # caminho do Swagger/OpenAPI das APIs de SERVICO (opcional)
    swagger_service_path: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # caminho do Swagger/OpenAPI das APIs de UI / BFF (opcional)
    swagger_ui_path: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # arquivos de contrato de topicos/filas (AVRO, JSON schema, etc). Lista de paths/globs. (opcional)
    # ex: ["contracts/topics/*.avsc", "contracts/queues/*.json"]
    contract_paths: Mapped[list | None] = mapped_column(JSON, nullable=True)

    # config de deteccao de filas/topicos:
    # { "globs": ["**/application*.yml"], "patterns": ["@KafkaListener", "topics\\s*=\\s*\"([\\w.-]+)\""] }
    queue_config: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
