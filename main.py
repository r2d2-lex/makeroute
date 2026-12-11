import argparse
import ipaddress
import os
import subprocess
import sys

SET_NAME = "bypass_vpn"
MAX_ELEMENTS = 1000000

def make_range_dict(file_name:str) -> list:
    result = []
    if not os.path.exists(file_name):
        print(f"Ошибка: Файл '{file_name}' не найден.")
        sys.exit(1)

    with open(file_name, 'r') as fs:
        rows = fs.read().splitlines()
    for i in range(len(rows)):
        result.append(rows[i])
    return result

def add_ranges_to_ipset(ip_ranges=None):
    if not ip_ranges:
        print('Отсутствует список...')
        sys.exit(1)

    print("Шаг 1: Преобразование диапазонов в CIDR...")
    all_cidrs = []
    for _range in ip_ranges:
        try:
            if '-' not in _range:
                continue
            start_ip, end_ip = _range.split('-')
            cidrs = ipaddress.summarize_address_range(
                ipaddress.ip_address(start_ip.strip()),
                ipaddress.ip_address(end_ip.strip())
            )
            all_cidrs.extend(cidrs)
        except Exception as e:
            print(f"Ошибка в строке {_range}: {e}")

    print(f"Получено первичных CIDR: {len(all_cidrs)}")

    print("Шаг 2: Агрегация (схлопывание) сетей...")
    # collapse_addresses объединяет соседние сети в более крупные блоки
    collapsed_cidrs = list(ipaddress.collapse_addresses(all_cidrs))
    print(
        f"После агрегации осталось: {len(collapsed_cidrs)} (Экономия: {len(all_cidrs) - len(collapsed_cidrs)} записей)")

    # Подготовка команд для ipset restore
    # Формат для restore: "add set имя_сета адрес"
    restore_data = []
    for cidr in collapsed_cidrs:
        restore_data.append(f"add {SET_NAME} {cidr}")

    full_payload = "\n".join(restore_data)

    print(f"Шаг 3: Подготовка сета {SET_NAME} с лимитом {MAX_ELEMENTS}...")
    # Создаем сет с увеличенным maxelem
    subprocess.run([
        "sudo", "ipset", "create", SET_NAME, "hash:net",
        f"maxelem={MAX_ELEMENTS}", "-!", "exist"
    ], check=False)

    input('Press enter to continue...')
    print("Шаг 4: Быстрая загрузка данных через ipset restore...")
    try:
        # Передаем все данные одним потоком в stdin ipset restore
        process = subprocess.Popen(
            ["sudo", "ipset", "restore"],
            stdin=subprocess.PIPE,
            text=True
        )
        process.communicate(input=full_payload)

        if process.returncode == 0:
            print("\nУспех! Все данные загружены мгновенно.")
        else:
            print(f"\nОшибка при выполнении ipset restore. Код возврата: {process.returncode}")

    except Exception as e:
        print(f"Критическая ошибка при загрузке: {e}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Добавление диапазонов IP из файла в ipset")
    parser.add_argument("filename", help="Путь к текстовому файлу с диапазонами IP (формат: IP-IP)")
    args = parser.parse_args()
    # ranges = make_range_dict("RU-suip.biz.txt")
    ranges = make_range_dict(args.filename)
    add_ranges_to_ipset(ranges)
