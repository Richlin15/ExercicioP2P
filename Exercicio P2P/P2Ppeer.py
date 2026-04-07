import socket
import threading
import os

# Configurações básicas
FOLDER_PATH = "meus_musicas"  
PORT = 5000                  
BUFFER_SIZE = 1024

# Cria a pasta se ela não existir
if not os.path.exists(FOLDER_PATH):
    os.makedirs(FOLDER_PATH)

def handle_client(conn, addr):
    print(f"[LOG] Conexão recebida de {addr}")
    try:
        while True:
            data = conn.recv(BUFFER_SIZE)
            if not data: break
            
            cmd = data.decode().strip()

            if cmd == 'LIST':
                files = [f for f in os.listdir(FOLDER_PATH) if f.endswith('.mp3')]
                response = "\n".join(files) if files else "Nenhum arquivo MP3 encontrado."
                conn.send(response.encode())

            # Lógica para ENVIAR arquivo (Download para o outro peer)
            elif cmd.startswith('GET'):
                filename = cmd.split(' ', 1)[1]
                filepath = os.path.join(FOLDER_PATH, filename)
                
                if os.path.exists(filepath):
                    conn.send(b'START') # Sinaliza que vai começar o envio
                    with open(filepath, 'rb') as f:
                        while (chunk := f.read(BUFFER_SIZE)):
                            conn.send(chunk)
                    print(f"[LOG] Arquivo {filename} enviado com sucesso.")
                else:
                    conn.send(b'ERROR: Arquivo nao encontrado.')
            
            break 
    except Exception as e:
        print(f"[ERRO] Falha na comunicação: {e}")
    finally:
        conn.close()

def run_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(('0.0.0.0', PORT))
    server.listen(10)
    print(f"[SERVIDOR] Rodando na porta {PORT}...")
    
    while True:
        conn, addr = server.accept()
        t = threading.Thread(target=handle_client, args=(conn, addr))
        t.daemon = True # Garante que a thread feche ao fechar o programa
        t.start()

def request_file(ip):
    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        client.connect((ip, PORT))
        
        mode = input("Digite LIST para ver arquivos ou GET [nome] para baixar: ")
        client.send(mode.encode())

        if mode == 'LIST':
            response = client.recv(4096).decode()
            print(f"\n--- Arquivos em {ip} ---\n{response}\n")
        
        elif mode.startswith('GET'):
            filename = mode.split(' ', 1)[1]
            signal = client.recv(BUFFER_SIZE)
            
            if signal == b'START':
                with open(f"download_{filename}", 'wb') as f:
                    while True:
                        data = client.recv(BUFFER_SIZE)
                        if not data: break
                        f.write(data)
                print(f"[LOG] Download de {filename} concluído!")
            else:
                print(f"[ERRO] {signal.decode()}")
                
    except Exception as e:
        print(f"[ERRO] Nao foi possível conectar em {ip}: {e}")
    finally:
        client.close()

if __name__ == "__main__":
    server_thread = threading.Thread(target=run_server)
    server_thread.daemon = True
    server_thread.start()

    while True:
        print("\n1. Listar/Baixar de outro Peer")
        print("2. Sair")
        opcao = input("Escolha: ")
        
        if opcao == '1':
            target_ip = input("Digite o IP do outro Peer (ou localhost): ")
            request_file(target_ip)
        elif opcao == '2':
            break