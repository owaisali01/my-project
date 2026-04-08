import json
from langchain_core.tools import tool
from langchain_groq import ChatGroq
from app.config import get_settings

settings = get_settings()
llm = ChatGroq(model="llama-3.1-8b-instant", api_key=settings.groq_api_key, temperature=0.7)

@tool
def generate_menu(cuisine: str, target_audience: str, price_range: str) -> str:
    """
    Generate a full restaurant menu from scratch based on cuisine, target audience, and price range.
    Returns a JSON list of menu items.
    """
    prompt = f"""
    You are an expert restaurant consultant and menu designer.
    Create a highly appealing menu for a {cuisine} restaurant.
    Target Audience: {target_audience}
    Price Range: {price_range}

    Return ONLY a valid JSON array of objects. Each object must exactly match this structure:
    {{
        "name": "Dish Name",
        "description": "Mouth-watering description of the dish...",
        "price": 15.99,
        "category": "Appetizers | Mains | Desserts | Drinks",
        "upsell": "Suggested pairing or add-on (e.g., 'Add seared scallops for $6')"
    }}
    Generate at least 8-10 diverse items across various categories.
    """
    response = llm.invoke(prompt)
    content = response.content.strip()
    # Strip markdown block if present
    if content.startswith("```json"):
        content = content[7:-3].strip()
    return content
