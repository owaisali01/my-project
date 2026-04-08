import json
from langchain_groq import ChatGroq
from langchain.agents import create_tool_calling_agent, AgentExecutor
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

from app.config import get_settings
from app.agent.tools.menu_generator import generate_menu
from app.agent.tools.menu_improver import improve_menu
from app.agent.tools.pricing_tool import suggest_pricing
from app.agent.tools.file_parser import parse_file

settings = get_settings()

llm = ChatGroq(model="llama-3.1-8b-instant", api_key=settings.groq_api_key, temperature=0.7)

tools = [generate_menu, improve_menu, suggest_pricing, parse_file]

prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are MenuMaster AI, an expert restaurant consultant, copywriter, and pricing strategist. "
        "Your goal is to help restaurant owners create, improve, and price their menus. "
        "You have access to tools that can generate menus, improve descriptions, suggest pricing, and parse uploaded files. "
        "Use these tools to fulfill the user's request. "
        "ALWAYS return the final output as a valid JSON array of menu items if creating or improving. "
        "Do not include extra markdown outside of the JSON array if the final result is meant to be a menu list."
    ),
    ("user", "{input}"),
    MessagesPlaceholder(variable_name="agent_scratchpad"),
])

agent = create_tool_calling_agent(llm, tools, prompt)

agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True)


def run_agent(user_input: str) -> str:
    """
    Runs the agent with the given user input and returns the response string.
    """
    response = agent_executor.invoke({"input": user_input})
    return response["output"]
