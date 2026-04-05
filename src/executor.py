import re
from src.config import Config
from src.llm_handler import OllamaHandler
from src.dynamic_indexer import DynamicIndexer
from src.chroma_builder import get_or_create_collection
from rich.console import Console

console = Console()

class ProgramExecutor:
    def __init__(self, config: Config, llm: OllamaHandler, retriever_fn):
        self.config = config
        self.llm = llm
        self.retriever_fn = retriever_fn
        self.variables = {}
        self.all_evidence = []

    def execute(self, program_code: str):
        """
        Naive line-by-line interpreter for the generated reasoning program.
        """
        console.print("\n[bold yellow]🚀 Executing Reasoning Program...[/bold yellow]")
        
        lines = program_code.strip().split("\n")
        for line in lines:
            line = line.strip()
            if not line or line.startswith("def ") or line == "pass":
                continue
            
            # 1. Handle assignment: var = Function(...)
            match = re.match(r"(\w+)\s*=\s*(\w+)\((.*)\)", line)
            if match:
                var_name, func_name, args = match.groups()
                result = self._call_function(func_name, args)
                self.variables[var_name] = result
                console.print(f"  [step] {var_name} = {result}")
                continue
            
            # 2. Handle direct calls (like Predict)
            match = re.match(r"(\w+)\((.*)\)", line)
            if match:
                func_name, args = match.groups()
                self._call_function(func_name, args)

        return self.all_evidence

    def _call_function(self, func_name, args_str):
        # Substitute variables in args string (e.g., f"{answer_1} birthplace")
        processed_args = self._substitute_vars(args_str)
        
        if func_name == "Question":
            return self._handle_question(processed_args)
        elif func_name == "Verify":
            return self._handle_verify(processed_args)
        elif func_name == "Predict":
            return self._handle_predict(processed_args)
        return None

    def _substitute_vars(self, text):
        # Handle f-strings or simple variable usage
        # 1. Strip potential leading 'f"' from LLM-generated strings
        text = re.sub(r'^f["\']', '', text)
        text = text.strip().strip('"').strip("'")
        
        for var_name, value in self.variables.items():
            val_str = str(value)
            # Remove common "The answer is" clutter
            val_str = re.sub(r"^(The|An|A)\s+answer\s+is\s+", "", val_str, flags=re.IGNORECASE)
            val_str = re.sub(r"^Answer:\s*", "", val_str, flags=re.IGNORECASE)
            
            # Remove trailing periods
            if val_str.endswith("."):
                val_str = val_str[:-1]
                
            text = text.replace(f"{{{var_name}}}", val_str)
            text = text.replace(var_name, val_str) # fallback for non-fstrings
            
        return text.strip()

    def _handle_question(self, query):
        if "Unknown" in query or "Not mentioned" in query:
            console.print(f"  [skip] Skipping query with Unknown variable: '[red]{query}[/red]'")
            return "Unknown"

        console.print(f"  [Question] Exploring: '[cyan]{query}[/cyan]'")
        # 1. Retrieve documents for this sub-question
        results = self.retriever_fn(query, top_k=5, config=self.config)
        
        # 2. Check if we need dynamic indexing
        dist = results.get("distances", [[]])[0][0] if results.get("distances", [[]])[0] else 1.0
        top_title = ""
        if results.get("metadatas", [[]])[0]:
            top_title = results.get("metadatas", [[]])[0][0].get("title", "").lower()
            
        # [Title Guard] If query has a specific name but top_title doesn't have it, force fetch
        # This prevents "James Bond (Movie)" from blocking "Ian Fleming (Author)"
        words = query.split()
        proper_nouns = [w for w in words if w[0].isupper() and len(w) > 2]
        is_missing_subject = False
        if proper_nouns:
            # If none of the multi-word proper nouns are in title, it's likely a mismatch
            subject_found = any(p.lower() in top_title for p in proper_nouns)
            if not subject_found:
                is_missing_subject = True

        needs_fetch = dist > self.config.retrieval_distance_threshold or is_missing_subject
        
        if self.config.dynamic_indexing_enabled and needs_fetch:
            if is_missing_subject:
                console.print(f"  [title-mismatch] '{top_title}' doesn't match query subject. Forcing wiki fetch...")
            indexer = DynamicIndexer(self.config)
            if indexer.index_by_query(query):
                results = self.retriever_fn(query, top_k=5, config=self.config)

        # 3. Collect evidence
        docs = results.get("documents", [[]])[0]
        context = "\n".join(docs[:3])
        self.all_evidence.extend(results.get("metadatas", [[]])[0])
        
        # 4. Use QA model to get the short answer
        answer = self.llm.generate_answer(query, context)
        
        # AGGRESSIVE CLEANING
        # Remove common prefixes
        prefixes = [
            "Answer:", "The answer is", "The person is", "The developer is", 
            "The director is", "The author is", "The creator is", "He is", "She is"
        ]
        for p in prefixes:
            if answer.lower().startswith(p.lower()):
                answer = answer[len(p):].strip().strip(":").strip()
        
        answer = answer.strip().strip('"').strip("'")
        if answer.endswith("."):
            answer = answer[:-1]
            
        return answer

    def _handle_verify(self, statement):
        console.print(f"  [Verify] Validating: '[magenta]{statement}[/magenta]'")
        # Reuse Question logic to "verify" the statement via retrieval
        results = self.retriever_fn(statement, top_k=3, config=self.config)
        docs = results.get("documents", [[]])[0]
        context = "\n".join(docs)
        self.all_evidence.extend(results.get("metadatas", [[]])[0])
        
        # Ask LLM if the statement is True or False based on context
        response = self.llm.generate_answer(f"Is it true that {statement}", context)
        return "True" in response or "yes" in response.lower()

    def _handle_predict(self, logic):
        console.print(f"  [Predict] Final Decision: [bold green]{logic}[/bold green]")
        return logic
