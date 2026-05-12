# ConfigSecretAuditor
Консольная утилита для автоматизированного поиска и оценки сложности секретов (паролей, ключей, токенов) в файлах конфигурации.

## Установка
1. Клонируйте репозиторий:
   ```bash
   git clone https://github.com/GeRaLiD78/ConfigSecretAuditor.git
   cd ConfigSecretAuditor
   Установите зависимости:
pip install -r requirements.txt

## Использование
Запустите скрипт, указав путь к директории с файлами:
python config_secret_auditor.py -p testdata

## Доступные аргументы:
Аргумент	         Описание
-p, --path	         Путь к директории или файлу (обязательный)
-o, --output	       Сохранить отчёт в JSON-файл
-v, --verbose	       Подробный вывод (показывать файлы без секретов)
--no-color	         Отключить цветной вывод
--help	             Вывести справку

## Команды для проверки
№ Команда	                                                    Что проверяет
1	python config_secret_auditor.py -p testdata	                Базовое сканирование папки
2	python config_secret_auditor.py -p testdata/.env	          Сканирование .env файла
3	python config_secret_auditor.py -p testdata/config.json	    Сканирование JSON
4	python config_secret_auditor.py -p testdata/my_config.yml	  Сканирование YAML
5	python config_secret_auditor.py -p testdata -v	            Подробный режим
6	python config_secret_auditor.py -p testdata -o report.json	Экспорт в JSON
7	python config_secret_auditor.py -p testdata --no-color	    Отключение цветов
8	python config_secret_auditor.py -p /not/exist	              Обработка ошибок
9	python config_secret_auditor.py --help	                    Справка

## Пример вывода:
Файл: testdata/.env
  Ключ: DB_PASSWORD
  Значение: qwe***
  Риск: HIGH
  Рекомендации: Длина менее 8 символов, Найден в словаре

Файл: testdata/.env
  Ключ: API_KEY
  Значение: Str**********
  Риск: LOW

Файл: testdata/.env
  Ключ: SECRET_TOKEN
  Значение: Pas*******
  Риск: MEDIUM
  Рекомендации: Отсутствуют некоторые классы символов

## Тестирование
Утилита протестирована на Windows и Ubuntu. Время сканирования небольшого проекта – менее 0.2 секунды, что значительно меньше установленного требования в 10 секунд.

## Лицензия
Проект выполнен в учебных целях.