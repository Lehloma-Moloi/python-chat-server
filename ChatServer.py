from threading import *
from socket import *
import sqlite3
import os
import datetime #for timestamps on messages

serverPort =55555
serverSocket = socket(AF_INET, SOCK_STREAM)
serverSocket.bind(("localhost", serverPort))
serverSocket.listen()

# keep track og online users
clients =[] 
usernames =[]
ipAddresses = []
udpPorts = []
activep ={}
activeg={}

lock =Lock()

# menu for user to select option - used chatgpt for formatting
menu = """
==================================================
             WELCOME TO THE SERVER       
==================================================
             COMMAND INSTRUCTIONS              
                                                  
 PRIVATE CHAT:                                 
    Text  : private [username] [message]          
    Media : private [username] FILE [filepath]    
                                                  
 GROUP CHAT:                                   
    Create: create [groupname] [user1] [user2] ...    
    Join  : join [groupname]                      
    Chat  : groupchat [groupname]                 
    Media : groupchat [groupname] FILE [filepath] 
    Exit  : leave                                 
                                                  
 SYSTEM:                                       
    Status: view (See online users & groups)      
    Quit  : exit                                  
==================================================
    """

def receive():
    while True:
        client, addr = serverSocket.accept()
        print("connection from" + str(addr))  
        # IMMEDIATELY hand them off to a worker thread. No waiting!
        Thread(target=handle_login, args=(client, addr)).start() #creates new thread for each client

def handle_login(client, addr): #no more waiting, multiple threads can log in at the same time
    try: 
        # open database
        db = sqlite3.connect("DataB.db")  
        cursor =db.cursor()

        # Create Offline table if it doesn't exist
        cursor.execute("CREATE TABLE IF NOT EXISTS OfflineMessages (Recipient TEXT, Sender TEXT, Message TEXT)")
        db.commit()
        client.send('Would you like to Signup or Login? \n'.encode('ascii'))

        while True:
            log=client.recv(1024).decode('ascii').lower().strip() # read user input

            # if user wants to signup
            if log =='signup':
                client.send('Enter a username:\n'.encode('ascii')) 
                user = (client.recv(1024).decode('ascii')).strip() # get user input
                client.send('Create a password:\n'.encode('ascii'))
                pw = (client.recv(1024).decode('ascii')).strip() # user input

                # check if username already exists
                try: 
                    cursor.execute('insert into Login values (?,?)',(user,pw))
                    db.commit()
                    client.send('Signup successful'.encode('ascii')) 
                    break     
                except sqlite3.IntegrityError as e:
                    client.send("Error: username already exists".encode('ascii'))            
                    
            # if user wants to login
            elif log=='login':
                client.send('Enter username:\n'.encode('ascii'))
                user = (client.recv(1024).decode('ascii')).strip() # user input
                client.send('Enter password:\n'.encode('ascii'))
                pw = (client.recv(1024).decode('ascii')).strip() # user input

                # check if login details exist in database
                cursor.execute('Select * from Login where Name = ? and Password =?', (user, pw))
                if cursor.fetchall():
                    client.send("Login successful!".encode('ascii'))
                    break
                else:
                    client.send("Login failed".encode('ascii'))   
            else:
                client.send("Error, unknown command \nPlease enter signup or login: ".encode('ascii')) 
        
        #offline messages check
        cursor.execute("SELECT Sender, Message FROM OfflineMessages WHERE Recipient = ?", (user,))
        missed = cursor.fetchall()
        if missed:
            client.send("\nYou received the following messages while offline:\n".encode('ascii'))
            for msg in missed:
                client.send(("[Offline message] " +  msg[0] + ": " +  msg[1]).encode('ascii'))
            cursor.execute("DELETE FROM OfflineMessages WHERE Recipient = ?", (user,))
            db.commit()
        
        db.close()  
        client.send("SEND_UDP_PORT".encode('ascii'))
        udp_port = int(client.recv(1024).decode())
        with lock: 
            # add users to online lists
            usernames.append(user) 
            clients.append(client)
            ipAddresses.append(addr[0])
            udpPorts.append(udp_port)

        messages(client) #clients now move to the chat phase
    except Exception as e: #incase client crashes unexpectedly, close the connection
        print(f"Login failed for {addr}:  {e}")
        client.close()
   

