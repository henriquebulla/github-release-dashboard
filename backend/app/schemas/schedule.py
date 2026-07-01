from datetime import date

from pydantic import BaseModel, ConfigDict


class PlannedItemBase(BaseModel):
    titulo: str
    descricao: str | None = None
    tipo: str = "feature"
    status: str = "planejado"


class PlannedItemCreate(PlannedItemBase):
    pass


class PlannedItemOut(PlannedItemBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


class ScheduledReleaseBase(BaseModel):
    system_id: int
    target_version: str
    data_prevista: date | None = None
    status: str = "planejado"


class ScheduledReleaseCreate(ScheduledReleaseBase):
    items: list[PlannedItemCreate] = []


class ScheduledReleaseOut(ScheduledReleaseBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    items: list[PlannedItemOut] = []
