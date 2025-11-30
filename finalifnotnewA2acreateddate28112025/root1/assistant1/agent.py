from google.adk.agents.llm_agent import LlmAgent
from google.adk.agents.remote_a2a_agent import AGENT_CARD_WELL_KNOWN_PATH
from google.adk.agents.remote_a2a_agent import RemoteA2aAgent
from google.genai import types
from google.adk.models.google_llm import Gemini

import os
os.environ["GEMINI_API_KEY"] = os.getenv("GEMINI_API_KEY")
# Remote retailer agent through A2A
retry_config = types.HttpRetryOptions(
    attempts=5,  # Maximum retry attempts
    exp_base=7,  # Delay multiplier
    initial_delay=1,
    http_status_codes=[429, 500, 503, 504],  # Retry on these HTTP errors
)
retailer_agent = RemoteA2aAgent(
    name="retailer_agent",
    description="Remote Retailer Agent that fetches product data.",
    agent_card=(
        f"http://localhost:8001{AGENT_CARD_WELL_KNOWN_PATH}"
    ),
)
#Do remember user will not provide the list of products. User may ask To find out A list of products Or The best or optimal Option Among the list of products That you'll get from retailer_Agent . You must call retailer_agent To get the product details
# Principal Agent (Orchestrator)
root_agent= LlmAgent(
    model=Gemini(model="gemini-2.5-flash-lite", retry_options=retry_config),
    name="root_agent",
    description="Local orchestrator agent. It never performs comparison itself. It always delegates product-related queries to retailer_agent. Only retailer_agent is allowed to call comparison_agent.",
    instruction="""
        When the user asks for product suggestions(example:-suggest me the best one/two possble  tv under 34000), comparisons(example:-compare and find best laptop by ASUS with specifications(feature) 32gb RAM,WIFI-6,AMD Ryzen 7784hS etc.), rankings, or
        "best product under X(example :16000,340,26789,120000 etc.)", ALWAYS call the retailer_agent.
        when the user ask to list products(example:- List down all the phones under 70,000 ,List down all the T shirts under 600, Show me all the available options of Jeans, etc) according to the users need in that case must call retailer_agent.
        
        Do NOT ask the user to provide the list of products.  
        The retailer_agent is responsible for fetching products from the database.

        If the user's request contains filters (budget, rating, brand, features),
        forward that request to retailer_agent.
    """,
    sub_agents=[retailer_agent]
)