def messages(client):
    username = usernames[clients.index(client)]

    # menu for user to select option
    client.send(menu.encode('ascii'))

    while True:
        try:
            message = client.recv(1024).decode('ascii') #user input
            
            if not message: #if client disconnects
                break
            
            m = message.strip().split()
            if not m:
                break

           # if user wants to exit
            if m[0].lower() == 'exit': #and username in activep:
                with lock:
                    index = clients.index(client)
                    clients.pop(index)
                    usernames.pop(index)
                    ipAddresses.pop(index)
                    udpPorts.pop(index)

                    del activep[username]

                    if username in activeg:
                        del activeg[username]

                client.close()
                print(username + " disconnected")
                break

            # to stop message in group chat
            elif m[0].lower() == 'leave':
                if username in activeg:
                    del activeg[username]
                    client.send("Stopped messaging group chat".encode('ascii'))
                else:
                    client.send("You are not in a group chat.".encode('ascii'))
            
            # view online users and groupchats
            elif m[0].lower() == 'view':
                view(client)
            # private one-one messaging
            elif m[0].lower() == 'private':
                private(message, client, username)
            # join a group
            elif m[0].lower() == 'join':
                join(message, client, username)
            # create a group
            elif m[0].lower() == 'create':
                create(message, client, username)
            # message groupchat
            elif m[0].lower() == 'groupchat':
                groupchat(message, client, username)
            elif username in activep:
                other =activep[username]
                clients[usernames.index(other)].send(("Private message from " + username + ": " + message).encode('ascii'))  

            elif username in activeg:
                for mem in activeg[username]:
                    if mem in usernames:
                        if mem == username:
                            continue
                        time = datetime.datetime.now().strftime("%H:%M")
                        clients[usernames.index(mem)].send((f"[{time}] Group message from {username}: {message}").encode('ascii')) 
            
        except Exception as e:
            print("Error: ", str(e))
            with lock:
                index = clients.index(client)
                clients.pop(index)
                ipAddresses.pop(index)
                udpPorts.pop(index)
                user_leaving = usernames.pop(index)
                activep.pop(user_leaving, None)
                activeg.pop(user_leaving, None)
            client.close()       
            print("Connection closed for " + user_leaving)     
            break

# private username message
def private(message, client, u):
    m = message.split()
    
   # if incorrect message format entered
    if len(m) < 3:
        client.send("Invalid format - should be: private recipient message OR private username FILE path".encode('ascii'))
        return
    # else find user in online list 
    target = m[1].strip()
    
    if target not in usernames:
        # If it's a file, we can't save it offline
        if len(m) >= 4 and m[2] == "FILE":
            client.send(f"User " + target + " is offline. Cannot send media.".encode('ascii'))
            return

        # If it's text, put it in the Voicemail
        a = " ".join(m[2:])
        db = sqlite3.connect("DataB.db")
        cursor = db.cursor()
        cursor.execute("INSERT INTO OfflineMessages (Recipient, Sender, Message) VALUES (?, ?, ?)", (target, u, a))
        db.commit()
        db.close()
        client.send("User offline. Message saved to their inbox.".encode('ascii'))
    
        return
    # for text messages
    if m[2].strip() != "FILE": 
        a = " ".join(m[2:])
        time = datetime.datetime.now().strftime("%H:%M") #timestamp
        clients[usernames.index(target)].send((f"[{time}] private message from {u}: {a}").encode('ascii'))
        return
    # for file transfer
    if len(m) < 4:
        client.send("Missing filepath".encode('ascii'))
        return
    filepath = m[3]
    target_ip = ipAddresses[usernames.index(target)]
    target_port = udpPorts[usernames.index(target)]
    filename = os.path.basename(filepath)
    client.send(f"SEND_MEDIA_TO {target_ip} {target_port} {filepath} {filename}".encode('ascii'))
    #inform recipient of incoming file
    clients[usernames.index(target)].send(f"INCOMING_FILE {filename}".encode('ascii'))

