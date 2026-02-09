#!/usr/bin/env python3
"""
Файл для запуска приложения планирования перевозок животных
"""

import os
import sys
from app import app, init_db

def main():
    """Основная функция запуска"""
    print("=" * 60)
    print("Планирование перевозки животных КРС")
    print("=" * 60)
    
    # Проверяем наличие базы данных
    db_path = 'transport.db'
    if not os.path.exists(db_path):
        print("Инициализация базы данных...")
        with app.app_context():
            init_db()
        print("✅ База данных создана")
    else:
        print("✅ База данных обнаружена")
    
    # Проверяем наличие папок
    folders = ['static/uploads', 'static/exports', 'static/data']
    for folder in folders:
        os.makedirs(folder, exist_ok=True)
        print(f"✅ Папка {folder} проверена")
    
    # Запускаем приложение
    print("\nЗапуск веб-приложения...")
    print("Доступно по адресу: http://localhost:5000")
    print("Для остановки нажмите Ctrl+C\n")
    
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=True,
        threaded=True
    )

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nПриложение остановлено")
        sys.exit(0)
    except Exception as e:
        print(f"\nОшибка при запуске: {e}")
        sys.exit(1)