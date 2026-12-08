import requests
from flask import current_app


class AIService:
    @staticmethod
    def analyze_tasks(tasks: list) -> str:
        if not tasks:
            return "У вас сейчас нет задач в статусе «В работе» (In Progress). Перетащите приоритетную задачу в колонку In Progress, чтобы начать!"

        tasks_text = "\n".join([
            f"- {t.title} (Приоритет: {t.priority}, Проект: {t.project.title if t.project else 'Без проекта'})"
            for t in tasks
        ])

        prompt = (
            "Ты умный ИИ-ассистент в CRM-системе управления задачами. "
            "Проанализируй текущие задачи пользователя со статусом 'В работе' и дай краткую, "
            "структурированную рекомендацию на русском языке (3-4 предложения), с какой задачи лучше начать день и почему:\n"
            f"{tasks_text}"
        )

        llm_url = current_app.config.get('LLM_API_URL', 'http://localhost:11434/api/generate')
        llm_model = current_app.config.get('LLM_MODEL', 'llama3')

        try:
            response = requests.post(
                llm_url,
                json={"model": llm_model, "prompt": prompt, "stream": False},
                timeout=8
            )
            if response.status_code == 200:
                data = response.json()
                return data.get('response', '').strip()
        except Exception as e:
            current_app.logger.warning(f"Локальная LLM недоступна ({e}), используется встроенный эвристический анализатор.")

        # Fallback-анализ, если локальный сервер Ollama/LM Studio не запущен во время демонстрации
        priority_weight = {'High': 1, 'Medium': 2, 'Low': 3}
        sorted_tasks = sorted(tasks, key=lambda x: priority_weight.get(x.priority, 2))
        top_task = sorted_tasks[0]

        advice = [
            f" **Рекомендуемый фокус дня:** начните с задачи **«{top_task.title}»** (приоритет: *{top_task.priority}*).",
            f"Всего в работе сейчас задач: **{len(tasks)}**."
        ]
        if len(sorted_tasks) > 1:
            advice.append(f"После завершения переходите к **«{sorted_tasks[1].title}»**.")
        advice.append("Совет: старайтесь не держать в колонке «In Progress» более 2–3 задач одновременно для сохранения фокуса.")
        return "\n\n".join(advice)
