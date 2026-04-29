from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.schemas import TemplateCreate, TemplateOut
from app.db import SessionLocal
from app.models.template import TaskTemplate


router = APIRouter()


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("", response_model=TemplateOut)
def create_template(payload: TemplateCreate, db: Session = Depends(get_db)) -> TemplateOut:
    existing = db.execute(select(TaskTemplate).where(TaskTemplate.name == payload.name)).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=409, detail="template name already exists")
    tpl = TaskTemplate(name=payload.name, description=payload.description, template_json=payload.template_json)
    db.add(tpl)
    db.commit()
    db.refresh(tpl)
    return TemplateOut.model_validate(tpl, from_attributes=True)


@router.get("", response_model=list[TemplateOut])
def list_templates(db: Session = Depends(get_db)) -> list[TemplateOut]:
    items = db.execute(select(TaskTemplate).order_by(TaskTemplate.created_at.desc())).scalars().all()
    return [TemplateOut.model_validate(t, from_attributes=True) for t in items]


@router.get("/{template_id}", response_model=TemplateOut)
def get_template(template_id: str, db: Session = Depends(get_db)) -> TemplateOut:
    tpl = db.get(TaskTemplate, template_id)
    if not tpl:
        raise HTTPException(status_code=404, detail="template not found")
    return TemplateOut.model_validate(tpl, from_attributes=True)
