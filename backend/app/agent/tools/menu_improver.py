import json
from langchain_core.tools import tool
from langchain_groq import ChatGroq
from app.config import get_settings

settings = get_settings()
llm = ChatGroq(model="llama-3.1-8b-instant", api_key=settings.groq_api_key, temperature=0.7)

@tool
def improve_menu(current_items: str, cuisine: str = "general", notes: str = "") -> str:
    """
    Takes an existing list of menu items (as a JSON string or raw text) and improves them.
    Enhances names, writes mouth-watering descriptions, and adds upsell suggestions.
    Returns a JSON list of the optimized menu items.
    """
    prompt = f"""
    You are an expert restaurant copywriter and menu engineer.
    I will provide you with a list of existing menu items.
    Your task is to significantly improve them. Make the names more appealing, write compelling and mouth-watering descriptions, and suggest a profitable upsell for each.
    
    Cuisine/Style context: {cuisine}
    Additional Notes: {notes}
    
    Current Items:
    {current_items}

    Return ONLY a valid JSON array of objects. Each object must exactly match this structure:
    {{
        "name": "Improved Dish Name",
        "description": "Mouth-watering improved description...",
        "price": 0.0, // keep original price or estimate if missing
        "category": "Appetizers | Mains | Desserts | Drinks",
        "upsell": "Suggested pairing or add-on"
    }}
    """
    response = llm.invoke(prompt)
    content = response.content.strip()
    if content.startswith("```json"):
        content = content[7:-3].strip()
    return content
