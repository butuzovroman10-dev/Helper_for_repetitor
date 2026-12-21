# Устойчивая отправка задач в Celery: если брокер недоступен (локальная разработка
# без Redis), приложение продолжает работать, задача просто не ставится в очередь.
def safe_delay(task, *args, **kwargs):
    try:
        task.delay(*args, **kwargs)
    except Exception as e:
        print(f"WARNING: не удалось поставить задачу {task.name}: {e}")
