from openai import OpenAI
from typing import Dict, List, Any, Optional
import json
from app.core.config import settings

class LLMService:
    def __init__(self):
        self.client = OpenAI(api_key=settings.api_key)
        self.model = settings.openai_model
        self.embedding_model = settings.embedding_model
    
    def extract_fields(self, text: str) -> Dict[str, Any]:
        """Extract structured fields from contract text"""
        prompt = f"""Extract the following structured information from this contract text. Return ONLY valid JSON, no markdown, no explanations.

Required fields:
- parties: array of objects with "name" and optional "role" (e.g., "Party A", "Client", "Vendor")
- effective_date: string date or null
- term: string describing contract duration or null
- governing_law: string or null
- payment_terms: string or null
- termination: string describing termination conditions or null
- auto_renewal: string describing auto-renewal terms or null
- confidentiality: string describing confidentiality terms or null
- indemnity: string describing indemnity terms or null
- liability_cap: object with "amount" (number) and "currency" (string) or null
- signatories: array of objects with "name" and optional "title"

Contract text:
{text[:15000]}

Return JSON in this exact format:
{{
  "parties": [{{"name": "...", "role": "..."}}],
  "effective_date": "...",
  "term": "...",
  "governing_law": "...",
  "payment_terms": "...",
  "termination": "...",
  "auto_renewal": "...",
  "confidentiality": "...",
  "indemnity": "...",
  "liability_cap": {{"amount": 0.0, "currency": "USD"}},
  "signatories": [{{"name": "...", "title": "..."}}]
}}"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a contract analysis expert. Extract structured data from contracts. Return only valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                response_format={"type": "json_object"}
            )
            
            result = json.loads(response.choices[0].message.content)
            return result
        except Exception as e:
            raise Exception(f"Error extracting fields: {str(e)}")
    
    def answer_question(self, question: str, context_chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Answer question using RAG with context chunks"""
        context_text = "\n\n---\n\n".join([
            f"[Document: {chunk.get('document_id', 'unknown')}, Page: {chunk.get('page', 'N/A')}]\n{chunk.get('text', '')}"
            for chunk in context_chunks
        ])
        
        prompt = f"""Answer the following question based ONLY on the provided contract excerpts. If the answer is not in the excerpts, say so.

Contract excerpts:
{context_text}

Question: {question}

Provide a clear, concise answer. Also identify which document and page(s) support your answer."""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a contract analysis assistant. Answer questions based only on the provided contract text. Cite your sources."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.2
            )
            
            answer = response.choices[0].message.content
            return {"answer": answer}
        except Exception as e:
            raise Exception(f"Error answering question: {str(e)}")
    
    def answer_question_stream(self, question: str, context_chunks: List[Dict[str, Any]]):
        """Stream answer tokens (synchronous generator)"""
        from typing import Generator
        context_text = "\n\n---\n\n".join([
            f"[Document: {chunk.get('document_id', 'unknown')}, Page: {chunk.get('page', 'N/A')}]\n{chunk.get('text', '')}"
            for chunk in context_chunks
        ])
        
        prompt = f"""Answer the following question based ONLY on the provided contract excerpts. If the answer is not in the excerpts, say so.

Contract excerpts:
{context_text}

Question: {question}

Provide a clear, concise answer."""

        try:
            stream = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a contract analysis assistant. Answer questions based only on the provided contract text."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.2,
                stream=True
            )
            
            for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        except Exception as e:
            yield f"Error: {str(e)}"
    
    def audit_contract(self, text: str, extracted_fields: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Detect risky clauses in contract"""
        prompt = f"""Analyze this contract for risky clauses. Check for:
1. Auto-renewal with less than 30 days notice
2. Unlimited liability clauses
3. Broad indemnity clauses
4. Unfavorable termination terms
5. Missing key protections

Extracted fields:
{json.dumps(extracted_fields, indent=2)}

Contract text (excerpt):
{text[:10000]}

For each finding, return a JSON object with a "findings" array. Each finding should have:
- severity: "high", "medium", or "low"
- category: string (e.g., "auto_renewal", "liability", "indemnity")
- description: string
- evidence: string (quote from contract)

Return ONLY valid JSON in this format:
{{
  "findings": [
    {{
      "severity": "high",
      "category": "auto_renewal",
      "description": "...",
      "evidence": "..."
    }}
  ]
}}"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a contract risk analyst. Identify risky clauses. Return only valid JSON array."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.2,
                response_format={"type": "json_object"}
            )
            
            result = json.loads(response.choices[0].message.content)
            findings = result.get("findings", [])
            
            # Additional programmatic checks
            findings.extend(LLMService._programmatic_checks(extracted_fields, text))
            
            return findings
        except Exception as e:
            # Fallback to programmatic checks only
            return LLMService._programmatic_checks(extracted_fields, text)
    
    @staticmethod
    def _programmatic_checks(extracted_fields: Dict[str, Any], text: str) -> List[Dict[str, Any]]:
        """Programmatic risk checks"""
        findings = []
        
        # Check auto-renewal
        auto_renewal = extracted_fields.get("auto_renewal", "").lower()
        if auto_renewal and ("30" in auto_renewal or "thirty" in auto_renewal):
            if any(term in auto_renewal for term in ["<30", "less than 30", "under 30"]):
                findings.append({
                    "severity": "high",
                    "category": "auto_renewal",
                    "description": "Auto-renewal with less than 30 days notice",
                    "evidence": auto_renewal[:200]
                })
        
        # Check liability cap
        liability_cap = extracted_fields.get("liability_cap")
        if not liability_cap or not liability_cap.get("amount"):
            if "unlimited" in text.lower() or "no limit" in text.lower():
                findings.append({
                    "severity": "high",
                    "category": "liability",
                    "description": "Unlimited liability detected",
                    "evidence": "No liability cap found or unlimited liability mentioned"
                })
        
        # Check indemnity
        indemnity = extracted_fields.get("indemnity", "").lower()
        if indemnity and ("any" in indemnity or "all" in indemnity) and len(indemnity) > 100:
            findings.append({
                "severity": "medium",
                "category": "indemnity",
                "description": "Broad indemnity clause detected",
                "evidence": indemnity[:200]
            })
        
        return findings
    
    def get_embeddings(self, text: str) -> List[float]:
        """Get embeddings for text"""
        try:
            response = self.client.embeddings.create(
                model=self.embedding_model,
                input=text
            )
            return response.data[0].embedding
        except Exception as e:
            raise Exception(f"Error getting embeddings: {str(e)}")

