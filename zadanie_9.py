requests_log = [
    "10.0.0.1",
    "10.0.0.2",
    "10.0.0.2",
    "10.0.0.2",
    "192.168.1.15",
    "10.0.0.2",
]

threshold = 3
request_counts = {}
blocked_ips = set()

for ip in requests_log:
    request_counts[ip] = request_counts.get(ip, 0) + 1

    if request_counts[ip] >= threshold and ip not in blocked_ips:
        blocked_ips.add(ip)
        print(f"[ВНИМАНИЕ] Обнаружена активность с IP: {ip} (запросов: {request_counts[ip]})")
        print(f"Рекомендуемая команда для Linux: sudo ufw deny from {ip} to any")

print("\nИтоговая статистика запросов по IP:")
for ip, count in request_counts.items():
    status = "ПОДОЗРИТЕЛЬНЫЙ / ЗАБЛОКИРОВАН" if ip in blocked_ips else "НОРМА"
    print(f"  {ip}: {count} шт. -> {status}")
