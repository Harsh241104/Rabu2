"""Local companion checks. No external requests or screen capture."""

import json
from urllib.parse import urlsplit

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QMessageBox

from rabu.bootstrap import ApplicationFactory
from rabu.config import ProviderConfig
from rabu.desktop.panels import ToolsDialog
from rabu.desktop.window import RabuWindow
from rabu.domain.enums import GuidanceMode
from rabu.domain.models import AnalysisRequest
from rabu.plans.study import chapter_plan
from rabu.providers.online import RESPONSE_SCHEMA, OnlineProvider, ProviderError


def test_motion_quiet_and_break(qtbot):
    window = RabuWindow(floating=True, demo_mode=True)
    qtbot.addWidget(window)
    window.show()
    pet = window._floating
    assert pet.sprite.sheet.width() == 640 and pet.sprite.pixmap().width() in (160, 256)
    qtbot.waitUntil(lambda: not pet.sprite._timer.isActive(), timeout=2500)
    pet._sound(False)
    pet._sleep()
    assert pet.sprite.state == "sleep"
    pet.toggle_study()
    assert pet.study.interval() == 1500000 and pet.study.isSingleShot()
    pet.toggle_study()
    assert not pet.study.isActive()
    pet._break_due()
    assert "break" in pet.bubble.text()
    pet._quiet(True)
    window._set_pet_state("analyzing")
    assert not pet.sprite._timer.isActive()
    pet._quiet(False)
    assert pet.sprite._timer.isActive()
    window._switch_view(False)
    assert not pet.sprite._timer.isActive()
    assert window._pet._timer.isActive()
    window._set_pet_state("error")
    assert window._pet.state == "error"
    window._pet.hide()
    assert not window._pet._timer.isActive()
    window._pet_action("206")
    assert pet.sprite.width() == 206 and pet.isVisible()


def test_shortcuts_stop_at_hint_three(qtbot):
    w = RabuWindow(floating=True, demo_mode=True)
    qtbot.addWidget(w)
    w.show()
    w.raise_()
    w.activateWindow()
    w._floating.setFocus()
    qtbot.waitUntil(w._floating.hasFocus)
    qtbot.waitUntil(w.isActiveWindow)
    qtbot.keyClick(
        w._floating,
        Qt.Key.Key_A,
        Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier,
    )
    assert w._scenario.isVisible() and w._thread is None
    qtbot.keyClick(w._scenario, Qt.Key.Key_Escape)
    assert not w._actions.isVisible()
    w._shortcut("Ctrl+Shift+A")
    qtbot.keyClick(w._capture, Qt.Key.Key_Space)
    qtbot.waitUntil(lambda: w._run is not None and w._thread is None)
    for _ in range(4):
        w._shortcut("Ctrl+Right")
    assert w._run.current.position == 3
    w._shortcut("Esc")
    assert w._floating.isVisible() and w._run.current.position == 3


def test_confirmation_is_explicit(qtbot, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    w = RabuWindow(demo_mode=True, scenario=GuidanceMode.WORKFLOW)
    qtbot.addWidget(w)
    w.show()
    w._analyze.click()
    w._capture.click()
    qtbot.waitUntil(lambda: w._run is not None and w._thread is None)
    assert w._confirm.isVisible()
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.No)
    w._confirm.click()
    assert not w._confirmed
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Yes)
    w._confirm.click()
    assert w._confirmed == {1} and w._run.current.position == 1
    w._end.click()
    assert "Steps you confirmed: 1" in w._summary.text()


