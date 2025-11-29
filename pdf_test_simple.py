"""
Simple Hindi/English script to test PDF extraction
PDF से output निकालने के लिए simple script
"""
import requests
import json
import sys
import os

BASE_URL = "http://localhost:8000"

def print_header(text):
    print("\n" + "="*60)
    print(f"  {text}")
    print("="*60)

def upload_pdf(pdf_path):
    """PDF upload करें"""
    print_header("PDF Upload कर रहे हैं...")
    
    if not os.path.exists(pdf_path):
        print(f"❌ Error: File नहीं मिली: {pdf_path}")
        print(f"   कृपया सही file path दें")
        return None
    
    try:
        with open(pdf_path, 'rb') as f:
            files = {'files': (os.path.basename(pdf_path), f, 'application/pdf')}
            response = requests.post(f"{BASE_URL}/ingest", files=files)
        
        if response.status_code == 200:
            result = response.json()
            doc_ids = result.get('document_ids', [])
            print(f"✅ Success! PDF upload हो गया")
            print(f"   Document IDs: {doc_ids}")
            return doc_ids[0] if doc_ids else None
        else:
            print(f"❌ Error: {response.status_code}")
            print(f"   {response.text}")
            return None
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

def extract_fields(doc_id):
    """Fields extract करें"""
    print_header("Contract Fields Extract कर रहे हैं...")
    
    try:
        response = requests.post(
            f"{BASE_URL}/extract",
            json={"document_id": doc_id}
        )
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Extraction Successful!")
            print("\n📄 Extracted Information:")
            print(f"   Parties: {len(data.get('parties', []))} found")
            for party in data.get('parties', []):
                print(f"      - {party.get('name')} ({party.get('role', 'N/A')})")
            
            print(f"\n   Effective Date: {data.get('effective_date', 'N/A')}")
            print(f"   Term: {data.get('term', 'N/A')}")
            print(f"   Governing Law: {data.get('governing_law', 'N/A')}")
            print(f"   Payment Terms: {data.get('payment_terms', 'N/A')}")
            
            liability = data.get('liability_cap')
            if liability:
                print(f"   Liability Cap: {liability.get('amount')} {liability.get('currency')}")
            
            print(f"\n   Signatories: {len(data.get('signatories', []))} found")
            for sig in data.get('signatories', []):
                print(f"      - {sig.get('name')} ({sig.get('title', 'N/A')})")
            
            print("\n📋 Full JSON Output:")
            print(json.dumps(data, indent=2, ensure_ascii=False))
            return data
        else:
            print(f"❌ Error: {response.status_code}")
            print(f"   {response.text}")
            return None
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

def ask_question(doc_id, question):
    """Question पूछें"""
    print_header(f"Question: '{question}'")
    
    try:
        response = requests.post(
            f"{BASE_URL}/ask",
            json={
                "question": question,
                "document_ids": [doc_id]
            }
        )
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Answer मिल गया!")
            print(f"\n💬 Answer:")
            print(f"   {result.get('answer', 'N/A')}")
            
            citations = result.get('citations', [])
            if citations:
                print(f"\n📚 Citations ({len(citations)}):")
                for i, cit in enumerate(citations, 1):
                    print(f"   {i}. Document: {cit.get('document_id')}, Page: {cit.get('page', 'N/A')}")
                    if cit.get('text_snippet'):
                        print(f"      Snippet: {cit.get('text_snippet')[:100]}...")
            
            return result
        else:
            print(f"❌ Error: {response.status_code}")
            print(f"   {response.text}")
            return None
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

def audit_document(doc_id):
    """Risk audit करें"""
    print_header("Risk Audit कर रहे हैं...")
    
    try:
        response = requests.post(
            f"{BASE_URL}/audit",
            json={"document_id": doc_id}
        )
        
        if response.status_code == 200:
            result = response.json()
            risk_score = result.get('risk_score', 0)
            findings = result.get('findings', [])
            
            print("✅ Audit Complete!")
            print(f"\n⚠️  Risk Score: {risk_score:.2f} (0.0 = Low, 1.0 = High)")
            print(f"   Findings: {len(findings)} issues found")
            
            if findings:
                print("\n🔍 Findings:")
                for i, finding in enumerate(findings, 1):
                    severity = finding.get('severity', 'unknown')
                    severity_emoji = "🔴" if severity == "high" else "🟡" if severity == "medium" else "🟢"
                    print(f"\n   {i}. {severity_emoji} [{severity.upper()}] {finding.get('category', 'N/A')}")
                    print(f"      Description: {finding.get('description', 'N/A')}")
                    print(f"      Evidence: {finding.get('evidence', 'N/A')[:150]}...")
            else:
                print("\n✅ No major risks found!")
            
            return result
        else:
            print(f"❌ Error: {response.status_code}")
            print(f"   {response.text}")
            return None
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

def main():
    print("\n" + "="*60)
    print("  Contract Intelligence API - PDF Test Script")
    print("  PDF से Output निकालने के लिए")
    print("="*60)
    
    # Check if PDF path provided
    if len(sys.argv) < 2:
        print("\n❌ Usage: python pdf_test_simple.py <path_to_pdf>")
        print("   Example: python pdf_test_simple.py contract.pdf")
        print("\n   या browser में जाएं: http://localhost:8000/docs")
        sys.exit(1)
    
    pdf_path = sys.argv[1]
    
    # Step 1: Upload PDF
    doc_id = upload_pdf(pdf_path)
    if not doc_id:
        print("\n❌ PDF upload fail हो गया। कृपया check करें:")
        print("   1. File path सही है?")
        print("   2. Docker container running है? (docker-compose ps)")
        print("   3. API accessible है? (http://localhost:8000/healthz)")
        sys.exit(1)
    
    # Step 2: Extract fields
    extract_fields(doc_id)
    
    # Step 3: Ask a question
    ask_question(doc_id, "What is the liability cap?")
    
    # Step 4: Audit
    audit_document(doc_id)
    
    print("\n" + "="*60)
    print("  ✅ सभी tests complete हो गए!")
    print("="*60)
    print("\n💡 Tips:")
    print("   - Browser में जाएं: http://localhost:8000/docs")
    print("   - और भी questions पूछें!")
    print("="*60 + "\n")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Cancelled by user")
    except requests.exceptions.ConnectionError:
        print("\n❌ Error: API से connect नहीं हो पाया")
        print("   कृपया check करें:")
        print("   1. Docker container running है? (docker-compose ps)")
        print("   2. http://localhost:8000/healthz check करें")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")


