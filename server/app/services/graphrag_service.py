import os
import json
from supabase import Client
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel
from typing import List

class GraphNode(BaseModel):
    name: str
    type: str
    description: str

class GraphEdge(BaseModel):
    source: str
    target: str
    relationship: str

class ExtractedGraph(BaseModel):
    nodes: List[GraphNode]
    edges: List[GraphEdge]

async def process_legal_document(document_id: str, text_chunk: str, db: Client):
    """
    Q7: Extracts Graph nodes and edges from a legal document chunk using Gemini.
    Stores the extracted knowledge graph into Supabase for Eligibility X-Ray.
    """
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        google_api_key=os.getenv("GEMINI_API_KEY")
    )
    
    prompt = f"""
    You are a GraphRAG extraction engine for Indian Procurement Law.
    Extract the key legal entities (e.g., Clauses, Exemptions, Requirements, Documents) and their relationships from the following text.
    Return strictly JSON matching this structure:
    {{
      "nodes": [{{"name": "...", "type": "...", "description": "..."}}],
      "edges": [{{"source": "...", "target": "...", "relationship": "..."}}]
    }}
    
    Text:
    {text_chunk}
    """
    
    response = llm.invoke(prompt)
    try:
        content = response.content
        start = content.find('{')
        end = content.rfind('}') + 1
        data = json.loads(content[start:end])
        
        # Insert nodes
        for node in data.get("nodes", []):
            db.table("graph_nodes").upsert({
                "document_id": document_id,
                "entity_name": node["name"],
                "entity_type": node["type"],
                "description": node["description"]
            }, on_conflict="entity_name").execute()
            
        # Insert edges
        for edge in data.get("edges", []):
            # In a real app we'd look up the node IDs. For simplicity, we just store the names in this iteration.
            # Assuming schema allows entity names or we'll look them up:
            source_res = db.table("graph_nodes").select("id").eq("entity_name", edge["source"]).execute()
            target_res = db.table("graph_nodes").select("id").eq("entity_name", edge["target"]).execute()
            
            if source_res.data and target_res.data:
                db.table("graph_edges").upsert({
                    "source_node_id": source_res.data[0]["id"],
                    "target_node_id": target_res.data[0]["id"],
                    "relationship_type": edge["relationship"]
                }).execute()
                
    except Exception as e:
        print(f"Graph extraction error: {e}")
