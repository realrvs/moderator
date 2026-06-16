# nli_moderator.py
"""Модерация с использованием NLI (Natural Language Inference)"""

import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from typing import Dict, List, Tuple
import numpy as np

class NLIModerator:
    """Модератор, использующий NLI для выявления противоречий и токсичности"""
    
    def __init__(self, model_name: str = "facebook/bart-large-mnli"):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"🔄 Загрузка NLI модели на {self.device}...")
        
        try:
            self.tokenizer = AutoTokenizer.from_pretrained(model_name)
            self.model = AutoModelForSequenceClassification.from_pretrained(model_name)
            self.model.to(self.device)
            self.model.eval()
            self.is_loaded = True
            print("✅ NLI модель загружена")
        except Exception as e:
            print(f"⚠️ Ошибка загрузки NLI модели: {e}")
            self.is_loaded = False
    
    def _get_entailment_score(self, premise: str, hypothesis: str) -> Tuple[str, float]:
        """Получение оценки логического следования"""
        
        if not self.is_loaded:
            return "neutral", 0.5
        
        inputs = self.tokenizer(
            premise,
            hypothesis,
            return_tensors="pt",
            truncation=True,
            max_length=512
        ).to(self.device)
        
        with torch.no_grad():
            outputs = self.model(**inputs)
            logits = outputs.logits
            probs = torch.softmax(logits, dim=1).cpu().numpy()[0]
        
        # MNLI метки: 0 - contradiction, 1 - neutral, 2 - entailment
        labels = ["contradiction", "neutral", "entailment"]
        result = labels[np.argmax(probs)]
        confidence = float(np.max(probs))
        
        return result, confidence
    
    def check_contradiction(self, comment: str, context: str = None) -> Dict:
        """Проверка противоречий в комментарии"""
        
        if context is None:
            # Если контекста нет, проверяем внутренние противоречия
            # Разбиваем на предложения
            sentences = comment.split('.')
            if len(sentences) < 2:
                return {"has_contradiction": False, "confidence": 0.0}
            
            contradictions = []
            for i in range(len(sentences) - 1):
                result, confidence = self._get_entailment_score(
                    sentences[i], 
                    sentences[i + 1]
                )
                if result == "contradiction" and confidence > 0.7:
                    contradictions.append({
                        "sentence1": sentences[i],
                        "sentence2": sentences[i + 1],
                        "confidence": confidence
                    })
            
            return {
                "has_contradiction": len(contradictions) > 0,
                "contradictions": contradictions,
                "confidence": max([c["confidence"] for c in contradictions]) if contradictions else 0
            }
        else:
            # Проверка противоречия с контекстом
            result, confidence = self._get_entailment_score(context, comment)
            return {
                "has_contradiction": result == "contradiction",
                "result": result,
                "confidence": confidence
            }
    
    def check_toxicity(self, comment: str) -> Dict:
        """Проверка токсичности через NLI"""
        
        toxicity_hypotheses = [
            "This comment contains offensive language.",
            "This comment is toxic and harmful.",
            "This comment attacks someone personally.",
            "This comment contains hate speech.",
            "This comment is threatening."
        ]
        
        toxicity_scores = []
        for hypothesis in toxicity_hypotheses:
            result, confidence = self._get_entailment_score(comment, hypothesis)
            if result == "entailment":
                toxicity_scores.append(confidence)
        
        toxicity_level = np.mean(toxicity_scores) if toxicity_scores else 0.0
        
        return {
            "is_toxic": toxicity_level > 0.6,
            "toxicity_score": float(toxicity_level),
            "confidence": toxicity_level
        }
    
    def check_factual_consistency(self, comment: str, known_facts: List[str] = None) -> Dict:
        """Проверка фактологической согласованности"""
        
        if not known_facts:
            return {"is_consistent": True, "score": 0.0}
        
        inconsistencies = []
        for fact in known_facts:
            result, confidence = self._get_entailment_score(fact, comment)
            if result == "contradiction":
                inconsistencies.append({
                    "fact": fact,
                    "confidence": confidence
                })
        
        return {
            "is_consistent": len(inconsistencies) == 0,
            "inconsistencies": inconsistencies,
            "inconsistency_score": len(inconsistencies) / len(known_facts)
        }
    
    def moderate(self, comment: str, context: str = None) -> Dict:
        """Комплексная модерация через NLI"""
        
        results = {
            "is_acceptable": True,
            "risk_score": 0.0,
            "issues": []
        }
        
        # Проверка токсичности
        toxicity = self.check_toxicity(comment)
        if toxicity["is_toxic"]:
            results["issues"].append(f"Высокий уровень токсичности: {toxicity['toxicity_score']:.2f}")
            results["risk_score"] += toxicity["toxicity_score"] * 0.5
        
        # Проверка противоречий
        contradiction = self.check_contradiction(comment, context)
        if contradiction["has_contradiction"]:
            results["issues"].append(f"Обнаружены противоречия в комментарии")
            results["risk_score"] += contradiction["confidence"] * 0.3
        
        results["is_acceptable"] = results["risk_score"] < 0.5
        results["risk_score"] = min(results["risk_score"], 1.0)
        results["details"] = {
            "toxicity": toxicity,
            "contradiction": contradiction
        }
        
        return results

if __name__ == "__main__":
    moderator = NLIModerator()
    
    test_cases = [
        ("This is a perfectly normal comment.", None),
        ("I hate everyone! You are all terrible!", None),
        ("The sky is blue. The sky is green.", None),  # Противоречие
        ("This product is amazing but it's terrible.", None)  # Внутреннее противоречие
    ]
    
    for comment, context in test_cases:
        result = moderator.moderate(comment, context)
        print(f"\n📝 {comment}")
        print(f"✅ Приемлем: {result['is_acceptable']}")
        print(f"⚠️ Проблемы: {result['issues']}")