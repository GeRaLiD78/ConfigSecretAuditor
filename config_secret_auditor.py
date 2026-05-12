import argparse
import collections.abc
import json
import os
import re
import sys
from typing import Any, Dict, List, Tuple, Optional

try:
    from colorama import Fore, Style, init as colorama_init
except Exception:
    # В случае отсутствия colorama просто определим заглушки
    class _Dummy:
        def __getattr__(self, name):
            return ""
    Fore = Style = _Dummy()
    def colorama_init():
        pass

try:
    import yaml
except Exception:
    yaml = None  # будет обработано ниже

REQUIRED_KEYS = [
    "password", "pass", "pwd", "secret", "token", "key", "api_key", "apikey"
]

SCORE_LOW = ("LOW", Fore.GREEN if hasattr(Fore, "GREEN") else "")
SCORE_MED = ("MEDIUM", Fore.YELLOW if hasattr(Fore, "YELLOW") else "")
SCORE_HIGH = ("HIGH", Fore.RED if hasattr(Fore, "RED") else "")

MASK_PREFIX = "***"
MASK_LEN = 3  # показывать первые 3 символа

# Регекс для вычисления фильтра по ключу (регистронезависимо)
def key_matches(key: str) -> bool:
    key_l = key.lower()
    for patt in REQUIRED_KEYS:
        if patt in key_l:
            return True
    return False

def color_text(text: str, color_code: str) -> str:
    # color_code может быть пустой строкой
    if not color_code:
        return text
    return f"{color_code}{text}{Style.RESET_ALL if hasattr(Style, 'RESET_ALL') else ''}"

def determine_risk(length: int) -> Tuple[str, str]:
    if length < 8:
        return "HIGH", "Длина менее 8 символов"
    elif 8 <= length <= 11:
        return "MEDIUM", "Длина менее 12 символов"
    else:
        return "LOW", ""  # Нет дополнительной рекомендации по длине

def derive_extra_recs(val: str) -> List[str]:
    recs = []
    # проверки по характеристикам
    if not any(c.isdigit() for c in val):
        recs.append("Нет цифр")
    if not any(c.islower() for c in val):
        recs.append("Нет букв нижнего регистра")
    if not any(c.isupper() for c in val):
        recs.append("Нет букв верхнего регистра")
    if not any(not c.isalnum() for c in val):
        recs.append("Нет специальных символов")
    return recs

def mask_value(val: str, show_first: int = MASK_LEN) -> str:
    if len(val) <= show_first:
        return val[0] + "*"*(len(val)-1) if len(val) > 0 else ""
    # показать первые N символов, остальные звезды
    masked = val[:show_first] + ("*" * (len(val) - show_first))
    return masked

def is_supported_file(fn: str) -> bool:
    lower = fn.lower()
    return any(lower.endswith(ext) for ext in [".env", ".json", ".yml", ".yaml"])

def load_yaml_possible(path: str) -> Optional[object]:
    if yaml is None:
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    except Exception:
        return None

