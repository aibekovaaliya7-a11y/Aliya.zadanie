import argparse
import re
from collections import Counter
from pathlib import Path

FAILED_PATTERNS = [
    re.compile(r"Failed password for (?:invalid user )?(\S+) from (\d+\.\d+\.\d+\.\d+)"),
    re.compile(r"Connection closed by authenticating user (\S+) (\d+\.\d+\.\d+\.\d+)"),
]


def analyze_auth_log(log_path: Path, threshold: int = 5) -> dict[str, int]:
    ip_counter: Counter[str] = Counter()

    if not log_path.exists():
        raise FileNotFoundError(f"Файл лога не найден: {log_path}")

    with log_path.open("r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            for pattern in FAILED_PATTERNS:
                match = pattern.search(line)
                if match:
                    ip = match.group(2)
                    ip_counter[ip] += 1
                    break

    return {ip: count for ip, count in ip_counter.most_common() if count >= threshold}


def main() -> None:
    parser = argparse.ArgumentParser(description="Анализ попыток подбора SSH по логам Linux")
    parser.add_argument(
        "--log",
        type=Path,
        default=Path("/var/log/auth.log"),
        help="Путь к файлу лога (по умолчанию /var/log/auth.log)",
    )
    parser.add_argument(
        "--threshold",
        type=int,
        default=5,
        help="Порог неудачных попыток для пометки IP как подозрительного",
    )
    args = parser.parse_args()

    suspicious = analyze_auth_log(args.log, args.threshold)
    if not suspicious:
        print("Подозрительных IP с превышением порога не обнаружено.")
        return

    print(f"Подозрительные IP (попыток >= {args.threshold}):")
    for ip, count in suspicious.items():
        print(f"  - {ip}: {count} попыток")


if __name__ == "__main__":
    main()
