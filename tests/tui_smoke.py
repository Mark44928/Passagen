import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from passagen.tui import PassagenApp


def check_checkbox_css() -> None:
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "passagen", "tui.py")
    src = open(path, encoding="utf-8").read()
    # Textual 1.x ToggleButton defaults to a 3-row `tall` border; keeping
    # height:1 without removing that border clips the toggle into bars and
    # hides the labels. The compact one-line style must explicitly kill it.
    assert "Checkbox { height: 1; width: auto; border: none;" in src, "compact Checkbox CSS lost border:none / width:auto"
    assert "Checkbox > .toggle--button" in src and "Checkbox.-on > .toggle--button" in src, "checkbox toggle colours missing"


async def main() -> None:
    check_checkbox_css()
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

    # vivid dashboard: live meter, reveal/mask, presets, options, help, trace
    async with PassagenApp("dracula").run_test(size=(100, 70)) as pilot:
        await pilot.pause()
        app = pilot.app
        hero = str(app.query_one("#hero").renderable)
        assert "P A S S A G E N" in hero and "dracula" in hero
        stats = str(app.query_one("#stats").renderable)
        assert "PREVIEW" in stats and "bits" in stats
        await pilot.click("#gen")
        await pilot.pause()
        assert app._value and app._generated_count == 1
        assert list(app.query_one("#spark").data) == [round(app._last_bits, 2)]
        shown = str(app.query_one("#result").renderable)
        assert app._value in shown and " bits)" in shown
        assert "█" in str(app.query_one("#meter").renderable)
        await pilot.click("#reveal")
        await pilot.pause()
        masked = str(app.query_one("#result").renderable)
        assert "•" in masked and app._value not in masked and " bits)" in masked
        assert str(app.query_one("#reveal").label) == "Show"
        await pilot.click("#reveal")
        await pilot.pause()
        assert app._value in str(app.query_one("#result").renderable)
        assert str(app.query_one("#reveal").label) == "Hide"
        app.query_one("#preset-pin").press()
        await pilot.pause()
        assert app._value.isdigit() and len(app._value) == 8
        assert app.query_one("#length").value == "8"
        app.query_one("#preset-xkcd").press()
        await pilot.pause()
        parts = app._value.split("-")
        assert len(parts) == 5 and all(p[:1].isupper() for p in parts)
        app.query_one("#words").value = "6"
        app.query_one("#sep").value = ":"
        app.query_one("#cap").value = True
        await pilot.click("#phrase")
        await pilot.pause()
        parts = app._value.split(":")
        assert len(parts) == 6 and all(p[:1].isupper() for p in parts)
        assert app._mode == "passphrase"
        await pilot.click("#pron")
        await pilot.pause()
        assert app._mode == "pronounceable" and len(app._value) >= 8
        before = str(app.query_one("#stats").renderable)
        app.query_one("#length").value = "64"
        await pilot.pause()
        after = str(app.query_one("#stats").renderable)
        assert after != before and "bits" in after
        await pilot.click("#help-btn")
        await pilot.pause()
        assert app.query_one("#help").display
        assert "G generate" in str(app.query_one("#help").renderable)
        await pilot.click("#help-btn")
        await pilot.pause()
        assert not app.query_one("#help").display
        await pilot.press("t")
        await pilot.pause()
        assert app._theme in str(app.query_one("#hero").renderable)


if __name__ == "__main__":
    asyncio.run(main())
    print("tui: OK")