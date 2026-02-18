import socket
import sys
import os
import threading
import time

class ServidorPrimario:

    def __init__(self, porta, replicas):
        self.porta = porta
        self.replicas = replicas  # Lista de portas das réplicas
        
        # Cria diretório para armazenamento local
        os.makedirs("servidor_primario", exist_ok=True)
    
    def replicar_arquivo(self, client_id, filename, filepath):
        # Replica o arquivo para todas as réplicas
        resultados = []
        
        # Ler tamanho do arquivo
        filesize = os.path.getsize(filepath)
        
        for i, replica_port in enumerate(self.replicas):
            try:
                # Conectar à réplica
                replica_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                replica_socket.connect(('127.0.0.1', replica_port))
                
                # Enviar metadados em uma única mensagem
                metadata = f"UPLOAD:{client_id}:{filename}:{filesize}"
                replica_socket.send(metadata.encode())
                
                # Pausa para garantir recebimento
                time.sleep(0.05)
                
                # Enviar arquivo em blocos
                with open(filepath, 'rb') as f:
                    bytes_sent = 0
                    while bytes_sent < filesize:
                        chunk = f.read(4096)
                        if not chunk:
                            break
                        replica_socket.send(chunk)
                        bytes_sent += len(chunk)
                
                # Receber confirmação
                response = replica_socket.recv(1024).decode()
                resultados.append(f"[Réplica {i+1}] {response}")
                replica_socket.close()
                
            except Exception as e:
                resultados.append(f"[Réplica {i+1}] ERRO: {e}")
        
        return resultados
    
    def listar_arquivos(self, client_id):
        # Lista arquivos do cliente
        arquivos = []
        client_dir = f"servidor_primario/cliente_{client_id}"
        
        if os.path.exists(client_dir):
            for file in os.listdir(client_dir):
                arquivos.append(file)
        
        return arquivos
    
    def handle_cliente(self, client_socket, addr):
        # Lida com conexões de clientes
        try:
            # Recebe identificador do cliente
            client_id = client_socket.recv(1024).decode()
            print(f"Conexão com cliente [{client_id}] estabelecida.")
            
            while True:
                # Recebe comando do cliente
                data = client_socket.recv(1024).decode()
                if not data:
                    break
                
                if data.startswith("UPLOAD:"):
                    parts = data.split(":")
                    if len(parts) >= 3:
                        filename = parts[1]
                        filesize = int(parts[2])
                        print(f"Operação solicitada: upload")
                        print(f"Arquivo '{filename}' ({filesize} bytes) recebido. Armazenamento local concluído.")
                        
                        # Cria diretório do cliente
                        client_dir = f"servidor_primario/cliente_{client_id}"
                        os.makedirs(client_dir, exist_ok=True)
                        
                        # Salva arquivo localmente
                        filepath = os.path.join(client_dir, filename)
                        
                        # Recebe conteúdo do arquivo
                        with open(filepath, 'wb') as f:
                            bytes_received = 0
                            while bytes_received < filesize:
                                # Calcula quanto falta receber
                                remaining = filesize - bytes_received
                                chunk_size = 4096 if remaining > 4096 else remaining
                                
                                chunk = client_socket.recv(chunk_size)
                                if not chunk:
                                    break
                                f.write(chunk)
                                bytes_received += len(chunk)
                        
                        print(f"Iniciando processo de replicação...")
                        
                        # Replicar para as réplicas
                        resultados = self.replicar_arquivo(client_id, filename, filepath)
                        
                        for resultado in resultados:
                            print(resultado)
                        
                        print("Replicação concluída com sucesso. Enviando confirmação ao cliente.")
                        
                        # Enviar confirmação ao cliente
                        num_replicas = len(self.replicas)
                        client_socket.send(f"SUCESSO:Arquivo '{filename}' replicado com sucesso para {num_replicas} servidores réplica.".encode())
                    else:
                        print(f"Formato inválido: {data}")
                
                elif data == "LIST":
                    print("Operação solicitada: list")
                    print("Recuperando listagem dos arquivos locais.")
                    
                    # Listar arquivos
                    arquivos = self.listar_arquivos(client_id)
                    
                    if arquivos:
                        file_list = " ".join(arquivos)
                    else:
                        file_list = "Nenhum arquivo encontrado."
                    
                    print("Enviando informações ao cliente.")
                    client_socket.send(file_list.encode())
                
                elif data == "EXIT":
                    print(f"Cliente [{client_id}] desconectado.")
                    break
                    
        except Exception as e:
            print(f"Erro com cliente [{client_id}]: {e}")
        finally:
            client_socket.close()
    
    def iniciar(self):
        # Inicia o servidor primário
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind(('0.0.0.0', self.porta))
        server.listen(5)
        
        print(f"Servidor Primário escutando na porta {self.porta}...")
        print(f"Réplicas configuradas ({len(self.replicas)}): {self.replicas}")
        
        while True:
            client_socket, addr = server.accept()
            client_handler = threading.Thread(
                target=self.handle_cliente,
                args=(client_socket, addr)
            )
            client_handler.start()

def main():
    if len(sys.argv) < 2:
        sys.exit(1)
    
    porta_servidor = int(sys.argv[1])
    
    # Coleta portas das réplicas
    replicas = []
    
    if len(sys.argv) > 2:
        for arg in sys.argv[2:]:
            try:
                port = int(arg)
                if port < 1024 or port > 65535:
                    print(f"Aviso: Porta {port} fora da faixa recomendada (1024-65535)")
                replicas.append(port)
            except ValueError:
                print(f"Erro: Porta inválida '{arg}'. Deve ser um número.")
                sys.exit(1)
    else:
        # Valores padrão: 3 réplicas
        replicas = [9000, 9001, 9002]
        print(f"Usando 3 réplicas padrão: {replicas}")
    
    print(f"Servidor configurado com {len(replicas)} réplica(s): {replicas}")
    
    servidor = ServidorPrimario(porta_servidor, replicas)
    servidor.iniciar()


if __name__ == "__main__":
    main()