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
    # verify live theme cycling changes colors
    async with PassagenApp("greenit").run_test() as pilot:
        await pilot.pause()
        before = pilot.app.query_one("#panel").styles.background
        await pilot.press("t")
        await pilot.pause()
        after = pilot.app.query_one("#panel").styles.background
        assert before != after, "theme cycle did not change colors"
    # verify the scroll container is scrollable
    async with PassagenApp("greenit").run_test(size=(40, 15)) as pilot:
        await pilot.pause()
        assert pilot.app.query_one("#panel").max_scroll_y > 0, "content not scrollable"


if __name__ == "__main__":
    asyncio.run(main())
    print("tui: OK")