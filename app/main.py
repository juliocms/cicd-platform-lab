from fastapi import Depends, FastAPI, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import Item
from app.schemas import ItemCreate, ItemRead, ItemUpdate

app = FastAPI(title="CI/CD Platform Lab", version=get_settings().app_version)
db_dependency = Depends(get_db)


def _item_name(item: Item) -> str:
    if get_settings().db_expand_contract_compat and item.legacy_title:
        return item.legacy_title
    return item.name


def _serialize(item: Item) -> ItemRead:
    return ItemRead(id=item.id, name=_item_name(item), description=item.description)


def _write_compat_name(item: Item, name: str) -> None:
    item.name = name
    if get_settings().db_expand_contract_compat:
        item.legacy_title = name


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/version")
def version() -> dict[str, str]:
    return {"version": get_settings().app_version}


@app.get("/features/preview")
def preview_feature() -> dict[str, str]:
    if not get_settings().enable_preview:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Feature disabled")
    return {"message": "Preview feature is enabled"}


@app.post("/items", response_model=ItemRead, status_code=status.HTTP_201_CREATED)
def create_item(payload: ItemCreate, db: Session = db_dependency) -> ItemRead:
    item = Item(name=payload.name, description=payload.description)
    if get_settings().db_expand_contract_compat:
        item.legacy_title = payload.name
    db.add(item)
    db.commit()
    db.refresh(item)
    return _serialize(item)


@app.get("/items", response_model=list[ItemRead])
def list_items(db: Session = db_dependency) -> list[ItemRead]:
    return [_serialize(item) for item in db.scalars(select(Item).order_by(Item.id))]


@app.get("/items/{item_id}", response_model=ItemRead)
def get_item(item_id: int, db: Session = db_dependency) -> ItemRead:
    item = db.get(Item, item_id)
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")
    return _serialize(item)


@app.put("/items/{item_id}", response_model=ItemRead)
def update_item(
    item_id: int,
    payload: ItemUpdate,
    db: Session = db_dependency,
) -> ItemRead:
    item = db.get(Item, item_id)
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")
    _write_compat_name(item, payload.name)
    item.description = payload.description
    db.commit()
    db.refresh(item)
    return _serialize(item)


@app.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(item_id: int, db: Session = db_dependency) -> Response:
    item = db.get(Item, item_id)
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")
    db.delete(item)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
