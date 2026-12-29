# Використовуємо легковаговий образ Python 3.11
FROM python:3.11-slim

# Вимикаємо буферизацію виводу Python (щоб логи одразу з'являлися в Docker)
# та створення .pyc файлів
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Встановлюємо робочу директорію всередині контейнера
WORKDIR /app

# Копіюємо файл залежностей та встановлюємо бібліотеки
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копіюємо весь код з поточної папки сервісу в /app
COPY . .

# Відкриваємо порт 8000
EXPOSE 8000

# Запускаємо FastAPI додаток через uvicorn
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
