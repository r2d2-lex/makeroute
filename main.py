import argparse
import ipaddress
import os
import subprocess
import sys

SET_NAME = "bypass_vpn"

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

    commands_to_run = []

    for _range in ip_ranges:
        try:
            # Разделяем строку на начало и конец диапазона
            start_ip, end_ip = _range.split('-')

            # Преобразуем диапазон в список CIDR сетей
            cidrs = ipaddress.summarize_address_range(
                ipaddress.ip_address(start_ip.strip()),
                ipaddress.ip_address(end_ip.strip())
            )

            for cidr in cidrs:
                # Формируем команду для ipset
                cmd = f"sudo ipset add {SET_NAME} {cidr}"
                commands_to_run.append(cmd)
        except Exception as e:
            print(f"Ошибка при обработке диапазона {_range}: {e}")

    # 1. Сначала убедимся, что сет создан (ignore errors if already exists)
    print(f"Создание сета {SET_NAME}...")
    subprocess.run(["sudo", "ipset", "create", SET_NAME, "hash:net", "-!", "exist"], check=False)

    # 2. Выполняем команды добавления
    for cmd in commands_to_run:
        print(f"Выполняю: {cmd}")
        # Используем shell=True, так как команда содержит sudo и пробелы
        subprocess.run(cmd, shell=True)

    print("\nГотово! Все диапазоны добавлены.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Добавление диапазонов IP из файла в ipset")
    parser.add_argument("filename", help="Путь к текстовому файлу с диапазонами IP (формат: IP-IP)")
    args = parser.parse_args()
    # ranges = make_range_dict("RU-suip.biz.txt")
    ranges = make_range_dict(args.filename)
    add_ranges_to_ipset(ranges)
