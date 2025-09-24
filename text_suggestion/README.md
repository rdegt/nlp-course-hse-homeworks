# Text Suggestion System

Домашнее задание по курсу NLP HSE

## 🛠️ Требования
- **Python 3.11.x**
- Зависимости из `requirements.txt`

Установить зависимости:
```bash
pip install -r requirements.txt
# Text Suggestion System

Система автодополнения текста, разработанная в рамках курса **NLP @ HSE**.

---

## 📌 Описание
Приложение реализовано с помощью фреймворка [Reflex](https://reflex.dev/).  
Поддерживается два режима автодополнения:
- **Дополнение слова**: предлагается до 3-х вариантов слова на основе префикса.
- **Продолжение текста**: предлагаются до 3-х вариантов продолжения фразы (по n-граммной модели).

---

## 🛠️ Требования
- **Python 3.11.x**
- Зависимости из `requirements.txt`

Установить зависимости:
```bash
pip install -r requirements.txt
python prepare_corpus.py
reflex run
