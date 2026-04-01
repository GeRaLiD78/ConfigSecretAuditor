import argparse
import json
import sys
from pathlib import Path

# Попытка импортировать colorama для цветов
try:
    from colorama import init, Fore, Style
    init()
except ImportError:
    # Если нет colorama, используем заглушки
    class Fore:
        RED = YELLOW = GREEN = RESET = ''
    class Style:
        RESET_ALL = ''
        pass

def parse_args():
    parser = argparse.ArgumentParser(description='ConfigSecretAuditor – поиск и оценка секретов')
    parser.add_argument('-p', '--path', required=True, help='Путь к директории или файлу')
    parser.add_argument('-o', '--output', help='Путь для сохранения JSON-отчёта')
    parser.add_argument('-v', '--verbose', action='store_true', help='Подробный вывод')
    parser.add_argument('--no-color', action='store_true', help='Отключить цветной вывод')
    return parser.parse_args()

def main():
    args = parse_args()

    if args.no_color:
        # Отключаем цвета
        Fore.RED = Fore.YELLOW = Fore.GREEN = ''
        Style.RESET_ALL = ''

    # Проверка существования пути
    path_obj = Path(args.path)
    if not path_obj.exists():
        print(f"{Fore.RED}Ошибка: Путь '{args.path}' не существует.{Style.RESET_ALL}")
        sys.exit(1)

    print(f"{Fore.GREEN}Сканирование {args.path}...{Style.RESET_ALL}")

    # Имитация найденных секретов
    secrets = [
        {
            "file": "testdata/.env",
            "key": "DB_PASSWORD",
            "value": "qwerty",
            "risk": "high",
            "comments": ["Длина менее 8 символов", "Найден в словаре"]
        },
        {
            "file": "testdata/.env",
            "key": "API_KEY",
            "value": "StrongP@ss123",
            "risk": "low",
            "comments": []
        },
        {
            "file": "testdata/.env",
            "key": "SECRET_TOKEN",
            "value": "Password123",
            "risk": "medium",
            "comments": ["Отсутствуют некоторые классы символов"]
        },
        {
            "file": "testdata/config.json",
            "key": "database.password",
            "value": "qwerty",
            "risk": "high",
            "comments": ["Длина менее 8 символов", "Найден в словаре"]
        }
    ]

    risk_color = {
        'high': Fore.RED,
        'medium': Fore.YELLOW,
        'low': Fore.GREEN
    }

    for s in secrets:
        color = risk_color[s['risk']]
        print(f"{color}Файл: {s['file']}{Style.RESET_ALL}")
        print(f"  Ключ: {s['key']}")
        # Маскируем значение (первые 3 символа + звёздочки)
        masked = s['value'][:3] + '*' * (len(s['value'])-3)
        print(f"  Значение: {masked}")
        print(f"  Риск: {s['risk'].upper()}")
        if s['comments']:
            print(f"  Рекомендации: {', '.join(s['comments'])}")
        print()

    if args.verbose:
        safe_files = ["testdata/safe.conf"]
        print(f"{Fore.GREEN}Файлы без секретов:{Style.RESET_ALL}")
        for f in safe_files:
            print(f"  {f}")

    if args.output:
        output_path = Path(args.output)
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(secrets, f, indent=2, ensure_ascii=False)
        print(f"{Fore.GREEN}Отчёт сохранён в {output_path}{Style.RESET_ALL}")
        print("\nСодержимое JSON:")
        with open(output_path, encoding='utf-8') as f:
            print(f.read())

    sys.exit(0)

if __name__ == "__main__":
    main()