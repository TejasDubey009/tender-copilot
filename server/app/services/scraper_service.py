import os
import json
from browser_use import Agent
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel

class ScrapedTender(BaseModel):
    title: str
    tender_id: str
    published_date: str
    closing_date: str
    pdf_url: str | None
    value_estimate: str | None

async def scrape_tenders(keyword: str) -> list[ScrapedTender]:
    """
    Q12: Vision-driven scraping using browser-use.
    Navigates to an Indian procurement portal (e.g. eprocure.gov.in) and extracts tenders based on the keyword.
    """
    # Initialize the LLM (Gemini 2.5 Flash as per master plan)
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        google_api_key=os.getenv("GEMINI_API_KEY")
    )

    # Define the visual scraping task
    task_prompt = f"""
    Go to https://eprocure.gov.in/eprocure/app.
    Find the "Search" or "Active Tenders" section.
    Search for the keyword: "{keyword}".
    Extract the top 3 active tenders from the results.
    Return the output strictly as a JSON array of objects with these keys:
    [
      {{"title": "...", "tender_id": "...", "published_date": "...", "closing_date": "...", "pdf_url": "...", "value_estimate": "..."}}
    ]
    """

    agent = Agent(
        task=task_prompt,
        llm=llm,
    )
    
    result = await agent.run()
    
    # Extract JSON from the agent's final answer
    try:
        # Simple extraction strategy: find first [ and last ]
        text = result.final_result()
        start = text.find('[')
        end = text.rfind(']') + 1
        if start != -1 and end != 0:
            json_str = text[start:end]
            data = json.loads(json_str)
            return [ScrapedTender(**item) for item in data]
        return []
    except Exception as e:
        print(f"Scraping parsing error: {e}")
        return []