def read_env_file(path: str) -> Dict[str, str]:
    data: Dict[str, str] = {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    k, v = line.split("=", 1)
                    data[k.strip()] = v.strip()
    except Exception:
        pass
    return data

def walk_structure(obj: Any, parent_key: str = "") -> List[Tuple[str, Any]]:
    """
    Рекурсивно обходит структуру и возвращает список пар (путь/ключ, значение)
    для примера. Здесь мы собираем только примеры ключей-значений, где значение
    может быть секретом.
    """
    results: List[Tuple[str, Any]] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            new_path = f"{parent_key}.{k}" if parent_key else k
            if isinstance(v, (dict, list)):
                results.extend(walk_structure(v, new_path))
            else:
                if key_matches(k):
                    results.append((new_path, v))
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            new_path = f"{parent_key}[{idx}]"
            if isinstance(item, (dict, list)):
                results.extend(walk_structure(item, new_path))
            else:
                # списки обычно не имеют ключей; пропускаем, но можно расширить
                pass
    return results

def scan_file(path: str) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    try:
        if path.lower().endswith(".env"):
            data = read_env_file(path)
            for k, v in data.items():
                if key_matches(k):
                    results.append({"path": path, "key": k, "value": v})
        elif path.lower().endswith((".json", ".yaml", ".yml")):
            data = None
            if path.lower().endswith(".json"):
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
            else:
                data = load_yaml_possible(path)
            if data is None:
                return results
            # рекурсивный обход
            for key, value in walk_structure(data):
                sec_val = value
                # value может быть не строка; приводим к строке если есть секрет
                if isinstance(sec_val, (str, int, float)):
                    val_str = str(sec_val)
                    results.append({"path": path, "key": key, "value": val_str})
    except Exception:
        # безопасно пропускаем ошибки чтения отдельного файла
        pass
    return results

def print_result(entry: Dict[str, Any], verbose: bool, colorize: bool) -> None:
    path = entry.get("path", "")
    key = entry.get("key", "")
    value = entry.get("value", "")
    if verbose or colorize:
        pass
    # вычислить риск
    length = len(value)
    risk, rec_by_len = determine_risk(length)
    extra = derive_extra_recs(value)
    recs = []
    if rec_by_len:
        recs.append(rec_by_len)
    recs.extend(extra)
    if recs:
        rec_text = ", ".join(recs)
    else:
        rec_text = ""

    # маскирование
    display_val = mask_value(value)

    # выделение цветом
    if colorize:
        color_map = {
            "HIGH": Fore.RED,
            "MEDIUM": Fore.YELLOW,
            "LOW": Fore.GREEN
        }
        color = color_map.get(risk, "")
    else:
        color = ""

    print_str = f"Файл: {path}\n  Ключ: {key}\n  Значение: {display_val}\n  Риск: {risk}"
    if rec_text:
        print_str += f"\n  Рекомендации: {rec_text}"
    print(color_text(print_str, color) if colorize else print_str)

def main():
    colorama_init(autoreset=True)

    parser = argparse.ArgumentParser(description="Secret auditor for configuration files")
    parser.add_argument("-p", "--path", required=True, help="Path to a file or directory to scan")
    parser.add_argument("-o", "--output", help="Path to save JSON report")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output (show more files)")
    parser.add_argument("--no-color", dest="no_color", action="store_true", help="Disable colored output")
    args = parser.parse_args()

    path = args.path
    use_color = not args.no_color
    verbose = args.verbose or False

    if not os.path.exists(path):
        print(f"Error: path '{path}' does not exist.", file=sys.stderr)
        sys.exit(1)

    # сбор результатов
    results_all: List[Dict[str, Any]] = []

    def process_file(p: str):
        if not is_supported_file(p):
            return
        for entry in scan_file(p):
            results_all.append(entry)

    if os.path.isfile(path):
        process_file(path)
    else:
        # обход директории
        for root, _, files in os.walk(path):
            for fname in files:
                fpath = os.path.join(root, fname)
                if is_supported_file(fpath):
                    for entry in scan_file(fpath):
                        results_all.append(entry)

    # вывод результатов
    if results_all:
        for entry in results_all:
            path = entry.get("path", "")
            key = entry.get("key", "")
            value = entry.get("value", "")
            length = len(value)
            risk, rec_by_len = determine_risk(length)
            extra = derive_extra_recs(value)
            recs = []
            if rec_by_len:
                recs.append(rec_by_len)
            recs.extend(extra)
            rec_text = ", ".join(recs) if recs else ""
            display_val = mask_value(value)

            color = ""
            if use_color:
                color_map = {
                    "HIGH": Fore.RED,
                    "MEDIUM": Fore.YELLOW,
                    "LOW": Fore.GREEN
                }
                color = color_map.get(risk, "")

            print_str = f"Файл: {path}\n  Ключ: {key}\n  Значение: {display_val}\n  Риск: {risk}"
            if rec_text:
                print_str += f"\n  Рекомендации: {rec_text}"
            print(print_str if not use_color else color_text(print_str, color))
            if verbose and path:
                # детальная информация по файлу
                pass
    else:
        print("Секреты не найдены.")

    # сохранение отчета
    if args.output:
        report = []
        for item in results_all:
            report.append({
                "path": item.get("path"),
                "key": item.get("key"),
                "value": item.get("value"),
            })
        try:
            with open(args.output, "w", encoding="utf-8") as f:
                json.dump(report, f, ensure_ascii=False, indent=2)
            print(f"Отчет сохранён в: {args.output}")
        except Exception as e:
            print(f"Не удалось сохранить отчет: {e}", file=sys.stderr)

if __name__ == "__main__":
    main()