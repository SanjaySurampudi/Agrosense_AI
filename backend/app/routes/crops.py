from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.core.security import require_roles
from app.database.connection import get_db
from app.models.crop_model import Crop
from app.models.user_model import User
from app.schemas.crop_schema import CropCreate, CropOut, CropUpdate
from app.services.audit_service import record_audit_log
from app.services.recommendation_service import get_typical_crop_soil_values

router = APIRouter(prefix="/api/crops", tags=["Crop Management"])


@router.get("/typical-values")
def get_typical_values(
    crop: str = Query(default="Maize"),
    soil_type: str = Query(default="Sandy"),
    db: Session = Depends(get_db),
):
    return get_typical_crop_soil_values(crop_name=crop, soil_type=soil_type, db=db)


@router.get("/", response_model=List[CropOut])
def list_crops(db: Session = Depends(get_db)):
    return db.query(Crop).order_by(Crop.is_core_crop.desc(), Crop.name.asc()).all()


@router.post("/", response_model=CropOut, status_code=status.HTTP_201_CREATED)
def create_crop(
    payload: CropCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("agri_officer", "admin")),
):
    existing = db.query(Crop).filter(Crop.name.ilike(payload.name.strip())).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Crop '{payload.name}' already exists.",
        )
    crop = Crop(**payload.model_dump(), is_core_crop=False)
    db.add(crop)
    db.commit()
    db.refresh(crop)
    record_audit_log(
        db,
        user=current_user,
        action="CREATE_CROP",
        resource=f"/api/crops/{crop.id}",
        status_code=201,
        detail=f"Created crop '{crop.name}' (N cap {crop.max_n} kg/ha)",
        request=request,
    )
    return crop


@router.put("/{crop_id}", response_model=CropOut)
def update_crop(
    crop_id: int,
    payload: CropUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("agri_officer", "admin")),
):
    crop = db.query(Crop).filter(Crop.id == crop_id).first()
    if not crop:
        raise HTTPException(status_code=404, detail="Crop not found")
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(crop, field, value)
    db.commit()
    db.refresh(crop)
    record_audit_log(
        db,
        user=current_user,
        action="UPDATE_CROP",
        resource=f"/api/crops/{crop_id}",
        status_code=200,
        detail=f"Updated crop '{crop.name}' fields: {', '.join(sorted(updates.keys()))}",
        request=request,
    )
    return crop


@router.delete("/{crop_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_crop(
    crop_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    crop = db.query(Crop).filter(Crop.id == crop_id).first()
    if not crop:
        raise HTTPException(status_code=404, detail="Crop not found")
    if crop.is_core_crop:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Core scope crops from the agronomic baseline cannot be deleted.",
        )
    crop_name = crop.name
    db.delete(crop)
    db.commit()
    record_audit_log(
        db,
        user=current_user,
        action="DELETE_CROP",
        resource=f"/api/crops/{crop_id}",
        status_code=200,
        detail=f"Deleted custom crop '{crop_name}'",
        request=request,
    )
    return None
