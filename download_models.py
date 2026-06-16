# download_models.py
"""Скрипт для загрузки необходимых моделей"""

import subprocess
import sys

def install_nltk_data():
    import nltk
    nltk.download('punkt')
    nltk.download('stopwords')
    nltk.download('wordnet')
    nltk.download('averaged_perceptron_tagger')
    print("✅ NLTK данные загружены")

def download_spacy_model():
    try:
        subprocess.run([sys.executable, "-m", "spacy", "download", "en_core_web_sm"])
        print("✅ SpaCy модель загружена")
    except Exception as e:
        print(f"⚠️ Ошибка загрузки spaCy модели: {e}")

def check_transformers():
    from transformers import AutoTokenizer
    print("✅ Transformers готов к работе")

if __name__ == "__main__":
    print("📦 Загрузка необходимых моделей и данных...")
    install_nltk_data()
    download_spacy_model()
    check_transformers()
    print("✅ Все модели загружены!")