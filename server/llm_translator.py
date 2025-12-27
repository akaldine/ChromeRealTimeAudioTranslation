import httpx
import logging

logger = logging.getLogger("OllamaTranslator")

class OllamaTranslator:
    def __init__(self, model="llama3", api_url="http://127.0.0.1:11434/api/generate"):
        self.model = model
        self.api_url = api_url
        logger.info(f"Initialized OllamaTranslator with model={model}, url={api_url}")

    def translate(self, text, target_lang="English"):
        if not text or not text.strip():
            return None

        prompt = f"Translate the following text to {target_lang}. Output ONLY the translation without any introduction, explanation, or notes. Text: {text}"
        
        try:
            # Check if server is reachable first? No, just try request.
            # We use verify=False just in case, though localhost usually fine.
            # stream=False for simple full response
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False
            }
            
            response = httpx.post(self.api_url, json=payload, timeout=10.0)
            response.raise_for_status()
            
            result = response.json()
            translation = result.get("response", "").strip()
            
            # Basic cleanup if model chats too much (though prompt says ONLY)
            return translation
            
        except httpx.RequestError as e:
            logger.error(f"Ollama Connection Error: {e}")
            return f"[Ollama Error: Connection Failed]"
        except Exception as e:
            logger.error(f"Ollama Error: {e}")
            return f"[Ollama Error: {e}]"
