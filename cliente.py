import socket
import sys
import os

class Cliente:

    def __init__(self, client_id, host, porta):
        
        self.client_id = client_id
        self.host = host
        self.porta = porta
        self.socket = None
    
    def conectar(self):
        # Fazendo conexão com o servidor primário
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((self.host, self.porta))
            
            # Aqui é enviado a identificação do cliente
            self.socket.send(self.client_id.encode())
            
            print(f"Conexão criada com o servidor primário.")
            return True
        
        except Exception as e:
            print(f"Erro ao conectar: {e}")
            return False
    
    def upload(self, filepath):
        # Aqui é onde é enviado os arquivos para o servidor
        try:
            # Para limpar
            filepath = filepath.strip()
            
            # Se for caminho relativo (não começa com /), adicionar pasta atual
            if not os.path.isabs(filepath) and not filepath.startswith('/'):
                filepath = os.path.join(os.getcwd(), filepath)
            
            # Aqui é verificado se existe o arquivo
            if not os.path.exists(filepath):
                print(f"  Erro: Arquivo '{filepath}' não encontrado.")
                print(f"  Pasta atual: {os.getcwd()}")
                return False
        
            filename = os.path.basename(filepath)
            filesize = os.path.getsize(filepath)
            
            print(f"Enviando arquivo '{filename}'...")
            
            mensagem = f"UPLOAD:{filename}:{filesize}"
            self.socket.send(mensagem.encode())
            
            # Aqui é onde lê os bytes
            with open(filepath, 'rb') as f:
                bytes_sent = 0
                while bytes_sent < filesize:
                    chunk = f.read(4096)
                    if not chunk:
                        break
                    self.socket.send(chunk)
                    bytes_sent += len(chunk)
            
            resposta = self.socket.recv(1024).decode()

            print(resposta)
            return True
            
        except Exception as e:
            print(f"Erro durante upload: {e}")
            return False
    
    def listar(self):
        # Aqui é onde o cliente solicita a listagem
        try:
            self.socket.send("LIST".encode())
            
            # Recebe lista de arquivos
            arquivos = self.socket.recv(4096).decode()
            
            if arquivos:
                print(arquivos)
            else:
                print("Nenhum arquivo encontrado.")
                
            return True
            
        except Exception as e:
            print(f"Erro ao listar arquivos: {e}")
            return False
    
    def desconectar(self):
        # Desconecta do servidor
        try:
            self.socket.send("EXIT".encode())
            self.socket.close()
            print("Conexão encerrada.")
        except:
            pass
    
    def iniciar_cli(self):
        # Inicia interface do cliente
        print(f"Cliente {self.client_id} pronto.")
        print("Comandos disponíveis:")
        print("  upload <caminho_arquivo> - Envia arquivo")
        print("  list - Lista arquivos")
        print("  exit - Sair")
        print()
        
        while True:
            try:
                comando = input("> ").strip()
                
                if comando.startswith("upload"):
                    # Pegar tudo depois de "upload "
                    caminho = comando[6:].strip()  # 6 = len("upload")
                    
                    if caminho:
                        self.upload(caminho)
                    else:
                        print("Uso: upload <caminho_arquivo>")
                
                elif comando == "list":
                    self.listar()
                
                elif comando == "exit":
                    self.desconectar()
                    break
                
                else:
                    print("Comando inválido. Use: upload, list ou exit")
                    
            except KeyboardInterrupt:
                print("\nDesconectando...")
                self.desconectar()
                break
            except Exception as e:
                print(f"Erro: {e}")

def main():
    if len(sys.argv) != 4:
        print("Uso: python cliente.py <client_id> <host> <porta>")
        print("Exemplo: python cliente.py 1 127.0.0.1 8500")
        sys.exit(1)
    
    client_id = sys.argv[1]
    host = sys.argv[2]
    porta = int(sys.argv[3])
    
    cliente = Cliente(client_id, host, porta)
    
    if cliente.conectar():
        cliente.iniciar_cli()
    else:
        print("Falha ao conectar ao servidor.")

if __name__ == "__main__":
    main()