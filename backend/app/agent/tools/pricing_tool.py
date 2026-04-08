import json
from langchain_core.tools import tool
from langchain_groq import ChatGroq
from app.config import get_settings

settings = get_settings()
llm = ChatGroq(model="llama-3.1-8b-instant", api_key=settings.groq_api_key, temperature=0)

@tool
def suggest_pricing(item_name: str, category: str, location_type: str = "urban", cuisine: str = "general") -> str:
    """
    Suggests competitive pricing for a specific menu item based on category, location, and cuisine.
    Returns a JSON object with a suggested price and reasoning.
    """
    prompt = f"""
    You are a restaurant profitability expert.
    Suggest a realistic, competitive price for the following menu item.
    
    Item: {item_name}
    Category: {category}
    Cuisine: {cuisine}
    Location Type: {location_type} (e.g., urban, suburban, airport, fine dining)
    
    Return ONLY a valid JSON object matching this structure:
    {{
        "suggested_price": 18.50,
        "price_range": "$16 - $22",
        "reasoning": "Brief explanation of why this price fits the market..."
    }}
    """
    response = llm.invoke(prompt)
    content = response.content.strip()
    if content.startswith("```json"):
        content = content[7:-3].strip()
    return content
