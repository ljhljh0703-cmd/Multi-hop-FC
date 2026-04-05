import os
import sys
from src.config import Config
from src.retriever import multi_hop_retrieve_for_claim
from src.llm_handler import OllamaHandler

# Add current directory to sys.path to allow imports from src
sys.path.append(os.path.abspath(os.curdir))

def run_comparison():
    """
    Compare multiple Ollama models on the same claim.
    """
    config = Config()
    models = ["llama3:latest", "deepseek-r1:8b"]
    
    print("="*80)
    print("   [Multi-hop Model Comparison Mode]   ")
    print(f"   Comparing: {', '.join(models)}")
    print("="*80)
    
    # Pre-initialize embedding model by running a dummy search
    print("\n* Initializing configuration and embedding model...")

    while True:
        claim = input("\nEnter a claim to compare (or 'q' to quit): ").strip()
        if not claim: continue
        if claim.lower() == 'q': break

        for model_name in models:
            print("\n" + "#"*30)
            print(f"### RUNNING MODEL: {model_name}")
            print("#"*30)
            
            try:
                # Initialize handler with specific model
                llm = OllamaHandler(config, model_override=model_name)
                
                # Run the retrieval
                result = multi_hop_retrieve_for_claim(claim, top_k=3, config=config, llm=llm)
                
                print(f"\n[{model_name} - Top Evidence Found]")
                for i, (doc, meta, dist) in enumerate(zip(result['documents'][0], result['metadatas'][0], result['distances'][0])):
                    title = meta.get('doc_title', 'Unknown')
                    print(f"RANK {i+1} | Score: {dist:.4f} | Source: {title}")
                    print(f"Content: {doc[:150]}...")
                    print("-" * 20)
            except Exception as e:
                print(f"\n[Error with {model_name}] {e}")

if __name__ == "__main__":
    if "HF_TOKEN" not in os.environ:
        os.environ["HF_TOKEN"] = "hf_dummy"
        
    run_comparison()
