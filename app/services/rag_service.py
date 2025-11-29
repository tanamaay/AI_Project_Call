from typing import List, Dict, Any, Optional
import os
import json
import math
from app.services.llm_service import LLMService
from app.core.config import settings
from app.core.database import SessionLocal, Document

class RAGService:
    def __init__(self):
        self.llm_service = LLMService()
        self.chunk_size = 1000
        self.chunk_overlap = 200

    def chunk_text(self, text: str, document_id: str, page: Optional[int] = None) -> List[Dict[str, Any]]:
        """Split text into chunks with metadata"""
        chunks = []
        words = text.split()
        
        for i in range(0, len(words), self.chunk_size - self.chunk_overlap):
            chunk_words = words[i:i + self.chunk_size]
            chunk_text = " ".join(chunk_words)
            chunks.append({
                "document_id": document_id,
                "page": page,
                "text": chunk_text,
                "char_start": text.find(chunk_text),
                "char_end": text.find(chunk_text) + len(chunk_text)
            })
        
        return chunks

    def index_document(self, document_id: str, text: str):
        """Index document by creating chunks and embeddings"""
        pages = text.split("--- Page")
        chunks = []
        
        for page_text in pages:
            if not page_text.strip():
                continue
            page_num = None
            if "---" in page_text:
                parts = page_text.split("---", 1)
                if len(parts) > 1:
                    try:
                        page_num = int(parts[0].strip().split()[0])
                    except:
                        pass
                    page_text = parts[1]
            chunks.extend(self.chunk_text(page_text, document_id, page_num))
        
        enriched_chunks = []
        for chunk in chunks:
            try:
                embedding = self.llm_service.get_embeddings(chunk["text"][:4000])
                chunk["embedding"] = embedding
                enriched_chunks.append(chunk)
            except Exception as e:
                print(f"Embedding error for document {document_id}: {e}")
        
        if not enriched_chunks:
            enriched_chunks = chunks
        
        chunks_file = os.path.join(settings.embeddings_path, f"{document_id}_chunks.json")
        with open(chunks_file, 'w') as f:
            json.dump(enriched_chunks, f)
        
        return enriched_chunks

    @staticmethod
    def _cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
        if not vec_a or not vec_b or len(vec_a) != len(vec_b):
            return 0.0
        dot_product = sum(a * b for a, b in zip(vec_a, vec_b))
        norm_a = math.sqrt(sum(a * a for a in vec_a))
        norm_b = math.sqrt(sum(b * b for b in vec_b))
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return dot_product / (norm_a * norm_b)

    def search_documents(self, query: str, document_ids: Optional[List[str]] = None, top_k: int = 5) -> List[Dict[str, Any]]:
        """Search for relevant chunks and extract structured fields"""
        db = SessionLocal()
        try:
            if document_ids:
                documents = db.query(Document).filter(Document.id.in_(document_ids)).all()
            else:
                documents = db.query(Document).all()
            if not documents:
                return []

            all_chunks = []
            extracted_fields = {}  # store extracted fields from /extract
            
            for doc in documents:
                # Load structured extraction if available
                extract_file = os.path.join(settings.embeddings_path, f"{doc.id}_extracted.json")
                if os.path.exists(extract_file):
                    with open(extract_file, "r") as f:
                        extracted_fields[doc.id] = json.load(f)

                # Load chunks
                chunks_file = os.path.join(settings.embeddings_path, f"{doc.id}_chunks.json")
                if os.path.exists(chunks_file):
                    with open(chunks_file, 'r') as f:
                        chunks = json.load(f)
                        if not chunks or any("embedding" not in c for c in chunks):
                            if doc.text_content:
                                chunks = self.index_document(doc.id, doc.text_content)
                        all_chunks.extend(chunks)
                else:
                    if doc.text_content:
                        chunks = self.index_document(doc.id, doc.text_content)
                        all_chunks.extend(chunks)

            if not all_chunks:
                return []

            # Try embedding similarity
            scored_chunks = []
            try:
                query_embedding = self.llm_service.get_embeddings(query)
            except Exception:
                query_embedding = None

            if query_embedding:
                for chunk in all_chunks:
                    embedding = chunk.get("embedding")
                    if embedding:
                        score = self._cosine_similarity(query_embedding, embedding)
                        if score > 0:
                            scored_chunks.append((score, chunk))

            # Fallback keyword search
            if not scored_chunks:
                query_lower = query.lower()
                for chunk in all_chunks:
                    text_lower = chunk.get("text", "").lower()
                    score = sum(text_lower.count(word) for word in query_lower.split())
                    if query_lower in text_lower:
                        score += 5
                    if score > 0:
                        scored_chunks.append((score, chunk))

            scored_chunks.sort(reverse=True, key=lambda x: x[0])
            top_chunks = [chunk for _, chunk in scored_chunks[:top_k]]

            # Try structured extraction first
            for doc_id, fields in extracted_fields.items():
                if "confidentiality" in fields and "receiving party" in query.lower():
                    return [{"text": fields["confidentiality"], "document_id": doc_id}]
                if "termination" in fields and "termination" in query.lower():
                    return [{"text": fields["termination"], "document_id": doc_id}]

            if top_chunks:
                return top_chunks
            return all_chunks[:min(top_k, len(all_chunks))]

        finally:
            db.close()
