"""Консольные режимы проверки и поиска времени UTC."""

from pathlib import Path

from utc_time import find_utc, is_utc

EXAMPLE = Path(__file__).with_name("example.txt")
MENU = (
    "\nПроверка времени UTC\n"
    "1 — Проверить введённое время\n"
    "2 — Найти время UTC в файле\n"
    "0 — Выход"
)


def show_file(path: Path) -> None:
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        print("Файл должен быть сохранён в UTF-8.")
        return
    except OSError as error:
        print(f"Не удалось прочитать файл: {error.strerror or error}")
        return

    matches = find_utc(text)
    if not matches:
        print("Записи времени UTC не найдены.")
        return
    print(f"Найдено записей: {len(matches)}")
    for item in matches:
        print(f"  {item.line}:{item.column}  {item.value}")


def main() -> None:
    try:
        while True:
            print(MENU)
            choice = input("Выбор: ").strip()
            if choice == "0":
                break
            if choice == "1":
                value = input("Введите время UTC: ").strip()
                if is_utc(value):
                    print("Корректная запись времени UTC.")
                else:
                    print("Некорректная запись. Пример: 14:25:30Z.")
            elif choice == "2":
                path = input("Файл UTF-8 [Enter — example.txt]: ").strip()
                show_file(Path(path.strip('"')) if path else EXAMPLE)
            else:
                print("Введите 1, 2 или 0.")
    except (EOFError, KeyboardInterrupt):
        print()
    print("Работа завершена.")


if __name__ == "__main__":
    main()
