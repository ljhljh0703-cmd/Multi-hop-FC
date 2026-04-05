import json
import re
import requests
from rich.console import Console
from src.config import Config

console = Console()

class OllamaHandler:
    def __init__(self, config: Config, model_override: str = None):
        self.config = config
        self.model = model_override if model_override else config.ollama_model

    def _clean_response(self, text: str) -> str:
        """
        Remove <think>...</think> tags and print them to console for transparency.
        """
        # Extract and print thinking process
        thinking = re.findall(r"<think>(.*?)</think>", text, flags=re.DOTALL)
        if thinking:
            console.print(f"\n[bold cyan]🤔 {self.model}'s Reasoning Process:[/bold cyan]")
            for t in thinking:
                indented = "\n".join([f"    | [italic gray]{line}[/italic gray]" for line in t.strip().split("\n")])
                console.print(indented)
            console.print("[bold cyan]" + "-" * 50 + "[/bold cyan]")

        # Remove deepseek <think> tags for the final query
        text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
        # Clean whitespace and quotes
        text = text.strip().strip('"').strip("'")
        
        # Take the last non-empty line as the result
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        if lines:
            for line in reversed(lines):
                if len(line) < 50:
                    return line
            return lines[-1]
        return text

    def generate_program(self, claim: str) -> str:
        """
        Generate a Python reasoning program for the claim (Planner).
        Uses few-shot examples to guide the model.
        """
        # Prioritize the instance model (e.g. from compare_models.py) over global config
        planner_model = self.model
        
        prompt = f"""
Given a claim, generate a Python function named `program()` that uses sub-tasks to verify the claim.
Sub-tasks available:
- `answer_n = Question("...")`: To find a specific piece of information.
- `fact_n = Verify("...")`: To check a claim against collected information.
- `label = Predict(fact_1 and fact_2)`: To make the final decision.

**IMPORTANT RULES:**
1. Be explicit: If comparing birthplaces of two people, you MUST have questions to find each person's birthplace separately before verifying.
2. Resolve Countries: If the claim mentions a 'country' or 'nation', you MUST first find the city/location and then ask a separate question: "In which country is {{location}}?" to get the country name.
3. Parallel Reasoning: Break down complex claims into at least 3-4 sub-questions.
4. Clean variables: Use logical variable names like `answer_1`, `fact_1`.

Example: "The discoverer of Radium was born in a country that borders Germany."
def program():
    answer_1 = Question("Who discovered radium?")
    answer_2 = Question(f"Where was {{answer_1}} born?")
    answer_3 = Question(f"In which country is {{answer_2}} located?")
    fact_1 = Verify(f"{{answer_3}} shares a land border with Germany.")
    label = Predict(fact_1)

Example: "The director of Interstellar was born in London."
def program():
    answer_1 = Question("Who is the director of the film Interstellar?")
    answer_2 = Question(f"Where was {{answer_1}} born?")
    fact_1 = Verify(f"{{answer_2}} is London.")
    label = Predict(fact_1)

Now, generate the program for this claim:
Claim: "{claim}"
Program:"""

        payload = {
            "model": planner_model,
            "prompt": prompt,
            "stream": False,
        }

        try:
            # Increase timeout for complex planning (especially reasoning models)
            response = requests.post(self.config.ollama_url, json=payload, timeout=180)
            response.raise_for_status()
            raw_text = response.json().get("response", "")
            
            # Robust extraction of def program(): ...
            text = self._clean_response_logic_only(raw_text)
            return text
        except Exception as e:
            console.print(f"  [bold red]  [planner-error] {e}[/bold red]")
            return "def program():\n    pass"

    def _clean_response_logic_only(self, text: str) -> str:
        """Specific cleaner for Python code blocks."""
        # 1. Remove thinking tags first
        text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
        
        # 2. Try to find code between triple backticks
        code_blocks = re.findall(r"```(?:python)?\s*(.*?)\s*```", text, flags=re.DOTALL | re.IGNORECASE)
        if code_blocks:
            return code_blocks[0].strip()
        
        # 3. If no backticks, find 'def program():' and take until we hit a non-indented line or end
        if "def program():" in text:
            start_idx = text.find("def program():")
            # Take the rest of the text for now
            return text[start_idx:].strip()
            
        return text.strip().strip('"').strip("'")

    def generate_answer(self, question: str, context: str) -> str:
        """
        Generate a concise answer to a sub-question (Questioning).
        """
        prompt = f"""Context:
{context}

Question: "{question}"

**RULES:**
1. Extract only the specific factual answer from the context.
2. Be extremely concise (1-3 words).
3. **DO NOT confuse institutions (e.g., Universities, Schools) with actual geographical locations (Cities, Countries).**
4. If the question asks for a birthplace, provide ONLY the City/Country.
5. If the answer is not in the context, output "Unknown".

Answer:"""

        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
        }

        try:
            # Increased timeout for local reasoning models
            response = requests.post(self.config.ollama_url, json=payload, timeout=90)
            response.raise_for_status()
            raw_text = response.json().get("response", "")
            return self._clean_response(raw_text)
        except Exception as e:
            console.print(f"  [bold red]  [qa-error] {e}[/bold red]")
            return "Unknown"

    def generate_verification(self, statement: str, context: str) -> bool:
        """
        Verify if a statement is true based on evidence (Verification).
        """
        prompt = f"""Evidence:
{context}

Statement to verify: "{statement}"

**STRICT GUIDELINES:**
- Verify the statement using the provided evidence.
- Be semantically flexible: Geographical sub-regions (e.g., "Westminster, London") are considered the same entity as the parent region ("London").
- If the core factual claim is supported, output "True".
- If it is explicitly contradicted or the evidence is entirely missing, output "False".
- Output ONLY "True" or "False". No explanation.

Result (True/False):"""

        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
        }

        try:
            response = requests.post(self.config.ollama_url, json=payload, timeout=90)
            response.raise_for_status()
            raw_text = self._clean_response(response.json().get("response", ""))
            return "true" in raw_text.lower()
        except Exception as e:
            console.print(f"  [bold red]  [verify-error] {e}[/bold red]")
            return False

    def generate_next_query(self, claim: str, retrieved_context: str) -> str:
        """
        Generate a follow-up search query based on the initial claim and retrieved context.
        """
        prompt = f"""
Given the following claim and the initial retrieved evidence, generate ONE specific Wikipedia Page Title (1-3 words) that is most likely to contain the missing information or verification for the claim.

**Strict Guidelines:**
1. Prioritize searching for specific proper nouns, book titles, or film names mentioned in the claim (e.g., "Grimus", "Interstellar").
2. Do NOT guess the identity of a person if it's not explicitly stated; search for the title/work they are associated with instead (e.g., search for "Grimus" rather than guessing its author).
3. Ensure the title is a valid Wikipedia page name (e.g., "Christopher Nolan" not "Nolan Director").

Claim: {claim}

Initial Evidence:
{retrieved_context}

Respond ONLY with the Wikipedia Page Title. No preamble, no explanation.
Next Wikipedia Title:"""

        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False
        }

        try:
            response = requests.post(self.config.ollama_url, json=payload, timeout=30)
            response.raise_for_status()
            raw_text = response.json().get("response", "")
            return self._clean_response(raw_text)
        except Exception as e:
            print(f"[Ollama] Error generating next query: {e}")
            return claim # Fallback to original claim if LLM fails
