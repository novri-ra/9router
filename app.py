import os
import time
import tarfile
import threading
import subprocess
from pathlib import Path
from huggingface_hub import HfApi, hf_hub_download

# Konfigurasi Environment Variables
REPO_ID = os.environ.get("DATASET_REPO")
TOKEN = os.environ.get("HF_TOKEN")
BACKUP_FILE = "/tmp/9router_backup.tar.gz"
DATA_DIR = Path("./data")

# Pastikan folder data ada
DATA_DIR.mkdir(parents=True, exist_ok=True)

def extract_tar(path):
    with tarfile.open(path, "r:gz") as tar:
        tar.extractall(".")

def restore_data():
    if not REPO_ID or not TOKEN:
        print(">>> [Sync] Variabel HF_TOKEN / DATASET_REPO belum diset. Lewati restore.")
        return
    try:
        print(">>> [Sync] Mengunduh data backup dari Dataset...", flush=True)
        path = hf_hub_download(
            repo_id=REPO_ID,
            filename="9router_backup.tar.gz",
            repo_type="dataset",
            token=TOKEN,
        )
        extract_tar(path)
        print(">>> [Sync] Restore data berhasil!", flush=True)
    except Exception as e:
        print(f">>> [Sync] Lewati restore (mungkin ini run pertama): {e}", flush=True)

def backup_data():
    if not REPO_ID or not TOKEN or not DATA_DIR.exists():
        return
    try:
        print(">>> [Sync] Memulai auto-backup ke Dataset...", flush=True)
        with tarfile.open(BACKUP_FILE, "w:gz") as tar:
            tar.add(str(DATA_DIR), arcname="data")
        
        HfApi(token=TOKEN).upload_file(
            path_or_fileobj=BACKUP_FILE,
            path_in_repo="9router_backup.tar.gz",
            repo_id=REPO_ID,
            repo_type="dataset",
        )
        print(f">>> [Sync] Backup berhasil pada {time.strftime('%H:%M:%S')}", flush=True)
    except Exception as e:
        print(f">>> [Sync] Backup gagal: {e}", flush=True)

def backup_scheduler():
    while True:
        time.sleep(600) # Tunggu 600 detik (10 menit)
        backup_data()

if __name__ == "__main__":
    print("=== 1. Memulai Proses Restore Data ===")
    restore_data()

    print("=== 2. Menjalankan Auto-Backup (Setiap 10 Menit) ===")
    # Menjalankan fungsi backup di latar belakang tanpa mengganggu server utama
    threading.Thread(target=backup_scheduler, daemon=True).start()

    print("=== 3. Menginstal Dependensi ===")
    # Instal 9router secara lokal (tanpa flag -g) untuk menghindari batasan root
    subprocess.run(["npm", "install", "9router@latest"], check=False)
    subprocess.run(["npm", "install"], check=False)

    print("=== 4. Menjalankan 9router ===")
    # Menyiapkan variabel lingkungan agar dibaca oleh server.js
    env = os.environ.copy()
    env["PORT"] = "7860"
    env["HOSTNAME"] = "0.0.0.0"
    env["DATA_DIR"] = str(DATA_DIR.resolve())
    
    # Eksekusi server utama Node.js
    subprocess.run(["node", "server.js"], env=env)
