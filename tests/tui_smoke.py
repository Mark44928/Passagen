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


    # length input must tolerate junk (unicode digits, 0, out of range)
    async with PassagenApp().run_test() as pilot:
        await pilot.pause()
        inp = pilot.app.query_one("#length")
        for bad in ("\u00b2", "0", "-5", "9999", "abc", "", "  "):
            inp.value = bad
            assert pilot.app._length() == 16, f"length {bad!r} not defaulted to 16"
        inp.value = "24"
        assert pilot.app._length() == 24

    # buttons must actually work (regression: the handler was annotated with
    # the removed textual class Button.ButtonPressed and never exercised)
    async with PassagenApp().run_test(size=(80, 40)) as pilot:
        await pilot.pause()
        app = pilot.app
        await pilot.click("#gen")
        await pilot.pause()
        display = str(app.query_one("#result").renderable)
        assert " bits)" in display, f"gen button did not show entropy: {display!r}"
        assert app._value and "  (" not in app._value, "raw secret contaminated"
        await pilot.click("#phrase")
        await pilot.pause()
        words = app._value.split("-")
        assert len(words) == 4 and all(words), "phrase button did not make a passphrase"
        await pilot.click("#copy")  # no clipboard tool in CI: must not crash
        await pilot.pause()
        # empty pool must degrade to a message, not an exception
        for cid in ("upper", "lower", "digits", "symbols"):
            app.query_one(f"#{cid}").value = False
        await pilot.click("#gen")
        await pilot.pause()
        assert app._value == "", "error path must clear the stored value"
        assert "character" in str(app.query_one("#result").renderable)


if __name__ == "__main__":
    asyncio.run(main())
    print("tui: OK")