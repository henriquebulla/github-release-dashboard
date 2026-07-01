from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.system import System
from app.schemas.system import SystemCreate, SystemOut, SystemUpdate

router = APIRouter(prefix="/systems", tags=["systems"])


@router.get("", response_model=list[SystemOut])
def list_systems(db: Session = Depends(get_db)):
    return db.scalars(select(System).order_by(System.nome)).all()


@router.post("", response_model=SystemOut, status_code=201)
def create_system(payload: SystemCreate, db: Session = Depends(get_db)):
    exists = db.scalar(select(System).where(System.nome == payload.nome))
    if exists:
        raise HTTPException(409, "Ja existe um sistema com esse nome.")
    system = System(**payload.model_dump())
    db.add(system)
    db.commit()
    db.refresh(system)
    return system


@router.get("/{system_id}", response_model=SystemOut)
def get_system(system_id: int, db: Session = Depends(get_db)):
    system = db.get(System, system_id)
    if not system:
        raise HTTPException(404, "Sistema nao encontrado.")
    return system


@router.put("/{system_id}", response_model=SystemOut)
def update_system(system_id: int, payload: SystemUpdate, db: Session = Depends(get_db)):
    system = db.get(System, system_id)
    if not system:
        raise HTTPException(404, "Sistema nao encontrado.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(system, k, v)
    db.commit()
    db.refresh(system)
    return system


@router.delete("/{system_id}", status_code=204)
def delete_system(system_id: int, db: Session = Depends(get_db)):
    system = db.get(System, system_id)
    if not system:
        raise HTTPException(404, "Sistema nao encontrado.")
    db.delete(system)
    db.commit()
