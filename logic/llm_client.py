import requests
import json
import logging
import time

logger = logging.getLogger(__name__)

class OllamaClient:
    def __init__(self, base_url="http://localhost:11434", model="qwen2.5:7b-instruct"):
        # Ensure no trailing slash
        self.base_url = base_url.rstrip('/')
        self.model = model

    def generate(self, prompt, max_new_tokens=1000, temperature=0.7):
        """
        Sends a prompt to the Ollama /api/generate endpoint and returns the generated text.
        """
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "num_predict": max_new_tokens,
                "temperature": temperature
            }
        }

        try:
            # Retry up to 3 times on timeout or 500 (model cold-start)
            last_error = None
            for attempt in range(3):
                try:
                    response = requests.post(
                        f"{self.base_url}/api/generate",
                        json=payload,
                        timeout=180
                    )
                    response.raise_for_status()
                    result = response.json()
                    return result.get("response", "")
                except requests.exceptions.HTTPError as e:
                    logger.warning(f"LLM request HTTP error (attempt {attempt+1}/3): {e}")
                    last_error = e
                    time.sleep(5)  # Wait for model to load
                    continue
                except requests.exceptions.Timeout as e:
                    logger.warning(f"LLM request timed out (attempt {attempt+1}/3): {e}")
                    last_error = e
                    continue
            
            logger.error(f"LLM request failed after 3 attempts: {last_error}")
            return f"Error: Request failed after 3 attempts: {last_error}"
        except Exception as e:
            logger.error(f"Ollama LLM request failed: {e}")
            return f"Error: {str(e)}"

    def chat(self, messages, max_new_tokens=1000, temperature=0.7):
        """
        Sends a chat history (list of dicts with 'role' and 'content') 
        to the Ollama /api/chat endpoint. Ollama handles prompt formatting
        for qwen2.5 automatically.
        """
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "num_predict": max_new_tokens,
                "temperature": temperature
            }
        }

        try:
            last_error = None
            for attempt in range(3):
                try:
                    response = requests.post(
                        f"{self.base_url}/api/chat",
                        json=payload,
                        timeout=180
                    )
                    response.raise_for_status()
                    result = response.json()
                    # Ollama chat returns {"message": {"role": "assistant", "content": "..."}}
                    return result.get("message", {}).get("content", "")
                except requests.exceptions.HTTPError as e:
                    logger.warning(f"LLM chat HTTP error (attempt {attempt+1}/3): {e}")
                    last_error = e
                    time.sleep(5)
                    continue
                except requests.exceptions.Timeout as e:
                    logger.warning(f"LLM chat request timed out (attempt {attempt+1}/3): {e}")
                    last_error = e
                    continue
            
            logger.error(f"LLM chat request failed after 3 attempts: {last_error}")
            return f"Error: Request failed after 3 attempts: {last_error}"
        except Exception as e:
            logger.error(f"Ollama LLM chat request failed: {e}")
            return f"Error: {str(e)}"

    @staticmethod
    def extract_json(text):
        """
        Extracts the LAST valid JSON object from the text.
        Skips nested JSONs to ensure we get the top-level object.
        """
        text = text.strip()
        candidates = []
        
        i = 0
        while i < len(text):
            if text[i] == '{':
                # Attempt to find the matching brace
                stack = 1
                for j in range(i + 1, len(text)):
                    if text[j] == '{':
                        stack += 1
                    elif text[j] == '}':
                        stack -= 1
                    
                    if stack == 0:
                        # Found a balanced block [i : j+1]
                        candidate = text[i : j+1]
                        try:
                            obj = json.loads(candidate)
                            if isinstance(obj, (dict, list)):
                                candidates.append(obj)
                                # SUCCESS: We found a valid JSON.
                                # Advance i to j+1 to skip this block's content 
                                # (and thus ignore any nested JSONs inside it)
                                i = j
                                break
                        except:
                            # Not valid JSON, keep scanning from i+1
                            pass
                        # If stack==0 but invalid, we break the inner loop 
                        # and let the outer loop increment i
                        break
            i += 1
            
        if candidates:
            return candidates[-1]
            
        return None
