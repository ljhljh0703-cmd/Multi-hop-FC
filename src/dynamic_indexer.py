import requests
from src.config import Config
from src.wiki_matcher import fetch_wikipedia_page
from src.chunker import run_chunking
from src.chroma_builder import upsert_chunks

class DynamicIndexer:
    def __init__(self, config: Config):
        self.config = config

    def index_by_query(self, query: str) -> bool:
        """
        Search for a query on Wikipedia, fetch multiple pages (Top-3), 
        and index them into ChromaDB.
        Returns True if something was indexed, False otherwise.
        """
        from src.wiki_matcher import fetch_multiple_wikipedia_pages
        
        print(f"  [dynamic-indexer] Triggered fetch for query: '{query}'")
        
        # 1. Fetch Top-3 from Wikipedia
        docs = fetch_multiple_wikipedia_pages(query, self.config, limit=3, verbose=True)
        
        if not docs:
            print(f"  [dynamic-indexer] No Wikipedia pages found for: '{query}'")
            return False
            
        indexed_any = False
        for doc in docs:
            title = doc.get("doc_title")
            print(f"  [dynamic-indexer] Processing page: '{title}' (ID: {doc.get('doc_id')})")
            
            # 2. Chunk the document
            chunks = run_chunking([doc], self.config)
            
            if not chunks:
                print(f"  [dynamic-indexer] No chunks generated for: '{title}'")
                continue
                
            # 3. Upsert into ChromaDB
            upsert_chunks(chunks, self.config)
            print(f"  [dynamic-indexer] Successfully indexed '{title}'")
            indexed_any = True
            
        return indexed_any
