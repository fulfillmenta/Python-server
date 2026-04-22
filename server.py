import asyncio
import random

alphabets = "abcdefghijklmnopqrstuvwxyz" 

class ClientInfo:
    username: str = None
    reader: asyncio.StreamReader = None
    writer: asyncio.StreamWriter = None

    def __init__(self, username, reader, writer):
        self.username = username
        self.reader = reader
        self.writer = writer


class SocketServer:
    server: asyncio.Server = None
    clients: list[ClientInfo] = []

    def __init__(self, host="localhost", port=3000):
        self.host = host
        self.port = port
        self.clients = []
    
    async def _init_server(self):
        server = await asyncio.start_server(self.client_callback, self.host, self.port)
        print(
            "SERVER IS UP AND RUNNING\n" 
            "To send private message type @receiver message" 
            "'[PAPA]' indicates private message\n"
            "To logout type '!!!'\n"
            "To check who is online type '###'\n" 
            "TO change username type '***'"
        )
        async with server:
            await server.serve_forever()

    def generate_username(self):
        username = ""
        for _ in range(3):
            username += random.choice(alphabets)

        for client in self.clients:
            if username == client.username:
                break

        return username
    

    async def client_callback(self, reader, writer):
        username = self.generate_username()
        client = ClientInfo(username, reader, writer)
        self.clients.append(client)
        await self.send_broadcast_message("SERVER", f"{username} has joined the chat")
        
        try:
            await self.listen(username, reader)
        finally:
            await self.logout(username)

    async def client_talks(self, sender, reader, message: str):

        if message == '###':
            get_user = self.get_all_usernames()
            await self.send_private_message("SERVER", sender, get_user)
            
        elif message == '***':
            await self.send_private_message('SERVER', sender,'enter new username')
            data = await reader.readline()
            new_username = data.decode().strip()
            new_name = await self.change_username(new_username, sender)
            return new_name
        
            
        elif message == '!!!':
            await self.logout(sender)


        elif message.startswith("@"):
            try:
                receiver, private_msg = self.extract_username_and_message(message)
                await self.send_private_message(sender, receiver, private_msg)
            except ValueError:
                await self.send_private_message("SERVER", sender, "PAPA: @username message")
        else:
            await self.send_broadcast_message(sender, message)
    
    async def listen(self, username: str, reader: asyncio.StreamReader):
        while True:
            data = await reader.readline()
            if not data:
                break
            message = data.decode().strip()
            if not message:
                continue
            username = await self.client_talks(username, reader, message)


    def extract_username_and_message(self, content: str):
        parts = content.split(' ', 1)
        if len(parts) < 2:
            raise ValueError
        username = parts[0][1:]
        message = parts[1]
        return username.strip(), message.strip()


    async def send_broadcast_message(self, username:str, message:str):
        message = f"{username}: {message}\n".encode()
        for client in self.clients:
                client.writer.write(message)
                await client.writer.drain()

    
    async def send_private_message(self, sender: str, receiver: str, message: str, send_failure: bool = True):
        found = False
        for client in self.clients:
            if client.username == receiver:
                client.writer.write(f"{sender} [PAPA]: {message}\n".encode())
                await client.writer.drain()
                found = True
                break
    
        if not found and send_failure:
            for client in self.clients:
                if client.username == sender:
                    client.writer.write(f"SYSTEM: @{receiver} is not online\n".encode())
                    await client.writer.drain ()
                    break

    async def logout(self, target_username):
        for client in list(self.clients):
            if client.username == target_username:
                client.writer.close()
                await client.writer.wait_closed()
                self.clients.remove(client)
                await self.send_broadcast_message("SERVER", f"{target_username} has logged out.")
                break

        
    def get_all_usernames(self):
        if not self.clients:
            return 'No user online'
    
        usernames = []
        for client in self.clients:
            if client.username:
                usernames.append(client.username)
            
        return ', '.join(usernames)


    async def change_username(self, new_username, old_username):
        for client in self.clients:
            if client.username == new_username:
                await self.send_private_message('SERVER', old_username, f'{new_username} is already taken.')
                return old_username

        for client in self.clients:
            if client.username == old_username:
                client.username = new_username
                await self.send_broadcast_message('SERVER', f'{old_username} has changed their username to {new_username}')
                return new_username
            
server = SocketServer()
asyncio.run(server._init_server())