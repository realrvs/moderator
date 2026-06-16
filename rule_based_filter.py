"""Rule-based фильтры для модерации комментариев"""

import re
from typing import List, Tuple, Set, Dict
from config import config

class RuleBasedFilter:
    """Класс для rule-based модерации"""
    
    def __init__(self):
        self.banned_words = set(config.banned_words)
        self.sensitive_patterns = self._compile_patterns()
        self.spam_patterns = self._compile_spam_patterns()
        
    def _compile_patterns(self) -> List[re.Pattern]:
        """Компиляция regex паттернов для обнаружения проблемного контента"""
        patterns = [
            # Угрозы и насилие
            re.compile(r'\b(kill|murder|stab|shoot|bomb|attack|hurt|destroy|annihilate)\b', re.IGNORECASE),
            re.compile(r'\b(death|die|dead|fatal|execute|assassinate)\b', re.IGNORECASE),
            
            # Дискриминация
            re.compile(r'\b(hate|racist|sexist|homophobic|transphobic|bigot)\b', re.IGNORECASE),
            
            # Сексуальный контент
            re.compile(r'\b(sex|porn|xxx|nude|naked|fuck|dick|cunt|pussy)\b', re.IGNORECASE),
            
            # Self-harm
            re.compile(r'\b(suicide|self-harm|cut myself|kill myself|end my life)\b', re.IGNORECASE),
            
            # Русскоязычные паттерны
            re.compile(r'\b(убить|смерть|уничтожить|расстрел|взорвать)\b', re.IGNORECASE),
            re.compile(r'\b(суицид|повешусь|зарежу|убью себя)\b', re.IGNORECASE),
        ]
        return patterns
    
    def _compile_spam_patterns(self) -> List[re.Pattern]:
        """Компиляция паттернов для обнаружения спама"""
        return [
            # Ссылки (если нежелательные)
            re.compile(r'(https?://[^\s]+)', re.IGNORECASE),
            
            # Повторяющиеся символы
            re.compile(r'(.)\1{5,}'),
            
            # Рекламные маркеры
            re.compile(r'\b(buy now|click here|subscribe|discount|free offer)\b', re.IGNORECASE),
            
            # Капслок (более 50% символов в верхнем регистре для длинных сообщений)
        ]
    
    def check_banned_words(self, text: str) -> Tuple[bool, List[str]]:
        """Проверка наличия запрещенных слов"""
        text_lower = text.lower()
        found_words = [word for word in self.banned_words if word in text_lower]
        return len(found_words) > 0, found_words
    
    def check_patterns(self, text: str) -> Tuple[bool, List[str]]:
        """Проверка regex паттернов"""
        violations = []
        for i, pattern in enumerate(self.sensitive_patterns):
            if pattern.search(text):
                violations.append(f"Обнаружен паттерн: {pattern.pattern}")
        return len(violations) > 0, violations
    
    def check_spam(self, text: str) -> Tuple[bool, List[str]]:
        """Проверка спам-контента"""
        spam_indicators = []
        
        # Проверка ссылок
        for pattern in self.spam_patterns:
            matches = pattern.findall(text)
            if matches:
                if pattern == self.spam_patterns[0]:  # Ссылки
                    spam_indicators.append(f"Обнаружены ссылки: {matches[:3]}")
                else:
                    spam_indicators.append(f"Обнаружен спам-паттерн")
        
        # Проверка капслока (для сообщений > 50 символов)
        if len(text) > 50:
            caps_ratio = sum(1 for c in text if c.isupper()) / len(text)
            if caps_ratio > 0.5:
                spam_indicators.append("Слишком много символов в верхнем регистре")
        
        # Проверка повторяющихся сообщений (упрощенно)
        words = text.split()
        if len(words) > 10:
            word_freq = {}
            for word in words:
                word_freq[word] = word_freq.get(word, 0) + 1
            
            repeated_words = [word for word, count in word_freq.items() if count > 5 and len(word) > 2]
            if repeated_words:
                spam_indicators.append(f"Повторяющиеся слова: {repeated_words[:3]}")
        
        return len(spam_indicators) > 0, spam_indicators
    
    def check_quality(self, text: str) -> Dict:
        """Проверка качества комментария"""
        quality_issues = []
        
        # Проверка длины
        if len(text) < 10:
            quality_issues.append("Слишком короткий комментарий")
        elif len(text) > config.max_comment_length:
            quality_issues.append(f"Превышена максимальная длина ({config.max_comment_length})")
        
        # Проверка на бессмысленный текст
        if text.count(' ') < 2 and len(text) > 20:
            quality_issues.append("Возможно, бессмысленный текст")
        
        # Проверка на повторяющиеся символы
        if re.search(r'(.)\1{10,}', text):
            quality_issues.append("Обнаружены повторяющиеся символы")
        
        return {
            "has_issues": len(quality_issues) > 0,
            "issues": quality_issues
        }
    
    def moderate(self, text: str) -> Dict:
        """Основная функция модерации через rule-based фильтры"""
        
        results = {
            "is_acceptable": True,
            "violations": [],
            "risk_score": 0.0,
            "details": {}
        }
        
        # Проверка запрещенных слов
        has_banned, banned_words = self.check_banned_words(text)
        if has_banned:
            results["violations"].append(f"Запрещенные слова: {', '.join(banned_words)}")
            results["risk_score"] += 0.4
        
        # Проверка паттернов
        has_patterns, patterns = self.check_patterns(text)
        if has_patterns:
            results["violations"].extend(patterns)
            results["risk_score"] += 0.3
        
        # Проверка спама
        has_spam, spam_indicators = self.check_spam(text)
        if has_spam:
            results["violations"].extend(spam_indicators)
            results["risk_score"] += 0.2
        
        # Проверка качества
        quality = self.check_quality(text)
        if quality["has_issues"]:
            results["violations"].extend(quality["issues"])
            results["risk_score"] += 0.1
        
        # Итоговое решение
        results["is_acceptable"] = results["risk_score"] < 0.5
        results["risk_score"] = min(results["risk_score"], 1.0)
        results["details"] = {
            "has_banned_words": has_banned,
            "has_patterns": has_patterns,
            "has_spam": has_spam,
            "quality_issues": quality["issues"]
        }
        
        return results

if __name__ == "__main__":
    filter = RuleBasedFilter()
    
    # Тестирование
    test_comments = [
        "This is a completely normal comment about the weather.",
        "You are a stupid idiot and I hate you!",
        "Buy now!!! Click here for discount!!! http://spam.com",
        "SHOUTING EVERYTHING IN CAPS IS ANNOYING",
        "kkkkkkkkkkkkkkkkkkkkkkk",
        "I will kill you if you do that again"
    ]
    
    for comment in test_comments:
        result = filter.moderate(comment)
        print(f"\n📝 Комментарий: {comment}")
        print(f"✅ Приемлем: {result['is_acceptable']}")
        print(f"⚠️ Нарушения: {result['violations']}")
        print(f"📊 Риск: {result['risk_score']:.2f}")