# join groupName 
def join(message, client, u):
    m = message.split()

    # if incorrect format
    if len(m)<2:
        client.send("Invalid formate - should be: join groupname".encode('ascii'))
        return

    # add member to data base
    db = sqlite3.connect("DataB.db")
    cursor =db.cursor()
    cursor.execute('SELECT Gname FROM Groups WHERE Gname = ?', (m[1],)) # find group
    if cursor.fetchall():
        cursor.execute('INSERT OR IGNORE INTO Groups VALUES (?,?)',(m[1],u))
        db.commit() 
        client.send(("Joined group " + m[1]).encode('ascii'))
        # notify other members of join
        cursor.execute('SELECT Member FROM Groups WHERE Gname = ?', (m[1],))
        members = cursor.fetchall()
        for member in members:
            mem = member[0]
            if mem in usernames and mem != u:
                idx = usernames.index(mem)
                clients[idx].send((u + " joined group " + m[1]).encode('ascii'))

    else:
        client.send("Error: Group doesn't exist".encode('ascii'))        
    db.close() 


# create groupName member1 member2...
def create(message, client, u):
    # open database
    db = sqlite3.connect("DataB.db")
    cursor = db.cursor()  

    m = message.split()

    if len(m) < 2:
        client.send("Usage: create groupname member1 member2 ...".encode('ascii'))
        db.close()
        return
    #check if group already exists
    cursor.execute("SELECT * FROM Groups WHERE Gname = ?", (m[1],))
    if cursor.fetchone():
        client.send("Group already exists".encode('ascii'))
        db.close()
        return

    try:
        cursor.execute('INSERT INTO Groups VALUES (?,?)',(m[1], u))
        members = m[2:]

        for user in members:
            cursor.execute('INSERT INTO Groups VALUES (?,?)',(m[1] ,user))
        db.commit()
        client.send("Group '" + m[1] + "' created".encode('ascii'))

    except Exception as e:
        client.send(("Error: " + str(e)).encode('ascii'))
    db.close()

# groupchat GroupName
def groupchat(message, client, u):
    m = message.split()
    if len(m) < 2:
        client.send("Usage: groupchat groupname message or groupchat groupname FILE path".encode('ascii'))
        return
    # open database
    db = sqlite3.connect("DataB.db")
    cursor = db.cursor()   

    cursor.execute('SELECT member FROM Groups WHERE Gname = ?', (m[1],))
    members = cursor.fetchall()
    db.close()

    if not members:
        client.send("Group does not exist".encode('ascii'))
        return

    lst=[]

    for row in members:
        lst.append(row[0])
    activeg[u]=lst

# Check if they want to send a file to the group
    if len(m) >= 4 and m[2] == "FILE":
        filepath = m[3]
        filename = os.path.basename(filepath)
        client.send(f"Sending {filename} to every group member in {m[1]}...".encode('ascii'))
        
        # Loop through everyone in the group and send the file
        for mem in lst:
            if mem in usernames and mem != u:
                idx = usernames.index(mem)
                target_ip = ipAddresses[idx]
                target_port = udpPorts[idx]
                
                # send file to this specific member
                client.send(f"SEND_MEDIA_TO {target_ip} {target_port} {filepath} {filename}".encode('ascii'))
                # Inform recipient of the file being sent
                clients[idx].send(f"INCOMING_FILE {m[1]}_{filename}".encode('ascii'))
    else:
        client.send((f"Chatting with group {m[1]}. Enter 'LEAVE' to exit").encode('ascii'))

          
def view(client):
    # show groups and active users
    db = sqlite3.connect("DataB.db")
    cursor = db.cursor()
    cursor.execute('Select distinct Gname from Groups')
    groups = cursor.fetchall()
    db.close()

    group_names = [row[0] for row in groups]

    # chatgpt helped with formatting
    message = (
        "Online users:\n"
        + "\n".join(usernames)
        + "\n\nGroups:\n"
        + "\n".join(group_names)
        + "\n" 
    )

    client.send(message.encode('ascii'))

receive()    
    