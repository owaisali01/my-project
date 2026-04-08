import os
import json
import uuid
import re
import io
import zipfile
from typing import List, Optional
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from fastapi.responses import Response, StreamingResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.menu import Menu, MenuItem
from app.schemas.menu import (
    MenuOut, MenuListItem, GenerateMenuRequest, ImproveMenuRequest, MenuItemCreate, MenuItemBase, MenuItemOut
)
from app.utils.auth import get_current_user
from app.config import get_settings
from app.agent.agent import run_agent
from app.utils.pdf_export import generate_pdf
from app.utils.excel_export import generate_excel

settings = get_settings()
router = APIRouter(prefix="/api/menu", tags=["Menu"])

class ExportRequest(BaseModel):
    item_ids: Optional[List[uuid.UUID]] = None

def extract_json_array(text: str) -> str:
    match = re.search(r'\[.*\]', text, re.DOTALL)
    return match.group(0) if match else text


@router.post("/generate", response_model=MenuOut)
def generate_menu_endpoint(
    request: GenerateMenuRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Generates a new menu using the AI agent, saves it to the DB, and returns it.
    """
    from app.agent.tools.menu_generator import generate_menu
    
    # Bypass heavy agent executor to save tokens
    agent_output = generate_menu.invoke({
        "cuisine": request.cuisine,
        "target_audience": request.target_audience,
        "price_range": request.price_range
    })
    
    try:
        items_data = json.loads(extract_json_array(agent_output))
    except Exception as e:
        print("JSON PARSE ERROR:", e)
        print("AGENT OUTPUT WAS:", agent_output)
        raise HTTPException(status_code=500, detail="Failed to parse AI response into JSON")

    # Save to DB
    title = request.restaurant_name or f"{request.cuisine} Menu"
    new_menu = Menu(
        user_id=current_user.id,
        title=title,
        cuisine=request.cuisine,
        target_audience=request.target_audience,
        price_range=request.price_range
    )
    db.add(new_menu)
    db.commit()
    db.refresh(new_menu)

    for item_data in items_data:
        new_item = MenuItem(
            menu_id=new_menu.id,
            name=item_data.get("name", "Unknown Dish"),
            description=item_data.get("description", ""),
            price=item_data.get("price", 0.0),
            category=item_data.get("category", "Main"),
            upsell=item_data.get("upsell", "")
        )
        db.add(new_item)
    
    db.commit()
    db.refresh(new_menu)
    
    return new_menu


@router.post("/improve", response_model=MenuOut)
def improve_menu_endpoint(
    request: ImproveMenuRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Takes an existing list of items and uses the AI agent to improve them.
    Saves as a new menu.
    """
    items_json_str = json.dumps([item.model_dump() for item in request.items])
    
    from app.agent.tools.menu_improver import improve_menu
    
    # Bypass heavy agent executor
    agent_output = improve_menu.invoke({
        "current_items": items_json_str,
        "cuisine": request.cuisine or "General",
        "notes": request.notes or "Make it sound delicious."
    })
    
    try:
        improved_items_data = json.loads(extract_json_array(agent_output))
    except Exception:
        raise HTTPException(status_code=500, detail="Failed to parse AI response into JSON")

    title = f"Improved: {request.cuisine or 'Menu'}"
    new_menu = Menu(
        user_id=current_user.id,
        title=title,
        cuisine=request.cuisine or "General"
    )
    db.add(new_menu)
    db.commit()
    db.refresh(new_menu)

    for item_data in improved_items_data:
        new_item = MenuItem(
            menu_id=new_menu.id,
            name=item_data.get("name", "Unknown Dish"),
            description=item_data.get("description", ""),
            price=item_data.get("price", 0.0),
            category=item_data.get("category", "Main"),
            upsell=item_data.get("upsell", "")
        )
        db.add(new_item)
        
    db.commit()
    db.refresh(new_menu)
    return new_menu


@router.post("/upload", response_model=MenuOut)
def upload_and_parse_endpoint(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Upload a PDF, Excel, or TXT file. The agent parses it and returns an improved, categorized menu.
    """
    os.makedirs(settings.upload_dir, exist_ok=True)
    file_path = os.path.join(settings.upload_dir, f"{uuid.uuid4()}_{file.filename}")
    
    with open(file_path, "wb") as f:
        f.write(file.file.read())
        
    from app.agent.tools.file_parser import parse_file
    from app.agent.tools.menu_improver import improve_menu
    
    extracted_text = parse_file.invoke({"file_path": file_path})
    agent_output = improve_menu.invoke({
        "current_items": extracted_text,
        "cuisine": "General",
        "notes": "Format as an attractive categorized menu and improve descriptions. Return ONLY a JSON array."
    })
    
    # Clean up file
    if os.path.exists(file_path):
        os.remove(file_path)
        
    try:
        items_data = json.loads(extract_json_array(agent_output))
    except Exception:
        raise HTTPException(status_code=500, detail="Failed to parse AI response into JSON. Check agent logs.")

    new_menu = Menu(
        user_id=current_user.id,
        title=f"Parsed from: {file.filename}",
        cuisine="Mixed / Uploaded"
    )
    db.add(new_menu)
    db.commit()
    db.refresh(new_menu)

    for item_data in items_data:
        new_item = MenuItem(
            menu_id=new_menu.id,
            name=item_data.get("name", "Unknown Dish"),
            description=item_data.get("description", ""),
            price=item_data.get("price", 0.0),
            category=item_data.get("category", "Main"),
            upsell=item_data.get("upsell", "")
        )
        db.add(new_item)
        
    db.commit()
    db.refresh(new_menu)
    return new_menu


@router.get("/", response_model=List[MenuListItem])
def list_menus(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    menus = db.query(Menu).filter(Menu.user_id == current_user.id).order_by(Menu.created_at.desc()).all()
    
    result = []
    for m in menus:
        m_dict = {
            "id": m.id,
            "title": m.title,
            "cuisine": m.cuisine,
            "target_audience": m.target_audience,
            "price_range": m.price_range,
            "created_at": m.created_at,
            "item_count": len(m.items)
        }
        result.append(MenuListItem(**m_dict))
    return result


@router.get("/{menu_id}", response_model=MenuOut)
def get_menu(
    menu_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    menu = db.query(Menu).filter(Menu.id == menu_id, Menu.user_id == current_user.id).first()
    if not menu:
        raise HTTPException(status_code=404, detail="Menu not found")
    return menu


@router.put("/item/{item_id}", response_model=MenuItemOut)
def update_menu_item(
    item_id: uuid.UUID,
    request: MenuItemBase,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    item = db.query(MenuItem).join(Menu).filter(MenuItem.id == item_id, Menu.user_id == current_user.id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
        
    item.name = request.name
    item.description = request.description
    item.price = request.price
    item.category = request.category
    item.upsell = request.upsell
    if hasattr(request, "tags"):
        item.tags = request.tags
        
    db.commit()
    db.refresh(item)
    return item


@router.post("/item/{item_id}/image", response_model=MenuItemOut)
def upload_item_image(
    item_id: uuid.UUID,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    item = db.query(MenuItem).join(Menu).filter(MenuItem.id == item_id, Menu.user_id == current_user.id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    os.makedirs(settings.upload_dir, exist_ok=True)
    filename = f"{uuid.uuid4()}_{file.filename}"
    file_path = os.path.join(settings.upload_dir, filename)
    with open(file_path, "wb") as f:
        f.write(file.file.read())
        
    item.image_filename = filename
    db.commit()
    db.refresh(item)
    return item


def create_zip_response(doc_bytes, doc_filename, items_to_export):
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(doc_filename, doc_bytes)
        
        for item in items_to_export:
            if getattr(item, "image_filename", None):
                file_path = os.path.join(settings.upload_dir, item.image_filename)
                if os.path.exists(file_path):
                    zf.write(file_path, arcname=f"processed/media/{item.image_filename}")
                    
    zip_buffer.seek(0)
    return StreamingResponse(
        zip_buffer,
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="menu_export.zip"'}
    )


@router.post("/{menu_id}/export/pdf")
def export_menu_pdf(
    menu_id: uuid.UUID,
    request: ExportRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    menu = db.query(Menu).filter(Menu.id == menu_id, Menu.user_id == current_user.id).first()
    if not menu:
        raise HTTPException(status_code=404, detail="Menu not found")
        
    items_to_export = [i for i in menu.items if not request.item_ids or i.id in request.item_ids]
    
    menu_out = MenuOut.model_validate(menu)
    menu_out.items = [MenuItemOut.model_validate(i) for i in items_to_export]
    
    pdf_bytes = generate_pdf(menu_out)
    return create_zip_response(pdf_bytes, f"menu_{menu_id}.pdf", items_to_export)


@router.post("/{menu_id}/export/excel")
def export_menu_excel(
    menu_id: uuid.UUID,
    request: ExportRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    menu = db.query(Menu).filter(Menu.id == menu_id, Menu.user_id == current_user.id).first()
    if not menu:
        raise HTTPException(status_code=404, detail="Menu not found")
    
    items_to_export = [i for i in menu.items if not request.item_ids or i.id in request.item_ids]
    
    menu_out = MenuOut.model_validate(menu)
    menu_out.items = [MenuItemOut.model_validate(i) for i in items_to_export]
    
    excel_bytes = generate_excel(menu_out)
    return create_zip_response(excel_bytes, f"menu_{menu_id}.xlsx", items_to_export)
