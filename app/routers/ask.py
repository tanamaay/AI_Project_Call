from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from fastapi import Depends
import json

from app.core.database import get_db
from app.services.llm_service import LLMService
from app.services.rag_service import RAGService
from app.models.schemas import AskRequest, AskResponse, Citation

router = APIRouter()
llm_service = LLMService()
rag_service = RAGService()

@router.post("", response_model=AskResponse)
async def ask_question(
    request: AskRequest,
    db: Session = Depends(get_db)
):
    """Answer a question about the uploaded documents using RAG"""
    try:
        # Search for relevant chunks
        context_chunks = rag_service.search_documents(
            request.question,
            request.document_ids,
            top_k=5
        )
        
        if not context_chunks:
            return AskResponse(
                answer="I couldn't find relevant information in the uploaded documents to answer this question.",
                citations=[]
            )
        
        # Get answer from LLM
        result = llm_service.answer_question(request.question, context_chunks)
        answer = result.get("answer", "")
        
        # Extract citations from chunks
        citations = []
        seen_docs = set()
        for chunk in context_chunks[:3]:  # Top 3 citations
            doc_id = chunk.get("document_id")
            if doc_id and doc_id not in seen_docs:
                citations.append(Citation(
                    document_id=doc_id,
                    page=chunk.get("page"),
                    char_range={
                        "start": chunk.get("char_start", 0),
                        "end": chunk.get("char_end", 0)
                    } if chunk.get("char_start") else None,
                    text_snippet=chunk.get("text", "")[:200]
                ))
                seen_docs.add(doc_id)
        
        return AskResponse(
            answer=answer,
            citations=citations
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error answering question: {str(e)}")

@router.get("/stream")
async def ask_question_stream(
    question: str,
    document_ids: str = None,  # Comma-separated
    db: Session = Depends(get_db)
):
    """Stream answer tokens for a question"""
    doc_id_list = document_ids.split(",") if document_ids else None
    
    try:
        # Search for relevant chunks
        context_chunks = rag_service.search_documents(
            question,
            doc_id_list,
            top_k=5
        )
        
        async def generate():
            if not context_chunks:
                yield "data: " + json.dumps({"content": "I couldn't find relevant information in the uploaded documents."}) + "\n\n"
                return
            
            # Convert sync generator to async
            import asyncio
            stream = llm_service.answer_question_stream(question, context_chunks)
            for token in stream:
                yield f"data: {json.dumps({'content': token})}\n\n"
                await asyncio.sleep(0)  # Yield control
        
        return StreamingResponse(
            generate(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
            }
        )
        
    except Exception as e:
        async def error_stream():
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
        return StreamingResponse(error_stream(), media_type="text/event-stream")

