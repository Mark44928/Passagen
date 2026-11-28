import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from passagen.tui import PassagenApp


async def main() -> None:
    for theme in ("greenit", "dracula", "nord", "mono"):
        async with PassagenApp(theme).run_test() as pilot:
            await pilot.pause()
        async with PassagenApp(theme).run_test(size=(36, 20)) as pilot:
            await pilot.pause()


if __name__ == "__main__":
    asyncio.run(main())
    print("tui: OK")