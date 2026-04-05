import os
import sys
from src.config import Config
from src.retriever import multi_hop_retrieve_for_claim
from src.llm_handler import OllamaHandler

# Add current directory to sys.path to allow imports from src
sys.path.append(os.path.abspath(os.curdir))

def run_test():
    """
    Simple CLI to test the multi-hop retriever interactively.
    """
    # 1. Initialize config and handlers
    config = Config()
    llm = OllamaHandler(config)
    
    print("="*60)
    print("   [Multi-hop Retriever Interactive Test Mode]   ")
    print(f"   Model: {config.ollama_model} | Hops: {config.max_hops}")
    print("="*60)
    print("\n* Initializing... (Embedding model may take a moment loading)")

    while True:
        try:
            claim = input("\nEnter a claim to verify (or 'q' to quit): ").strip()
            if not claim:
                continue
            if claim.lower() == 'q':
                break

            print("\n" + ">" * 10 + " Processing Multi-hop Search " + "<" * 10)
            
            # Run the 2-hop retrieval
            result = multi_hop_retrieve_for_claim(claim, top_k=3, config=config, llm=llm)
            
            print("\n[ Final Top-3 Evidence Found ]")
            for i, (doc, meta, dist) in enumerate(zip(result['documents'][0], result['metadatas'][0], result['distances'][0])):
                title = meta.get('doc_title', 'Unknown')
                print(f"RANK {i+1} | Score: {dist:.4f} | Source: {title}")
                print(f"Content: {doc[:200]}...")
                print("-" * 40)
                
        except KeyboardInterrupt:
            print("\nExiting...")
            break
        except Exception as e:
            print(f"\n[Error] {e}")

if __name__ == "__main__":
    # Ensure a dummy token if not set, as required by src/config.py
    if "HF_TOKEN" not in os.environ:
        os.environ["HF_TOKEN"] = "hf_dummy"
        
    run_test()
