import socket
import sys
import os
import threading

def handle_client(client_socket, addr, replica_id):
    # Faz as conexões do servidor primário
    try:
        # Recebe os dados do cliente
        data = client_socket.recv(1024).decode()
        
        if data.startswith("UPLOAD"):
            parts = data.split(":")

            if len(parts) >= 4:
                client_id = parts[1]
                filename = parts[2]
                filesize = int(parts[3])
                
                print(f"[Réplica {replica_id}] Recebendo arquivo '{filename}' ({filesize} bytes) do cliente {client_id}...")
                
                # Cria diretório para o cliente se não existir
                client_dir = f"replica_{replica_id}/cliente_{client_id}"
                os.makedirs(client_dir, exist_ok=True)
                
                # Caminho completo do arquivo
                filepath = os.path.join(client_dir, filename)
                
                # Recebe arquivo em blocos
                with open(filepath, 'wb') as f:
                    bytes_received = 0
                    while bytes_received < filesize:
                        # Limitar para não ler além do filesize
                        remaining = filesize - bytes_received
                        chunk_size = 4096 if remaining > 4096 else remaining
                        chunk = client_socket.recv(chunk_size)
                        if not chunk:
                            break
                        f.write(chunk)
                        bytes_received += len(chunk)
                
                print(f"[Réplica {replica_id}] Arquivo '{filename}' recebido e armazenado")
                
                # Enviar confirmação
                client_socket.send(f"OK:{filename}".encode())
            else:
                print(f"[Réplica {replica_id}] Formato inválido: {data}")
                client_socket.send(f"ERRO: Formato inválido".encode())
            
        elif data == "LIST":
            # Listar arquivos de todos os clientes
            all_files = []
            if os.path.exists(f"replica_{replica_id}"):
                for client_folder in os.listdir(f"replica_{replica_id}"):
                    client_path = os.path.join(f"replica_{replica_id}", client_folder)
                    if os.path.isdir(client_path):
                        for file in os.listdir(client_path):
                            all_files.append(file)
            
            file_list = " ".join(all_files)
            client_socket.send(file_list.encode())
            
    except Exception as e:
        print(f"[Réplica {replica_id}] Erro: {e}")
    finally:
        client_socket.close()

def main():
    if len(sys.argv) != 2:
        print("Uso: python replica.py <porta>")
        sys.exit(1)
    
    porta = int(sys.argv[1])
    replica_id = porta % 10  # ID baseado na porta
    
    # Cria diretório para essa réplica
    os.makedirs(f"replica_{replica_id}", exist_ok=True)
    
    # Configura servidor
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(('0.0.0.0', porta))
    server.listen(5)
    
    print(f"Servidor Réplica {replica_id} escutando na porta {porta}...")
    
    while True:
        client_socket, addr = server.accept()
        client_handler = threading.Thread(
            target=handle_client,
            args=(client_socket, addr, replica_id)
        )
        client_handler.start()

if __name__ == "__main__":
    main()