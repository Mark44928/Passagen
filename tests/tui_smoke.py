import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from textual.widgets import Select

from passagen.tui import PassagenApp


async def main() -> None:
    for theme in ("greenit", "dracula", "nord", "mono"):
        async with PassagenApp(theme).run_test() as pilot:
            await pilot.pause()
        async with PassagenApp(theme).run_test(size=(36, 20)) as pilot:
            await pilot.pause()
    # verify live theme switching changes colors
    async with PassagenApp("greenit").run_test() as pilot:
        await pilot.pause()
        before = pilot.app.query_one("#panel").styles.background
        pilot.app.query_one("#theme", Select).value = "dracula"
        await pilot.pause()
        after = pilot.app.query_one("#panel").styles.background
        assert before != after, "theme switch did not change colors"


if __name__ == "__main__":
    asyncio.run(main())
    print("tui: OK")