def test_chapter_is_opt_in_and_replays_offline(qtbot, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    calls = []

    def fetch(name):
        calls.append(name)
        return chapter_plan(name, "".join(f"<h2>Topic {i}</h2>" for i in range(6)))

    monkeypatch.setattr("rabu.bootstrap.fetch_chapter", fetch)
    with pytest.raises(ValueError):
        ApplicationFactory(demo_mode=True).study("Control flow")
    with pytest.raises(ValueError):
        chapter_plan("Control flow", "<script>ignore</script>")
    factory = ApplicationFactory()
    with pytest.raises(ValueError):
        factory.study("https://example.org")
    dialog = ToolsDialog(None, factory, "Study")
    qtbot.addWidget(dialog)
    dialog.show()
    assert not calls
    dialog.fetch.click()
    qtbot.waitUntil(lambda: bool(dialog.plan_id))
    app = factory.resume(dialog.plan_id)
    assert len(app.run.response.steps) == 12
    app.next()
    assert factory.resume(dialog.plan_id).run.current.position == 2
    assert calls == ["Control flow"]


def test_workflow_fallback_uses_strict_schema_and_rejects_wrong_mode():
    calls = []

    def transport(req, timeout):
        calls.append(req.full_url)
        if len(calls) == 1:
            raise TimeoutError()
        assert req.get_header("X-goog-api-key") is None
        props = json.loads(req.data)["format"]["properties"]
        assert props["mode"]["enum"] == ["workflow"]
        assert props["steps"]["minItems"] == props["steps"]["maxItems"] == 10
        return json.dumps({"message": {"content": json.dumps({"mode": "bug"})}}).encode()

    provider = OnlineProvider(
        ProviderConfig(
            "https://provider.invalid/generateContent",
            "test",
            fallback_endpoint="http://localhost:11434/api/chat",
            fallback_model="example",
        ),
        transport,
    )
    with pytest.raises(ProviderError, match="Requested a roadmap"):
        provider.analyze(AnalysisRequest(b"BMsynthetic", goal="Learn loops", roadmap=True))
    assert len(calls) == 2
    assert RESPONSE_SCHEMA["properties"]["mode"]["enum"] == ["bug", "workflow"]


def test_approved_roadmap_reaches_ollama_fallback_without_changing_goal():
    calls = []

    def transport(req, timeout):
        payload = json.loads(req.data)
        calls.append(payload)
        if len(calls) == 1:
            raise TimeoutError()
        assert req.get_header("X-goog-api-key") is None
        assert payload["format"]["properties"]["steps"]["minItems"] == 10
        assert (
            "highlight_target"
            not in payload["format"]["properties"]["steps"]["items"]["properties"]
        )
        assert payload["options"]["temperature"] == 0
        assert "a" * 500 in payload["messages"][0]["content"]
        plan = {
            "mode": "workflow",
            "title": "Practice",
            "summary": "Try these exercises",
            "hints": [],
            "steps": [
                {"number": i, "title": str(i), "explanation": "Predict the output."}
                for i in range(1, 11)
            ],
            "ignored_features": ["libraries"],
        }
        return json.dumps({"message": {"content": json.dumps(plan)}}).encode()

    provider = OnlineProvider(
        ProviderConfig(
            "https://example.invalid/generateContent",
            "test",
            fallback_endpoint="http://localhost:11434/api/chat",
            fallback_model="example",
        ),
        transport,
    )
    response = provider.analyze(AnalysisRequest(b"BMsynthetic", goal="a" * 500, roadmap=True))
    assert provider.used_fallback and len(response.steps) == 10 and len(calls) == 2


def test_preferences_and_editing_shortcuts_are_local(qtbot, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    w = RabuWindow(floating=True)
    qtbot.addWidget(w)
    w.show()
    w._pet_action("130")
    w._floating._quiet(True)
    w._floating.prefs.sync()
    w._shortcut("Ctrl+Shift+A")
    w._goal.setFocus()
    w._goal.setText("hello world")
    w._goal.setCursorPosition(0)
    qtbot.keyClick(w._goal, Qt.Key.Key_Right, Qt.KeyboardModifier.ControlModifier)
    assert w._goal.cursorPosition() > 0 and w._thread is None
    w.close()
    restored = RabuWindow(floating=True)
    qtbot.addWidget(restored)
    assert restored._floating.sprite.width() == 130 and restored._floating.sprite.quiet
    assert "hello world" not in (tmp_path / ".data/companion.ini").read_text()


def test_workflow_keyboard_progress_and_content_fit(qtbot, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    w = RabuWindow(demo_mode=True, scenario=GuidanceMode.WORKFLOW)
    qtbot.addWidget(w)
    w.show()
    qtbot.keyClick(w._analyze, Qt.Key.Key_Space)
    qtbot.keyClick(w._capture, Qt.Key.Key_Space)
    qtbot.waitUntil(lambda: w._run is not None and w._thread is None)
    qtbot.waitUntil(lambda: w._guidance_box.height() >= w._instruction_scroll.height() + 22)
    for _ in range(len(w._run.response.steps) - 1):
        qtbot.keyClick(w._next, Qt.Key.Key_Right, Qt.KeyboardModifier.ControlModifier)
    assert w._run.current.complete
    qtbot.keyClick(w._end, Qt.Key.Key_Space)
    assert w._summary.isVisible()


def test_emotion_gallery_has_all_twelve_poses_and_stops(qtbot):
    from rabu.desktop.floating import EmotionPreview

    gallery = EmotionPreview()
    qtbot.addWidget(gallery)
    gallery.show()
    assert len(gallery.tiles) == 12
    for i, tile in enumerate(gallery.tiles):
        cell = (0, 1, 2, 43, 4, 5, 6, 7, 30, 80, 85, 87)[i]
        expected = tile.sheet.copy((cell % 4) * 160, (cell // 4) * 160, 160, 160)
        assert not expected.isNull()
        assert tile.pixmap().toImage() == QPixmap.fromImage(expected).toImage()
    gallery.sound_button.setChecked(False)
    gallery.play.click()
    for index in range(12):
        assert gallery.index == index
        assert gallery.buttons[index].isChecked()
        gallery.advance()
    assert not gallery.cycle.isActive()
    gallery.buttons[4].click()
    assert gallery.tiles[4]._timer.isActive()
    gallery.buttons[5].click()
    assert not gallery.tiles[4]._timer.isActive()
    gallery.play.click()
    gallery.close()
    assert not gallery.cycle.isActive()
    assert not any(tile._timer.isActive() for tile in gallery.tiles)


def test_bag_settles_bubbles_loop_and_snore_plays_once(qtbot, monkeypatch):
    import sys
    import wave
    from pathlib import Path
    from types import SimpleNamespace

    calls = []
    sound = SimpleNamespace(
        SND_FILENAME=1,
        SND_ASYNC=2,
        SND_NODEFAULT=4,
        PlaySound=lambda file, flags: calls.append((file, flags)),
    )
    monkeypatch.setitem(sys.modules, "winsound", sound)
    w = RabuWindow(floating=True, demo_mode=True)
    qtbot.addWidget(w)
    w.show()
    pet = w._floating
    tile = pet.sprite
    assert pet.adjust_bag.interval() == 9000 and pet.adjust_bag.isSingleShot()
    assert pet.rest.interval() == 90000
    qtbot.waitUntil(lambda: tile.pose == "idle")
    pet._adjust_bag()
    assert tile._timer.isActive()
    assert {9, 10, 11}.issubset(tile.sequences["idle"])
    qtbot.waitUntil(lambda: not tile._timer.isActive())
    pet._sleep()
    assert tile.pose == "sleep" and len(calls) == 1
    file, flags = calls[0]
    assert flags == 7 and Path(file).name == "snore.wav"
    with wave.open(file) as audio:
        assert 1 < audio.getnframes() / audio.getframerate() < 2
    first = tile.pixmap().toImage()
    qtbot.waitUntil(lambda: tile._frame >= 8)
    assert tile.pixmap().toImage() != first
    qtbot.waitUntil(lambda: tile._frame < 8)
    assert tile._timer.isActive() and len(calls) == 1
    qtbot.waitUntil(lambda: tile._frame >= 8)
    assert len(calls) == 1
    pet._sound(False)
    assert calls[-1] == (None, 0) and tile._timer.isActive()
    tile.hide()
    assert not tile._timer.isActive()
    tile.show()
    assert tile._timer.isActive()
    tile.set_state("guiding")
    qtbot.waitUntil(lambda: not tile._timer.isActive())
    assert len(calls) == 2
    tile.set_state("sleep")
    assert tile._timer.isActive() and len(calls) == 2
    pet._quiet(True)
    assert not tile._timer.isActive()


def test_pose_curves_and_rendered_contact(qtbot, monkeypatch):
    from pathlib import Path

    from rabu.desktop.floating import Mascot

    monkeypatch.syspath_prepend(str(Path(__file__).parents[2] / "assets/rabu3d"))
    from acting import pose_at

    assert pose_at("stand", 0).stretch == pose_at("stand", 1).stretch
    assert pose_at("stand", 1).backpack == pytest.approx(0, abs=1e-9)
    assert pose_at("reach", 0.125).stretch < 1
    assert pose_at("reach", 0.5).height == pytest.approx(0.133)
    assert pose_at("reach", 0.8).stretch < 1
    assert pose_at("point", 0.12).gaze > 0 and pose_at("point", 0.12).arm == 0
    tile = Mascot()
    qtbot.addWidget(tile)

    def foot(index):
        frame = tile.sheet.copy(index % 4 * 160, index // 4 * 160, 160, 160)
        return next(
            y
            for y in range(159, 0, -1)
            if any(frame.pixelColor(x, y).alpha() > 160 for x in range(30, 140, 4))
        )

    floor = foot(0)
    assert all(abs(foot(n) - floor) <= 1 for n in [*range(18, 31), *range(56, 68)])
    jump = [foot(n) for n in tile.sequences["reach"]]
    assert jump[0] == jump[6] == jump[18] == jump[-1] == floor
    assert jump[12] == min(jump) and floor - jump[12] > 16
    tile.show()
    tile.set_state("point")
    qtbot.waitUntil(lambda: not tile._timer.isActive())
    assert tile.state == "guiding"
    held = tile.pixmap().toImage()
    gold = [held.pixelColor(x, y) for x in range(112, 151) for y in range(20, 84)]
    assert sum(c.red() > 225 and c.green() > 150 and c.blue() < 130 for c in gold) > 31


def test_idle_motion_interruptions(qtbot):
    from rabu.desktop.floating import Mascot

    tile = Mascot()
    qtbot.addWidget(tile)
    tile.show()
    qtbot.waitUntil(tile._breath.isActive)
    assert not tile._timer.isActive()
    tile._phase = 12
    tile._rest_frame()
    assert tile._lid == 1
    tile.set_state("reach")
    assert not tile._breath.isActive() and tile._timer.isActive()
    tile.hide()
    assert not tile._breath.isActive() and not tile._timer.isActive()
    tile.quiet = True
    tile.set_state("idle")
    tile.show()
    assert not tile._timer.isActive() and not tile._breath.isActive()


def test_fird_walk_settles_and_tools_expand(qtbot):
    from PySide6.QtCore import QEvent, QPoint
    from PySide6.QtGui import QMouseEvent

    window = RabuWindow(floating=True, demo_mode=True)
    qtbot.addWidget(window)
    window.show()
    pet = window._floating
    assert "Fird" in pet.bubble.text()
    qtbot.mousePress(pet, Qt.MouseButton.LeftButton)
    pos = pet._press - QPoint(36, 0)
    pet.mouseMoveEvent(
        QMouseEvent(
            QEvent.Type.MouseMove,
            pet.mapFromGlobal(pos).toPointF(),
            pos.toPointF(),
            Qt.MouseButton.NoButton,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
        )
    )
    assert pet.sprite.pose == "walk" and pet.sprite._timer.isActive()
    assert len(pet.sprite.sequences["walk"]) == 12
    qtbot.waitUntil(lambda: pet.sprite.pose == "idle")
    assert pet.rest.isActive() and pet.sprite._breath.isActive()
    qtbot.mouseRelease(pet, Qt.MouseButton.LeftButton)
    window._switch_view(False)
    assert not window._tools["History"].isVisible()
    window._library.click()
    assert window._tools["History"].isVisible()
    window._library.click()
    assert not window._tools["History"].isVisible()


@pytest.mark.parametrize("chapter", ["Modules", "Classes", "Input and output"])
def test_added_practice_chapters(chapter):
    plan = chapter_plan(chapter, "".join(f"<h2>Section {i}</h2>" for i in range(8)))
    assert len(plan.steps) == 14
    source = urlsplit(plan.summary.rsplit("Source: ", 1)[-1])
    assert source.scheme == "https" and source.hostname == "docs.python.org"
    assert "Section 0" in plan.steps[1].explanation


def test_display_selection_without_capture():
    from types import SimpleNamespace

    from rabu.desktop.capture import DemoCapture, FullScreenCapture

    display = object()
    service = SimpleNamespace(capture=FullScreenCapture(), uia_snapshot=object())
    assert ApplicationFactory.select_display(service, display, primary=False)
    assert service.capture.screen is display and service.uia_snapshot is None
    service.capture = DemoCapture(b"demo")
    assert not ApplicationFactory.select_display(service, display, primary=False)
    assert service.capture.calls == 0
