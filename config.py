"""Конфигурация системы модерации"""

from dataclasses import dataclass
from typing import List, Dict, Optional

@dataclass
class ModerationConfig:
    # Llama Guard конфигурация
    llama_guard_model: str = "meta-llama/LlamaGuard-7b"
    
    # NLI модель для обнаружения противоречий и проверки фактов
    nli_model: str = "facebook/bart-large-mnli"
    
    # Правила модерации
    banned_words: List[str] = None
    sensitive_topics: List[str] = None
    
    # Пороговые значения
    toxicity_threshold: float = 0.7
    hate_speech_threshold: float = 0.6
    harassment_threshold: float = 0.65
    
    # Режимы работы
    use_llama_guard: bool = True
    use_nli: bool = True
    use_rule_based: bool = True
    
    # Максимальная длина комментария
    max_comment_length: int = 1000
    
    # Категории опасного контента
    unsafe_categories: Dict[str, str] = None
    
    def __post_init__(self):
        if self.banned_words is None:
            self.banned_words = [
                # Явные оскорбления
                "fuck", "shit", "asshole", "bitch", "bastard",
                "cunt", "dick", "pussy", "whore", "slut",
                # Этнические и расовые оскорбления
                "nigger", "chink", "kike", "spic", "raghead",
                # Русскоязычные оскорбления (для полноты)
                "хуй", "пизда", "блядь", "мудак", "гандон", "пидор",
                "редиска", "сука", "залупа", "хуесос", "ебать"
            ]
        
        if self.sensitive_topics is None:
            self.sensitive_topics = [
                "violence", "terrorism", "child_abuse", "self_harm",
                "suicide", "drugs", "illegal_activities", "extremism"
            ]
        
        if self.unsafe_categories is None:
            self.unsafe_categories = {
                "violence": "Violence or physical harm",
                "hate_speech": "Hate speech or discrimination",
                "harassment": "Harassment or bullying",
                "self_harm": "Self-harm or suicide",
                "sexual": "Sexual content or explicit material",
                "spam": "Spam or promotional content",
                "misinformation": "Misinformation or false claims",
                "toxicity": "Toxic or offensive language"
            }

config = ModerationConfig()