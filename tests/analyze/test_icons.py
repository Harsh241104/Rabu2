import pytest
from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap

from rabu.desktop.icons import extensions_icon
from rabu.desktop.overlay import ScreenHighlightOverlay


@pytest.mark.parametrize("scale", [1, 1.25, 1.5, 2])
def test_extensions_marker(qtbot, scale):
    frame = QPixmap(round(1520 * scale), round(816 * scale))
    frame.setDevicePixelRatio(scale)
    frame.fill(QColor("#181818"))
    assert extensions_icon(frame) is None
    overlay = ScreenHighlightOverlay()
    qtbot.addWidget(overlay)
    for y in (408, 540):
        p = QPainter(frame)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor("#909090"), 1.6))
        for dx, dy in ((-6, -5), (-6, 6), (5, 6)):
            p.drawRect(QRectF(24 + dx - 4, y + dy - 4, 8, 8))
        p.end()
        target = extensions_icon(frame)
        if y == 540:
            assert target is None
            continue
        assert target is not None
        rect = overlay.map_target(target, 1520, 816)
        assert abs(rect.center().x() - 24) < 3
        assert abs(rect.center().y() - 408) < 3
        assert not overlay.badge_rect(rect).intersects(rect)


def test_live_icon_overrides_only_matching_step(qtbot):
    from rabu.bootstrap import ApplicationFactory
    from rabu.domain.enums import GuidanceMode
    from rabu.domain.models import AnalysisResponse, HighlightTarget, RoadmapStep
    from rabu.features.learning.tutor import RabuWindow

    window = RabuWindow()
    qtbot.addWidget(window)
    service = ApplicationFactory(demo_mode=True).create(scenario=GuidanceMode.WORKFLOW)
    guess = HighlightTarget(10, 600, 20, 30)
    actual = HighlightTarget(8, 485, 16, 30)
    service.capture.extensions_target = actual
    response = AnalysisResponse(
        mode=GuidanceMode.WORKFLOW,
        title="Installing Extensions in Visual Studio Code",
        summary="Find the Extensions view.",
        steps=tuple(
            RoadmapStep(
                i,
                "Identify the Extensions icon" if i == 1 else "Search",
                "Use the activity bar.",
                guess,
            )
            for i in range(1, 11)
        ),
        ignored_features=("advanced",),
    )
    service.analysis.provider.analyze = lambda request: response
    window._service = service
    window._analysis_finished(service.analyze())
    assert window._overlay._target == actual
    service.capture.extensions_target = None
    window._repeat_guidance()
    assert window._overlay._target is None
    window._next_guidance()
    assert window._overlay._target == guess
