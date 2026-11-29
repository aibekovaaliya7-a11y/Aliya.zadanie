import datetime
import psutil
from docx import Document


def monitor_network():
    txt_file = "network_connections.txt"
    docx_file = "network_connections.docx"

    doc = Document()
    doc.add_heading("Отчет мониторинга сетевых подключений (IP и PORT)", level=1)

    records = []

    print("--- Запуск проверки сетевых подключений ---")
   
    for conn in psutil.net_connections(kind="inet"):
      
        if conn.raddr:
            
            timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]

            local_ip, local_port = conn.laddr.ip, conn.laddr.port
            remote_ip, remote_port = conn.raddr.ip, conn.raddr.port

           
            is_suspicious = remote_port not in (80, 443)
            warning_tag = " [ВНИМАНИЕ: Нестандартный порт!]" if is_suspicious else ""

            if is_suspicious:
                
                print(
                    f"[{timestamp}] [ВНИМАНИЕ: Нестандартный порт!] "
                    f"Соединение: {local_ip}:{local_port} -> {remote_ip}:{remote_port}"
                )

            log_entry = (
                f"[{timestamp}] IP назначения: {remote_ip} | PORT: {remote_port} "
                f"(Локальный: {local_ip}:{local_port}){warning_tag}"
            )
            records.append((log_entry, is_suspicious))

  
    with open(txt_file, "w", encoding="utf-8") as f:
        for entry, _ in records:
            f.write(entry + "\n")

 
    for entry, is_suspicious in records:
        p = doc.add_paragraph()
        run = p.add_run(entry)
        if is_suspicious:
            run.bold = True

    doc.save(docx_file)
    print(f"--- Готово! Записано {len(records)} записей в {txt_file} и {docx_file} ---")


if __name__ == "__main__":
    monitor_network()