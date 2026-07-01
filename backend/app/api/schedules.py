from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db import get_db
from app.models.schedule import PlannedItem, ScheduledRelease
from app.models.system import System
from app.schemas.schedule import (
    PlannedItemCreate,
    PlannedItemOut,
    ScheduledReleaseCreate,
    ScheduledReleaseOut,
)

router = APIRouter(prefix="/schedules", tags=["schedules"])


@router.get("", response_model=list[ScheduledReleaseOut])
def list_schedules(system_id: int | None = None, db: Session = Depends(get_db)):
    stmt = select(ScheduledRelease).options(selectinload(ScheduledRelease.items))
    if system_id is not None:
        stmt = stmt.where(ScheduledRelease.system_id == system_id)
    stmt = stmt.order_by(ScheduledRelease.target_version)
    return db.scalars(stmt).all()


@router.post("", response_model=ScheduledReleaseOut, status_code=201)
def create_schedule(payload: ScheduledReleaseCreate, db: Session = Depends(get_db)):
    if not db.get(System, payload.system_id):
        raise HTTPException(404, "Sistema nao encontrado.")
    release = ScheduledRelease(
        system_id=payload.system_id,
        target_version=payload.target_version,
        data_prevista=payload.data_prevista,
        status=payload.status,
        items=[PlannedItem(**i.model_dump()) for i in payload.items],
    )
    db.add(release)
    db.commit()
    db.refresh(release)
    return release


@router.get("/{schedule_id}", response_model=ScheduledReleaseOut)
def get_schedule(schedule_id: int, db: Session = Depends(get_db)):
    release = db.get(ScheduledRelease, schedule_id)
    if not release:
        raise HTTPException(404, "Agendamento nao encontrado.")
    return release


@router.delete("/{schedule_id}", status_code=204)
def delete_schedule(schedule_id: int, db: Session = Depends(get_db)):
    release = db.get(ScheduledRelease, schedule_id)
    if not release:
        raise HTTPException(404, "Agendamento nao encontrado.")
    db.delete(release)
    db.commit()


@router.post("/{schedule_id}/items", response_model=PlannedItemOut, status_code=201)
def add_item(schedule_id: int, payload: PlannedItemCreate, db: Session = Depends(get_db)):
    release = db.get(ScheduledRelease, schedule_id)
    if not release:
        raise HTTPException(404, "Agendamento nao encontrado.")
    item = PlannedItem(scheduled_release_id=schedule_id, **payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/items/{item_id}", status_code=204)
def delete_item(item_id: int, db: Session = Depends(get_db)):
    item = db.get(PlannedItem, item_id)
    if not item:
        raise HTTPException(404, "Item nao encontrado.")
    db.delete(item)
    db.commit()
