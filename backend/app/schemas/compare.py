from pydantic import BaseModel


class CommitInfo(BaseModel):
    sha: str
    message: str
    author: str | None = None
    date: str | None = None
    url: str | None = None


class SwaggerEndpointChange(BaseModel):
    method: str
    path: str
    change: str  # added | removed | modified
    details: list[str] = []


class SchemaFieldChange(BaseModel):
    """Mudanca em um campo/propriedade de um schema (DTO)."""
    field: str
    change: str  # added | removed | type_changed | required_changed | constraint_changed
    before: str | None = None
    after: str | None = None


class SchemaChange(BaseModel):
    name: str
    change: str  # added | removed | modified
    fields: list[SchemaFieldChange] = []


class SwaggerDiff(BaseModel):
    available: bool = False
    error: str | None = None
    added_paths: list[SwaggerEndpointChange] = []
    removed_paths: list[SwaggerEndpointChange] = []
    modified_paths: list[SwaggerEndpointChange] = []
    added_schemas: list[str] = []
    removed_schemas: list[str] = []
    # mudancas campo-a-campo nos schemas que existem em ambas as releases
    modified_schemas: list[SchemaChange] = []


class QueueChange(BaseModel):
    name: str
    kind: str  # topic | queue
    source_file: str | None = None
    detected_by: str  # code | config


class QueueDiff(BaseModel):
    added: list[QueueChange] = []
    removed: list[QueueChange] = []


class ContractFileChange(BaseModel):
    path: str
    change: str  # added | removed | modified
    diff: str | None = None  # diff unificado (para modificados)


class ContractDiff(BaseModel):
    available: bool = False
    error: str | None = None
    added: list[ContractFileChange] = []
    removed: list[ContractFileChange] = []
    modified: list[ContractFileChange] = []


class CompareResult(BaseModel):
    system: str
    base: str
    head: str
    base_ref: str
    head_ref: str
    total_commits: int
    commits: list[CommitInfo]
    swagger_service: SwaggerDiff
    swagger_ui: SwaggerDiff
    queues: QueueDiff
    contracts: ContractDiff
