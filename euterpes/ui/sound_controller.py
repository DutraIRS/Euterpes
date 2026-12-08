"""The microphone and the sound of the window: the mutes, the tuner's ear and its tone."""

from __future__ import annotations

import contextlib
from collections.abc import Callable

from PySide6.QtCore import QObject
from PySide6.QtWidgets import QMessageBox, QWidget

from euterpes import APP_NAME, settings
from euterpes.i18n import _
from euterpes.services.player import Player
from euterpes.ui.nav_rail import TUNER
from euterpes.ui.transport_bar import MicState
from euterpes.ui.window_parts import Outside, Parts

TUNING = "tuner"
"""Who the microphone is held for by the Tuner page: others may be listening too."""


class Sound(QObject):
    """Opens and mutes the microphone and the speaker, for whichever page listens or sounds."""

    def __init__(
        self,
        window: QWidget,
        player: Player,
        outside: Outside,
        parts: Parts,
        page: Callable[[], int],
    ) -> None:
        super().__init__(window)
        self._window = window
        self._player = player
        self._listener = outside.listener
        self._volume = outside.volume
        self._parts = parts
        self._bar = parts.bar
        self._tuner = parts.tuner
        self._page = page
        self.tone_sounding = False
        """Whether the tuner is sounding its reference tone."""

    def listen_to_controls(self) -> None:
        """Take what the bar and the tuner ask."""
        self._bar.mic_clicked.connect(self.mic_clicked)
        self._bar.sound_toggled.connect(self.set_muted)
        self._tuner.listen_toggled.connect(self._tuner_listen)
        self._tuner.reference_changed.connect(self._set_reference)
        self._tuner.tone_toggled.connect(self.tone_toggled)

    def restore(self) -> None:
        """Start with the mutes and the tuner's pitch as they were left."""
        muted = settings.get(settings.SOUND_MUTED)
        if self._volume is not None:
            self._volume.muted = muted
        self._bar.show_sound(muted)
        if self._listener is not None:
            self._listener.use_microphone(settings.get(settings.MICROPHONE))  # not open yet
            self._listener.set_muted(settings.get(settings.MIC_MUTED))
            self._listener.set_reference(self._tuner.reference)

    def apply_preferences(self) -> None:
        """Use the microphone Options chose, and show the mutes it changed."""
        self.set_muted(settings.get(settings.SOUND_MUTED))
        if self._listener is not None:
            try:
                self._listener.use_microphone(settings.get(settings.MICROPHONE))
            except RuntimeError as error:
                self._warn_unopened(error)
            with contextlib.suppress(RuntimeError):  # a microphone that cannot open stays shut
                self._listener.set_muted(settings.get(settings.MIC_MUTED))
            self._show_mic()

    def listen(self) -> None:
        """Analyse what the microphone heard: for the tuner, and for practice."""
        if self._listener is None or not self._listener.listening:
            return
        frames, heard = self._listener.tick()
        if self._page() == TUNER and frames:
            self._tuner.show_frame(frames[-1])
        self._parts.practice.heard(heard, bool(frames) and frames[-1].frequency is None)
        self._parts.recording.heard(heard)

    @property
    def listening(self) -> bool:
        """Whether the microphone is being listened to."""
        return self._listener is not None and self._listener.listening

    def show_state(self) -> None:
        """Show on the bar whether the microphone listens and whether anything sounds."""
        self._show_mic()
        self._bar.show_sounding(
            self._player.playing or self._player.pulse_running or self.tone_sounding
        )

    def _show_mic(self) -> None:
        state = MicState.OFF
        if self._listener is not None and self._listener.muted:
            state = MicState.MUTED
        elif self._listener is not None and self._listener.listening:
            state = MicState.LISTENING
        if state is not self._bar.mic_state:
            self._bar.show_mic(state)

    def mic_clicked(self) -> None:
        """Switch the global microphone mute."""
        if self._listener is None:
            self._bar.flash(_("There is no microphone to mute."))
            return
        muted = not self._listener.muted
        settings.put(settings.MIC_MUTED, muted)
        try:
            self._listener.set_muted(muted)
        except RuntimeError as error:
            self._warn_unopened(error)
        if muted:
            self._tuner.show_frame(None)
        self._bar.flash(_("Microphone muted") if muted else _("Microphone allowed"))
        self._show_mic()

    def _warn_unopened(self, error: Exception) -> None:
        QMessageBox.warning(
            self._window,
            APP_NAME,
            _("The microphone could not be opened: {error}").format(error=error),
        )

    def set_muted(self, muted: bool) -> None:
        """Mute or unmute all sound, and remember it."""
        if self._volume is not None:
            self._volume.muted = muted
        settings.put(settings.SOUND_MUTED, muted)
        self._bar.show_sound(muted)

    def toggle_muted(self) -> None:
        """Mute the sound, or let it be heard again."""
        self.set_muted(not self.muted)

    @property
    def muted(self) -> bool:
        """Whether all sound is muted."""
        return bool(settings.get(settings.SOUND_MUTED))

    def _tuner_listen(self, on: bool) -> None:
        if self._listener is None:
            self._tuner.set_listening(False)
            QMessageBox.information(
                self._window, APP_NAME, _("There is no microphone to listen with.")
            )
            return
        if not on:
            self._listener.stop(TUNING)
            return
        self._parts.metronome.stop()  # the tuner listens to a quiet room
        try:
            self._listener.start(TUNING)
        except RuntimeError as error:
            self._tuner.set_listening(False)
            self._warn_unopened(error)
            return
        if self._listener.muted:
            self._bar.flash(_("The microphone is muted: click its icon below to listen."))

    def stop_tuner(self) -> None:
        """Close what the Tuner page opened: its ear and its tone."""
        if self._listener is not None and self._listener.wanted:
            self._listener.stop(TUNING)
        self._tuner.set_listening(False)
        self._tuner.show_frame(None)
        self._tuner.stop_tone()

    def tone_toggled(self, on: bool) -> None:
        """The tuner's tone started or stopped."""
        self.tone_sounding = on
        if on:
            self._parts.metronome.stop()  # the reference tone is heard alone
        if on and self.muted:
            self._bar.flash(_("The sound is muted: click the speaker below to hear the tone."))

    def _set_reference(self, hertz: float) -> None:
        if self._listener is not None:
            self._listener.set_reference(hertz)

    def stop_listening(self) -> None:
        """Close the microphone, as the window closes."""
        if self._listener is not None:
            self._listener.stop()
