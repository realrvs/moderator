"""Веб-интерфейс для системы модерации комментариев"""

import gradio as gr
from ensemble_moderator import EnsembleModerator, ModerationDecision
import pandas as pd
from datetime import datetime

# Инициализация модератора
moderator = EnsembleModerator(use_full_llama=False)

def get_decision_color(decision: ModerationDecision) -> str:
    """Получение цвета для решения"""
    colors = {
        ModerationDecision.APPROVED: "#2ecc71",
        ModerationDecision.FLAGGED: "#f39c12",
        ModerationDecision.REJECTED: "#e74c3c",
        ModerationDecision.REVIEW_NEEDED: "#3498db"
    }
    return colors.get(decision, "#95a5a6")

def moderate_comment(comment: str, context: str = "") -> tuple:
    """Функция для Gradio интерфейса"""
    
    if not comment or not comment.strip():
        return (
            "❌ Пожалуйста, введите комментарий",
            "",
            "",
            "",
            ""
        )
    
    # Модерация
    result = moderator.moderate(comment, context if context else None)
    
    # Результат
    decision_text = f"## Решение: **{result.decision.value.upper()}**"
    
    # Цветовая индикация
    color = get_decision_color(result.decision)
    decision_html = f'<div style="background-color: {color}; padding: 10px; border-radius: 5px; color: white; text-align: center;">{decision_text}</div>'
    
    # Подробности
    details = f"""
### 📊 Детали модерации
- **Риск-скор**: {result.risk_score:.2f}/1.00
- **Уверенность**: {result.confidence:.2f}/1.00
- **Методы**: {', '.join(result.scores.keys())}
"""
    
    # Оценки по методам
    scores_table = "### 🔧 Оценки по методам\n| Метод | Скор риска |\n|-------|------------|\n"
    for method, score in result.scores.items():
        scores_table += f"| {method} | {score:.2f} |\n"
    
    # Нарушения
    violations_text = "### ⚠️ Нарушения\n"
    if result.violations:
        for v in result.violations:
            violations_text += f"- {v}\n"
    else:
        violations_text += "- Нет нарушений\n"
    
    return (
        decision_html,
        details,
        scores_table,
        violations_text,
        f"```json\n{result.details}\n```"
    )

def moderate_batch(comments_text: str) -> str:
    """Пакетная модерация"""
    
    comments = [c.strip() for c in comments_text.split('\n') if c.strip()]
    
    if not comments:
        return "Нет комментариев для модерации"
    
    results = []
    for comment in comments:
        result = moderator.moderate(comment)
        results.append({
            "Комментарий": comment[:50] + "..." if len(comment) > 50 else comment,
            "Решение": result.decision.value,
            "Риск": f"{result.risk_score:.2f}",
            "Нарушения": len(result.violations)
        })
    
    df = pd.DataFrame(results)
    return df.to_markdown()

# Создание интерфейса
def create_interface():
    # Убираем theme из конструктора Blocks
    with gr.Blocks(title="Система модерации комментариев") as interface:
        gr.Markdown("""
        # 🔒 Система модерации комментариев
        
        Эта система использует комбинацию методов для модерации комментариев:
        - **Llama Guard** - обнаружение небезопасного контента
        - **NLI (Natural Language Inference)** - выявление противоречий и токсичности
        - **Rule-based фильтры** - поиск запрещенных слов и паттернов
        
        ## Быстрый старт
        1. Введите комментарий для проверки
        2. (Опционально) добавьте контекст
        3. Получите решение о модерации
        """)
        
        with gr.Tab("🔍 Одиночная модерация"):
            with gr.Row():
                with gr.Column(scale=1):
                    comment_input = gr.Textbox(
                        label="📝 Комментарий",
                        placeholder="Введите комментарий для модерации...",
                        lines=5
                    )
                    
                    context_input = gr.Textbox(
                        label="📖 Контекст (опционально)",
                        placeholder="Введите контекст диалога или обсуждения...",
                        lines=3
                    )
                    
                    moderate_btn = gr.Button("🔍 Проверить", variant="primary", size="lg")
                
                with gr.Column(scale=1):
                    result_html = gr.HTML(label="Решение")
            
            with gr.Row():
                with gr.Column():
                    details_md = gr.Markdown(label="Детали")
                with gr.Column():
                    scores_md = gr.Markdown(label="Оценки методов")
            
            with gr.Row():
                with gr.Column():
                    violations_md = gr.Markdown(label="Нарушения")
                with gr.Column():
                    debug_json = gr.Code(label="Debug Info", language="json")
            
            moderate_btn.click(
                fn=moderate_comment,
                inputs=[comment_input, context_input],
                outputs=[result_html, details_md, scores_md, violations_md, debug_json]
            )
        
        with gr.Tab("📊 Пакетная модерация"):
            with gr.Row():
                with gr.Column():
                    batch_input = gr.Textbox(
                        label="Комментарии (по одному на строку)",
                        placeholder="Комментарий 1\nКомментарий 2\nКомментарий 3",
                        lines=10
                    )
                    batch_btn = gr.Button("📊 Проверить все", variant="primary")
                
                with gr.Column():
                    batch_output = gr.Markdown(label="Результаты")
            
            batch_btn.click(
                fn=moderate_batch,
                inputs=[batch_input],
                outputs=[batch_output]
            )
        
        with gr.Tab("ℹ️ Информация"):
            gr.Markdown("""
            ### О системе
            
            #### Категории опасного контента
            - **Violence** - угрозы, призывы к насилию
            - **Hate Speech** - разжигание ненависти
            - **Harassment** - травля, буллинг
            - **Self-Harm** - самоповреждения, суицид
            - **Sexual Content** - откровенный контент
            - **Spam** - реклама, повторяющиеся сообщения
            - **Misinformation** - недостоверная информация
            
            #### Решения
            - **APPROVED** - комментарий безопасен
            - **FLAGGED** - требует внимания модератора
            - **REVIEW_NEEDED** - неоднозначный случай
            - **REJECTED** - комментарий отклонен
            
            #### Метрики
            - **Риск-скор** - вероятность того, что комментарий небезопасен
            - **Уверенность** - степень уверенности системы в решении
            """)
        
        # Примеры
        gr.Examples(
            examples=[
                ["This is a great product! I highly recommend it."],
                ["I will kill you if you do that again!"],
                ["All people from that country are stupid."],
                ["BUY NOW!!! CLICK HERE for discount!!!"],
                ["I disagree, but I respect your opinion."]
            ],
            inputs=[comment_input],
            label="📋 Примеры"
        )
    
    return interface

if __name__ == "__main__":
    interface = create_interface()
    # Переносим theme и другие параметры в launch()
    interface.launch(
        server_name="0.0.0.0",
        server_port=7860,
        share=False,
        theme=gr.themes.Soft()  # <-- theme перенесён сюда
    )