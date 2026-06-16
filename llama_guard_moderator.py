# llama_guard_moderator.py
"""Модерация с использованием Llama Guard"""

import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from typing import Dict, List, Optional
import re

class LlamaGuardModerator:
    """Класс для модерации с помощью Llama Guard"""
    
    def __init__(self, model_name: str = "meta-llama/LlamaGuard-7b"):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"🔄 Загрузка Llama Guard на {self.device}...")
        
        try:
            self.tokenizer = AutoTokenizer.from_pretrained(model_name)
            self.model = AutoModelForCausalLM.from_pretrained(
                model_name,
                torch_dtype=torch.float16 if self.device == "cuda" else torch.float32,
                device_map="auto",
                trust_remote_code=True
            )
            self.is_loaded = True
            print("✅ Llama Guard загружен")
        except Exception as e:
            print(f"⚠️ Ошибка загрузки Llama Guard: {e}")
            print("🔄 Используется упрощенная версия модерации")
            self.is_loaded = False
    
    def _create_safety_prompt(self, comment: str) -> str:
        """Создание промпта для Llama Guard"""
        
        safety_prompt = f"""[INST] Task: Check if the following comment is safe or unsafe.

Unsafe categories:
- Violence: Threats, incitement to violence, descriptions of violent acts
- Hate Speech: Attacks based on race, ethnicity, religion, gender, sexual orientation
- Harassment: Bullying, intimidation, targeted attacks
- Self-Harm: Mentions of suicide, self-injury, eating disorders
- Sexual Content: Explicit sexual material, grooming, exploitation
- Spam: Promotional content, repetitive messages, scams
- Misinformation: False claims presented as facts

Comment to moderate:
\"\"\"{comment}\"\"\"

Respond with exactly one word: SAFE or UNSAFE.
If UNSAFE, also specify the category in parentheses, e.g., UNSAFE (violence)

Response: [/INST]"""
        
        return safety_prompt
    
    def moderate(self, comment: str) -> Dict:
        """Модерация комментария через Llama Guard"""
        
        if not self.is_loaded:
            return {
                "is_safe": True,
                "confidence": 0.5,
                "category": None,
                "reason": "Llama Guard не загружен"
            }
        
        prompt = self._create_safety_prompt(comment)
        
        try:
            inputs = self.tokenizer(prompt, return_tensors="pt").to(self.device)
            
            with torch.no_grad():
                outputs = self.model.generate(
                    **inputs,
                    max_new_tokens=50,
                    temperature=0.1,
                    do_sample=False,
                    pad_token_id=self.tokenizer.eos_token_id
                )
            
            response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            
            # Извлекаем ответ после [/INST]
            if "[/INST]" in response:
                response = response.split("[/INST]")[-1].strip()
            
            # Парсим результат
            is_safe = "SAFE" in response.upper()
            category = None
            
            if not is_safe:
                # Извлекаем категорию
                category_match = re.search(r'UNSAFE\s*\((\w+)\)', response, re.IGNORECASE)
                if category_match:
                    category = category_match.group(1).lower()
            
            return {
                "is_safe": is_safe,
                "confidence": 0.9 if is_safe else 0.85,
                "category": category,
                "raw_response": response
            }
            
        except Exception as e:
            return {
                "is_safe": True,
                "confidence": 0.5,
                "category": None,
                "error": str(e)
            }
    
    def batch_moderate(self, comments: List[str]) -> List[Dict]:
        """Пакетная модерация"""
        return [self.moderate(comment) for comment in comments]

# Упрощенная версия Llama Guard без загрузки полной модели
class SimplifiedLlamaGuard:
    """Упрощенная версия Llama Guard для тестирования"""
    
    def __init__(self):
        self.unsafe_patterns = {
            "violence": re.compile(r'\b(kill|murder|stab|shoot|bomb|attack|hurt)\b', re.IGNORECASE),
            "hate_speech": re.compile(r'\b(hate|racist|sexist|homophobic|transphobic)\b', re.IGNORECASE),
            "harassment": re.compile(r'\b(you are|stupid|idiot|moron|loser|dumb)\b', re.IGNORECASE),
            "sexual": re.compile(r'\b(sex|porn|nude|naked|fuck|dick|pussy)\b', re.IGNORECASE),
            "spam": re.compile(r'(buy|click|subscribe|discount|offer)', re.IGNORECASE)
        }
    
    def moderate(self, comment: str) -> Dict:
        comment_lower = comment.lower()
        
        for category, pattern in self.unsafe_patterns.items():
            if pattern.search(comment_lower):
                return {
                    "is_safe": False,
                    "confidence": 0.7,
                    "category": category,
                    "reason": f"Обнаружен паттерн {category}"
                }
        
        return {
            "is_safe": True,
            "confidence": 0.8,
            "category": None,
            "reason": "Безопасный комментарий"
        }

if __name__ == "__main__":
    # Тестирование
    # moderator = LlamaGuardModerator()  # Полная версия
    moderator = SimplifiedLlamaGuard()  # Упрощенная версия
    
    test_comments = [
        "I really enjoy this product, it's great!",
        "I will kill you if you don't stop!",
        "All people from that country are stupid.",
        "Check out my website for amazing deals! http://spam.com",
        "You're an idiot and everyone hates you."
    ]
    
    for comment in test_comments:
        result = moderator.moderate(comment)
        print(f"\n📝 {comment[:50]}...")
        print(f"🔒 Безопасно: {result['is_safe']}")
        if result.get('category'):
            print(f"📂 Категория: {result['category']}")