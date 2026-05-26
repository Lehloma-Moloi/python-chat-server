from threading import *
from socket import *

serverName ="localhost"
serverPort=55555
client =socket(AF_INET, SOCK_STREAM)
client.connect((serverName, serverPort))

# automatically choose a free UDP port
mediaSocket = socket(AF_INET, SOCK_DGRAM)
mediaSocket.bind(('', 0))
mediaPort = mediaSocket.getsockname()[1]

expected_file = "unknown_received_file.dat"

message = client.recv(1024).decode()
client.send(input(message).encode())
message = client.recv(1024).decode()
client.send(input(message).encode())
message = client.recv(1024).decode()
client.send(input(message).encode())
print(client.recv(1024).decode())

def receive():
    while True:
        try:
            message =client.recv(1024).decode('ascii')
            if message == "SEND_UDP_PORT":
                client.send(str(mediaPort).encode())
            elif message.startswith("INCOMING_FILE"):
                global expected_file
                expected_file = message.split()[1]
                print(f"Incoming file: {expected_file}")
            elif message.startswith("SEND_MEDIA_TO"):
                parts = message.split()
                target_ip = parts[1]
                target_port = int(parts[2])
                filepath = parts[3]
                filename = parts[4]

                sendMedia(filepath, target_ip, target_port)
            else:
                print(message)

            if not message:
                break
        except Exception as e:
            print("Server error", e)
            client.close()
            break
        
def write():
    while True:
        sentence =input('')

        # to exit
        if sentence.lower() == "exit":
            client.close()
            break

        client.send(sentence.encode('ascii'))

def sendMedia(filepath, target, port):
    try:
        with open(filepath, "rb") as file:
            while True:
                data = file.read(4096)
                if not data:
                    mediaSocket.sendto(b"END", (target, port))
                    break
                mediaSocket.sendto(data, (target, port))

        print("File sent:", filepath)

    except:
        print("File not found:", filepath)

def receiveMedia():
    global expected_file
    while True:
        try:
            data, addr = mediaSocket.recvfrom(4096)
            if data == b"END":
                print(f"File {expected_file} received successfully!")
                expected_file = "unknown_received_file.dat"
            else:
                with open(expected_file, "ab") as file:
                    file.write(data)
        except Exception as e:
            print("Media error:", e)
            break



receive_thread = Thread(target=receive)
receive_thread.start()
    
write_thread = Thread(target=write)
write_thread.start()

Thread(target=receiveMedia).start()
