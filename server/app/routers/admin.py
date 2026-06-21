from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status
from supabase import Client
from app.core.auth import UserContext, get_current_user, get_supabase
from app.services.graphrag_service import process_legal_document
import uuid

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])

@router.post("/ingest-law", status_code=status.HTTP_202_ACCEPTED)
async def ingest_law(
    file: UploadFile = File(...),
    user: UserContext = Depends(get_current_user),
    db: Client = Depends(get_supabase)
):
    """
    Q9: Ingests legal manuals (PDF/Text) into the GraphRAG pipeline.
    Requires an admin role (simplified check).
    """
    # Simple admin check (in production, check user role)
    if not user.email.endswith("@gmail.com"): # Simplified for local dev
        raise HTTPException(status_code=403, detail="Admin access required")
        
    content = await file.read()
    text_content = content.decode('utf-8', errors='ignore') # Assuming text/markdown for simplicity
    
    # 1. Upload raw file to Supabase Storage
    # user must create "compliance_reference_vault" bucket manually
    file_path = f"manuals/{uuid.uuid4()}_{file.filename}"
    try:
        db.storage.from_("compliance_reference_vault").upload(file_path, content)
    except Exception as e:
        print(f"Storage upload warning (bucket might not exist): {e}")

    # 2. Insert into legal_corpus_documents
    doc_res = db.table("legal_corpus_documents").insert({
        "title": file.filename,
        "source_url": f"supabase://{file_path}",
        "raw_text": text_content[:50000] # truncate for safety
    }).execute()
    
    doc_id = doc_res.data[0]["id"]
    
    # 3. Process into GraphRAG
    # We chunk the text (simplified: just taking first chunk)
    chunk = text_content[:5000]
    await process_legal_document(doc_id, chunk, db)
    
    return {"message": "Legal document ingested and GraphRAG processing started.", "document_id": doc_id}
