from pydantic import BaseModel, ConfigDict


class SystemBase(BaseModel):
    nome: str
    owner: str
    repo: str
    tag_pattern: str = "v{ver}"
    swagger_service_path: str | None = None
    swagger_ui_path: str | None = None
    contract_paths: list[str] | None = None
    queue_config: dict | None = None


class SystemCreate(SystemBase):
    pass


class SystemUpdate(BaseModel):
    nome: str | None = None
    owner: str | None = None
    repo: str | None = None
    tag_pattern: str | None = None
    swagger_service_path: str | None = None
    swagger_ui_path: str | None = None
    contract_paths: list[str] | None = None
    queue_config: dict | None = None


class SystemOut(SystemBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
