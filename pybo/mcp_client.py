import anyio
from mcp import Client

async def main():
    async with Client("http://localhost:8000/mcp") as client:
        print(client.server_capabilities.model_dump(exclude_noe=True))


if __name__ == "__main__":
    anyio.run(main)