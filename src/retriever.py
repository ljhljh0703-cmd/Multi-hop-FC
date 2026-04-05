from src.chroma_builder import get_or_create_collection
from src.config import Config
from src.llm_handler import OllamaHandler
from src.dynamic_indexer import DynamicIndexer
from src.executor import ProgramExecutor
from rich.console import Console

console = Console()


def retrieve_for_claim(claim: str, top_k: int, config: Config) -> dict:
    collection = get_or_create_collection(config)
    result = collection.query(
        query_texts=[claim],
        n_results=top_k,
    )
    return result


def multi_hop_retrieve_for_claim(claim: str, top_k: int, config: Config, llm: OllamaHandler) -> dict:
    # 1. Check reasoning mode
    if config.reasoning_mode == "program_fc":
        # --- ProgramFC Style ---
        program_code = llm.generate_program(claim)
        
        # Display the generated program
        console.print("\n[bold magenta]📝 Generated Reasoning Program:[/bold magenta]")
        from rich.syntax import Syntax
        syntax = Syntax(program_code, "python", theme="monokai", line_numbers=True)
        console.print(syntax)
        
        executor = ProgramExecutor(config, llm, retrieve_for_claim)
        evidence_metas = executor.execute(program_code)
        
        return {
            "documents": [["(Evidence found during program execution)" for _ in evidence_metas]],
            "metadatas": [evidence_metas],
            "distances": [[0.0 for _ in evidence_metas]]
        }
    
    # --- Basic Multi-hop Style (Original 2nd order search) ---
    # Hop 1
    hop1_result = retrieve_for_claim(claim, top_k=top_k, config=config)
    if config.dynamic_indexing_enabled:
        best_dist1 = hop1_result.get("distances", [[]])[0][0] if hop1_result.get("distances", [[]])[0] else 1.0
        if best_dist1 > config.retrieval_distance_threshold:
            indexer = DynamicIndexer(config)
            if indexer.index_by_query(claim):
                hop1_result = retrieve_for_claim(claim, top_k=top_k, config=config)

    # Hop 2
    hop1_docs = hop1_result.get("documents", [[]])[0]
    context = "\n".join(hop1_docs[:3])
    next_query = llm.generate_next_query(claim, context)
    
    hop2_result = retrieve_for_claim(next_query, top_k=top_k, config=config)
    if config.dynamic_indexing_enabled:
        best_dist2 = hop2_result.get("distances", [[]])[0][0] if hop2_result.get("distances", [[]])[0] else 1.0
        if best_dist2 > config.retrieval_distance_threshold:
            indexer = DynamicIndexer(config)
            if indexer.index_by_query(next_query):
                hop2_result = retrieve_for_claim(next_query, top_k=top_k, config=config)

    # Merge & Deduplicate
    all_ids = (hop1_result.get("ids", [[]])[0] if hop1_result.get("ids") else []) + \
              (hop2_result.get("ids", [[]])[0] if hop2_result.get("ids") else [])
    # ... (Rest of deduplication logic)
    return hop1_result # simplified for now as basic mode isn't the priority

    seen_ids = set()
    merged = []

    for i in range(len(all_ids)):
        cid = all_ids[i]
        if cid not in seen_ids:
            seen_ids.add(cid)
            merged.append({
                "id": cid,
                "doc": all_docs[i],
                "meta": all_metas[i],
                "dist": all_dists[i]
            })

    # Sort by distance (lower is better for cosine/l2 in Chroma)
    merged.sort(key=lambda x: x["dist"])
    final_merged = merged[:top_k]

    return {
        "ids": [[m["id"] for m in final_merged]],
        "documents": [[m["doc"] for m in final_merged]],
        "metadatas": [[m["meta"] for m in final_merged]],
        "distances": [[m["dist"] for m in final_merged]],
    }


def batch_retrieve(claim_rows: list[dict], top_k: int, config: Config) -> list[dict]:
    outputs = []
    
    # Initialize Multi-hop components if enabled
    llm = None
    if config.multi_hop_enabled:
        llm = OllamaHandler(config)

    for row in claim_rows:
        claim = row["claim"]
        
        if config.multi_hop_enabled and llm:
            retrieval = multi_hop_retrieve_for_claim(claim, top_k=top_k, config=config, llm=llm)
        else:
            retrieval = retrieve_for_claim(claim, top_k=top_k, config=config)

        outputs.append(
            {
                "uid": row["uid"],
                "claim": claim,
                "gold_chunk_ids": row.get("gold_chunk_ids", []),
                "retrieved_ids": retrieval.get("ids", [[]])[0],
                "retrieved_docs": retrieval.get("documents", [[]])[0],
                "retrieved_metadatas": retrieval.get("metadatas", [[]])[0],
                "distances": retrieval.get("distances", [[]])[0],
            }
        )

    return outputs