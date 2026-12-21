# Fird and Companion Home

[All features](../README.md) · [Tests](../../../../tests/fird/README.md)

## What you can try

- Click Fird for Home. Press Enter on the pet to open the tutor directly. Drag the pet to reposition it. Return from the tutor without ending the current lesson.
- Choose **Customize** to set a nickname and select Learn, Code and Study. All eight card combinations are supported. **All tools** keeps hidden actions accessible even with zero cards.
- Choose Classic or Golden, change pet size, toggle quiet mode or sleep sound and open **Preview emotions**. The gallery plays individual reactions or the sequence.
- Hide to the tray and restore the active session. In normal use Home also offers a saved task when one is available.

## Where to make changes

| File | Responsibility |
| --- | --- |
| [home.py](home.py) | Card definitions, profile suggestions, navigation, preferences and the exam editor. Actions go to the tutor through a signal. |
| [floating.py](floating.py) | Active pet, animation timers, pointer reactions, drag, tray, greeting, reminder popups and focus controls. |
| [avatars.py](avatars.py) | Avatar choices and Golden frame selection. The shared [desktop assets](../../desktop/) contain the sheets and sound. |
| [pet.py](pet.py) | Earlier standalone widget used by compatibility tests. Edit FloatingPet for the current desktop pet. |

Home opens options without capturing a screen. The [tutor](../learning/tutor.py) handles requests. [Learning](../learning/README.md) owns the exam schedule and focus records. [Reminders](../reminders/README.md) owns delivery.

## Data and checks

Normal preferences stay in `.data/companion.ini`. Demo preferences last for the session. Quiet mode suppresses gestures and bubbles while due alerts remain visible. The pet uses local frames and needs no live model.

Run `python -m pytest -q tests/fird tests/desktop` from the repository root. After a card change, try zero cards, restore via All tools and restart. Automated tray signals cover the restore handler. Also check the Windows tray itself on a target PC.
