import os
from supabase import Client
from langchain_google_genai import ChatGoogleGenerativeAI

async def evaluate_eligibility(tender_id: str, company_data: dict, db: Client) -> dict:
    """
    Q8: The Eligibility X-Ray Engine.
    Cross-references tender requirements with Company Vault data and queries
    the GraphRAG knowledge base for legal loopholes or exemptions.
    """
    # 1. Fetch relevant legal nodes from the graph (simplified: fetch all MSME exemptions for now)
    graph_res = db.table("graph_nodes").select("entity_name, description").ilike("entity_name", "%exemption%").execute()
    legal_context = "\n".join([f"- {n['entity_name']}: {n['description']}" for n in graph_res.data])

    # 2. Use Gemini to perform the eligibility reasoning
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        google_api_key=os.getenv("GEMINI_API_KEY")
    )
    
    prompt = f"""
    You are the Tender Co-Pilot Eligibility X-Ray Engine.
    Evaluate if this company is eligible for the tender, and find any legal exemptions they can use.
    
    Company Profile (Vault Data):
    {company_data}
    
    Tender ID:
    {tender_id}
    
    Indian Procurement Law Context (GraphRAG):
    {legal_context}
    
    Return a JSON response:
    {{
      "is_eligible": boolean,
      "missing_requirements": ["..."],
      "applicable_exemptions": ["..."],
      "analysis": "..."
    }}
    """
    
    response = llm.invoke(prompt)
    try:
        content = response.content
        start = content.find('{')
        end = content.rfind('}') + 1
        import json
        return json.loads(content[start:end])
    except Exception:
        return {"error": "Failed to parse X-Ray analysis."}
