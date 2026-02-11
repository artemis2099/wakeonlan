
import socket
import time
import os
import re
import subprocess
import argparse
import struct

# ==========================================
# Utilidad Wake on LAN profesional
# ==========================================

def is_mac(value):
    return re.match(r"^([0-9A-Fa-f]{2}[:\-]){5}([0-9A-Fa-f]{2})$", value)

def is_ip(value):
    try:
        socket.inet_aton(value)
        return True
    except:
        return False

# Detecta IP local usada para salida
def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.connect(("8.8.8.8", 80))
    ip = s.getsockname()[0]
    s.close()
    return ip

# Obtiene broadcast desde tabla de rutas
def get_broadcast():

    if os.name == "nt":
        out = subprocess.check_output("ipconfig", shell=True).decode(errors="ignore")
        for line in out.splitlines():
            if "IPv4" in line:
                return None

    else:
        out = subprocess.check_output(["ip", "route"]).decode()
        for line in out.splitlines():
            if "src" in line:
                parts = line.split()
                if "brd" in parts:
                    return parts[parts.index("brd")+1]

    return None

def get_mac_from_ip(ip):

    param = "-n" if os.name == "nt" else "-c"
    os.system(f"ping {param} 1 {ip} >/dev/null 2>&1")

    if os.name == "nt":
        arp = subprocess.check_output("arp -a", shell=True).decode()
    else:
        arp = subprocess.check_output(["arp", "-n"]).decode()

    for line in arp.splitlines():
        if ip in line:
            for part in line.split():
                if is_mac(part):
                    return part
    return None

def send_magic(mac, broadcast):

    mac = mac.replace(":", "").replace("-", "")
    mac_bytes = bytes.fromhex(mac)

    packet = b'\xff'*6 + mac_bytes*16

    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)

    s.sendto(packet, (broadcast, 9))
    s.close()

    print(f"[+] Magic Packet enviado a {broadcast}")

def ping_host(ip):

    param = "-n" if os.name == "nt" else "-c"
    return os.system(f"ping {param} 1 {ip}") == 0

# ======================= MAIN =======================

parser = argparse.ArgumentParser(description="WOL profesional")
parser.add_argument("target", help="MAC o IP del equipo")
parser.add_argument("--broadcast", action="store_true", help="Usar broadcast de subred")

args = parser.parse_args()

target = args.target

mac = None
ip = None

if is_mac(target):
    mac = target
    print("[*] MAC detectada")

elif is_ip(target):
    ip = target
    print("[*] IP detectada, resolviendo MAC...")
    mac = get_mac_from_ip(ip)

    if not mac:
        print("[-] No se pudo obtener MAC")
        exit()

    print(f"[+] MAC encontrada: {mac}")

else:
    print("[-] Entrada inválida")
    exit()

local_ip = get_local_ip()
print(f"[*] Interfaz activa IP: {local_ip}")

broadcast = "<broadcast>"

if args.broadcast:
    brd = get_broadcast()
    if brd:
        broadcast = brd
        print(f"[+] Broadcast detectado: {broadcast}")
    else:
        print("[!] No se pudo detectar broadcast, usando genérico")

send_magic(mac, broadcast)

if ip:
    print("[*] Esperando 15 segundos...")
    time.sleep(15)

    print("[*] Haciendo ping...")

    if ping_host(ip):
        print("\n[✓] Equipo ENCENDIDO")
    else:
        print("\n[!] Sin respuesta")

print("\nProceso terminado\n")