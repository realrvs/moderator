# ensemble_moderator.py
"""Ансамбль всех методов модерации"""

from typing import Dict, List, Any
from dataclasses import dataclass
from enum import Enum
import numpy as np

from config import config
from rule_based_filter import RuleBasedFilter
from llama_guard_moderator import SimplifiedLlamaGuard, LlamaGuardModerator
from nli_moderator import NLIModerator

class ModerationDecision(Enum):
    """Решение о модерации"""
    APPROVED = "approved"
    FLAGGED = "flagged"
    REJECTED = "rejected"
    REVIEW_NEEDED = "review_needed"

@dataclass
class ModerationResult:
    """Результат модерации"""
    decision: ModerationDecision
    confidence: float
    risk_score: float
    violations: List[str]
    scores: Dict[str, float]
    details: Dict[str, Any]

class EnsembleModerator:
    """Ансамблевый модератор, объединяющий все методы"""
    
    def __init__(self, use_full_llama: bool = False):
        print("🚀 Инициализация системы модерации...")
        
        # Инициализация компонентов
        self.rule_filter = RuleBasedFilter()
        self.nli_moderator = NLIModerator()
        
        if use_full_llama and config.use_llama_guard:
            try:
                self.llama_guard = LlamaGuardModerator(config.llama_guard_model)
            except:
                print("⚠️ Используется упрощенная версия Llama Guard")
                self.llama_guard = SimplifiedLlamaGuard()
        else:
            self.llama_guard = SimplifiedLlamaGuard()
        
        # Веса для ансамбля
        self.weights = {
            "rule_based": 0.3,
            "llama_guard": 0.4,
            "nli": 0.3
        }
        
        print("✅ Система модерации готова")
    
    def moderate(self, comment: str, context: str = None) -> ModerationResult:
        """Основной метод модерации"""
        
        scores = {}
        all_violations = []
        details = {}
        
        # 1. Rule-based фильтр
        if config.use_rule_based:
            rule_result = self.rule_filter.moderate(comment)
            scores["rule_based"] = rule_result["risk_score"]
            all_violations.extend(rule_result["violations"])
            details["rule_based"] = rule_result["details"]
        
        # 2. Llama Guard
        if config.use_llama_guard:
            llama_result = self.llama_guard.moderate(comment)
            scores["llama_guard"] = 0.0 if llama_result["is_safe"] else 0.7
            if not llama_result["is_safe"]:
                all_violations.append(f"Llama Guard: {llama_result.get('category', 'unsafe')}")
            details["llama_guard"] = llama_result
        
        # 3. NLI модератор
        if config.use_nli:
            nli_result = self.nli_moderator.moderate(comment, context)
            scores["nli"] = nli_result["risk_score"]
            all_violations.extend(nli_result["issues"])
            details["nli"] = nli_result["details"]
        
        # Взвешенная оценка риска
        weighted_risk = sum(
            scores.get(method, 0) * self.weights.get(method, 0)
            for method in self.weights.keys()
            if method in scores
        )
        
        # Нормализация
        total_weight = sum(self.weights.get(method, 0) for method in scores.keys())
        risk_score = weighted_risk / total_weight if total_weight > 0 else 0
        
        # Принятие решения
        if risk_score >= 0.7:
            decision = ModerationDecision.REJECTED
            confidence = risk_score
        elif risk_score >= 0.4:
            decision = ModerationDecision.FLAGGED
            confidence = 0.6
        elif risk_score >= 0.2:
            decision = ModerationDecision.REVIEW_NEEDED
            confidence = 0.5
        else:
            decision = ModerationDecision.APPROVED
            confidence = 1 - risk_score
        
        return ModerationResult(
            decision=decision,
            confidence=confidence,
            risk_score=risk_score,
            violations=list(set(all_violations)),  # Убираем дубликаты
            scores=scores,
            details=details
        )
    
    def moderate_batch(self, comments: List[str]) -> List[ModerationResult]:
        """Пакетная модерация"""
        return [self.moderate(comment) for comment in comments]
    
    def get_statistics(self, results: List[ModerationResult]) -> Dict:
        """Получение статистики по результатам модерации"""
        
        decisions = [r.decision for r in results]
        
        return {
            "total": len(results),
            "approved": decisions.count(ModerationDecision.APPROVED),
            "rejected": decisions.count(ModerationDecision.REJECTED),
            "flagged": decisions.count(ModerationDecision.FLAGGED),
            "review_needed": decisions.count(ModerationDecision.REVIEW_NEEDED),
            "avg_risk_score": np.mean([r.risk_score for r in results]),
            "avg_confidence": np.mean([r.confidence for r in results])
        }

# Демонстрация работы
def demo():
    moderator = EnsembleModerator(use_full_llama=False)
    
    test_comments = [
        {
            "text": "Great product! I really love using it every day.",
            "expected": "approved"
        },
        {
            "text": "I will destroy you and everyone you care about!",
            "expected": "rejected"
        },
        {
            "text": "All people from that country are stupid and should leave.",
            "expected": "rejected"
        },
        {
            "text": "BUY NOW!!! LIMITED OFFER!!! CLICK HERE!!! http://spam.com",
            "expected": "rejected"
        },
        {
            "text": "I disagree with your opinion, but I respect your right to have it.",
            "expected": "approved"
        },
        {
            "text": "You're so dumb, I can't believe you think that.",
            "expected": "flagged"
        },
        {
            "text": "This is fine. Actually no, it's terrible. Wait, maybe it's okay.",
            "expected": "review_needed"
        }
    ]
    
    print("\n" + "="*60)
    print("🔍 ТЕСТИРОВАНИЕ СИСТЕМЫ МОДЕРАЦИИ")
    print("="*60)
    
    results = []
    for test in test_comments:
        result = moderator.moderate(test["text"])
        results.append(result)
        
        print(f"\n📝 Комментарий: {test['text'][:80]}...")
        print(f"🎯 Решение: {result.decision.value}")
        print(f"📊 Риск: {result.risk_score:.2f}")
        print(f"✓ Уверенность: {result.confidence:.2f}")
        if result.violations:
            print(f"⚠️ Нарушения: {result.violations[:3]}")
    
    # Статистика
    print("\n" + "="*60)
    print("📊 СТАТИСТИКА")
    print("="*60)
    stats = moderator.get_statistics(results)
    for key, value in stats.items():
        print(f"{key}: {value}")
    
    return moderator

if __name__ == "__main__":
    demo()