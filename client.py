import asyncio

async def listen_server(reader):
    while True:
        data = await reader.readline()
        if not data:
            break
        print(data.decode().strip())

async def send_messages(writer):
    while True:
        message = await asyncio.to_thread(input, "")
        if not message.strip():
            continue

        writer.write(f"{message}\n".encode())
        await writer.drain()

        if message == "!!!":
            print("Logging out...")
            break

async def main():
    reader, writer = await asyncio.open_connection("localhost", 3000)
    print("Connection to SERVER is secured")

    listen_task = asyncio.create_task(listen_server(reader))
    send_task = asyncio.create_task(send_messages(writer))

    await asyncio.wait(
        [listen_task, send_task],
        return_when=asyncio.FIRST_COMPLETED
    )

    writer.close()
    await writer.wait_closed()
    print("Connection terminated.")

asyncio.run(main())