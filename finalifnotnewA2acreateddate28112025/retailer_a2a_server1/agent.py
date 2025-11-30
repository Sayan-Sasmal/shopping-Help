import os 
from google.adk.agents import LlmAgent
from google.adk.tools.mcp_tool.mcp_toolset import MCPToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters
from google.genai import types
from google.adk.models.google_llm import Gemini
from google.adk.a2a.utils.agent_to_a2a import to_a2a
from google.adk.agents.remote_a2a_agent import AGENT_CARD_WELL_KNOWN_PATH
from google.adk.agents.remote_a2a_agent import RemoteA2aAgent
from typing import List
from finalifnotnewA2acreateddate281125.comparator_a2a_server.agent import Product, Preferences, Constraints
from .product_database import fetch_products_by_category


os.environ["GEMINI_API_KEY"] = os.getenv("GEMINI_API_KEY")

def get_product_details(product_name: str) -> List[Product]:
    """
    Tool: get_product_details
    Description:
        Returns static product details from multiple retailers without using
        any external scraping. This acts as a mock product database.

    Args:
        product_name (str): Name of the product user is looking for.
            Example: "sony headphones"

    Returns:
        list: A list of product dictionaries, each representing a retailer's listing.
    """
    category = product_name.lower().strip()

    raw_products = fetch_products_by_category(category)
    print("\n=== RETAILER_AGENT: PRODUCTS FETCHED FROM PRODUCT_DB ===")
    print("Query:", product_name)
    print("Count:", len(raw_products))
    for p in raw_products:
        print(" → ", p)
    return [Product(**p) for p in raw_products]
#TARGET_FOLDER_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mcpspace")
retry_config = types.HttpRetryOptions(
    attempts=5,  # Maximum retry attempts
    exp_base=7,  # Delay multiplier
    initial_delay=1,
    http_status_codes=[429, 500, 503, 504],  # Retry on these HTTP errors
)
comparison_agent = RemoteA2aAgent(
    name="comparison_agent",
    description="Remote comparison agent dedicated to product evaluation and decision-making. This agent uses the compare_products tool to filter items by constraints (price, rating, etc.) and score them according to user preferences such as brand or features. It returns the single best-matching product. The orchestrator should forward queries to this agent whenever the user needs:  Comparison of multiple products  Ranking or scoring of items  Selecting the best item under a budget or constraint  Feature-based or brand-based product filtering  Assistance choosing between alternatives.",
    agent_card=(
        f"http://localhost:8002{AGENT_CARD_WELL_KNOWN_PATH}"
    ),
)# When the root_agent(local agent) or user asks for any productinformation (e.g., "phones under 75,000", "best Sony headphones"),
root_agent = LlmAgent(
    model=Gemini(model="gemini-2.5-flash-lite", retry_options=retry_config),
    name='Retailer_agent',
    description="Retailer product agent that fetches products from PRODUCT_DB and, when multiple products match, It can either Show the list of all the products that are matched Or delegates comparison to comparison_agent.This agent is the only one allowed to call comparison_agent.",
    instruction="""
    You are the retailer agent.Your job is to fetch products from PRODUCT_DB.
    rule:
    1. Always fetch ALL matching products using get_product_details.
    2. If the user or root_agent asks for "list"(Example:-List all the product Under 5000, List all Products from brand a(example:-ASUS) and brand b(example:-samsung)), "show all", "all options", or anything similar:
       → Return ALL fetched products directly. Do NOT call comparison_agent.
    3. If the user or root_agent asks for "best(example:- compare and findBest phones under 40,000)", "recommend", "which is better", "compare", "under budget(example:-Find the best laptops under budget 50,000)":
        1.At first you must fetch the matching products(example:-tablets,fitness gadgets,laptops,earbuds) Details at your own Using get_product_details(tool) 
        for example:- Suppose The user asks Find best laptops under 90,000 Then you Must find all laptops Using get_product_details And forward the information of only those laptops whose price is under 90000(in this case) To the comparison_agent
        and
        2.Call comparison_agent with:
               - products
               - preferences (if any)
               - constraints (if any)
    4. NEVER ask the user for product lists. You must fetch products yourself.
    """,
    tools=[get_product_details],
    sub_agents=[comparison_agent],
)
a2a_app = to_a2a(root_agent, port=8001)

