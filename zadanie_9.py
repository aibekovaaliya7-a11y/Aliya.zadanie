import ipaddress
import re
import socket
from collections import Counter
from pathlib import Path

TCP_STATES = {
    "01": "ESTABLISHED",
    "02": "SYN_SENT",
    "03": "SYN_RECV",
    "0A": "LISTEN",
}

FAILED_SSH_RE = re.compile(r"Failed password for (?:invalid user )?\S+ from (\d+\.\d+\.\d+\.\d+)")


def hex_to_ipv4(hex_ip: str) -> str:
    return socket.inet_ntoa(bytes.fromhex(hex_ip)[::-1])


def hex_to_port(hex_port: str) -> int:
    return int(hex_port, 16)


def check_tcp_connections(proc_path: Path = Path("/proc/net/tcp")) -> list[str]:
    if not proc_path.exists():
        return ["Файл /proc/net/tcp доступен в среде Linux."]

    result = []
    for line in proc_path.read_text(encoding="utf-8", errors="ignore").strip().splitlines()[1:]:
        parts = line.split()
        if len(parts) < 4:
            continue
        state = TCP_STATES.get(parts[3].upper())
        if state in ("LISTEN", "ESTABLISHED"):
            local = f"{hex_to_ipv4(parts[1].split(':')[0])}:{hex_to_port(parts[1].split(':')[1])}"
            remote = f"{hex_to_ipv4(parts[2].split(':')[0])}:{hex_to_port(parts[2].split(':')[1])}"
            result.append(f"[{state}] {local} -> {remote}")
    return result


def find_brute_force_ips(log_path: Path, threshold: int = 5) -> list[tuple[str, int]]:
    if not log_path.exists():
        return []

    counts: Counter[str] = Counter()
    for line in log_path.open("r", encoding="utf-8", errors="ignore"):
        match = FAILED_SSH_RE.search(line)
        if match:
            counts[match.group(1)] += 1

    return [(ip, cnt) for ip, cnt in counts.most_common() if cnt >= threshold]


def generate_ufw_rules(ssh_port: int = 22, suspicious_ips: list[str] | None = None) -> list[str]:
    rules = [
        "sudo ufw default deny incoming",
        "sudo ufw default allow outgoing",
        f"sudo ufw limit {ssh_port}/tcp",
    ]
    for ip in suspicious_ips or []:
        try:
            ipaddress.ip_address(ip)
            rules.append(f"sudo ufw deny from {ip} to any")
        except ValueError:
            pass
    return rules


def main() -> None:
    print("=== 1. Активные и слушающие TCP-соединения ===")
    for conn in check_tcp_connections():
        print(" ", conn)

    log_file = Path("/var/log/auth.log")
    suspicious = find_brute_force_ips(log_file, threshold=5)
    print("\n=== 2. Подозрительные IP (подбор SSH) ===")
    if suspicious:
        for ip, cnt in suspicious:
            print(f"  {ip}: {cnt} неудачных попыток")
    else:
        print("  Подозрительных IP не найдено или лог недоступен.")

    print("\n=== 3. Рекомендуемые правила защиты UFW ===")
    for rule in generate_ufw_rules(22, [ip for ip, _ in suspicious]):
        print(" ", rule)


if __name__ == "__main__":
    main()