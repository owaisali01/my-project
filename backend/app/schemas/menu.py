from pydantic import BaseModel
from typing import Optional, List
from uuid import UUID
from datetime import datetime


class MenuItemBase(BaseModel):
    name: str
    description: Optional[str] = None
    price: Optional[float] = None
    category: Optional[str] = None
    upsell: Optional[str] = None
    image_filename: Optional[str] = None
    tags: Optional[str] = None


class MenuItemCreate(MenuItemBase):
    pass


class MenuItemOut(MenuItemBase):
    id: UUID
    menu_id: UUID

    class Config:
        from_attributes = True


class MenuBase(BaseModel):
    title: str
    cuisine: str
    target_audience: Optional[str] = None
    price_range: Optional[str] = None


class MenuCreate(MenuBase):
    pass


class MenuOut(MenuBase):
    id: UUID
    user_id: UUID
    created_at: datetime
    items: List[MenuItemOut] = []

    class Config:
        from_attributes = True


class MenuListItem(MenuBase):
    id: UUID
    created_at: datetime
    item_count: int = 0

    class Config:
        from_attributes = True


# ---- Request Bodies ----

class GenerateMenuRequest(BaseModel):
    cuisine: str
    target_audience: str = "general"
    price_range: str = "medium"   # budget | medium | premium
    restaurant_name: Optional[str] = None
    special_notes: Optional[str] = None


class ImproveMenuRequest(BaseModel):
    items: List[MenuItemBase]
    cuisine: Optional[str] = None
    notes: Optional[str] = None
