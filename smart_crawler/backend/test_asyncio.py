import sys
import asyncio

print("Python version:", sys.version)
print("Event loop policy before:", type(asyncio.get_event_loop_policy()))

if sys.platform.startswith('win'):
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    print("Event loop policy after:", type(asyncio.get_event_loop_policy()))

async def main():
    proc = await asyncio.create_subprocess_exec('cmd', '/c', 'echo', 'hello')
    await proc.wait()

asyncio.run(main())