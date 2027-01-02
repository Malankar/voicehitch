import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.Commons
import qs.Ui

// Shows the recording pill low on the screen. The daemon sends what to show and how
// loud the voice is, one JSON line each. Without this pill it uses Omarchy's own display.
Item {
  id: root
  property bool opened: false

  function receive(line) {
    var message = {}
    try { message = JSON.parse(line) || {} } catch (error) { return }
    if (message.level !== undefined) {
      pill.hear(Number(message.level) || 0)
    } else if (message.bars) {
      pill.bars = String(message.bars)
      pill.items = message.items || []
      opened = true
      hideTimer.stop()
      if (message.seconds > 0) {
        hideTimer.interval = message.seconds * 1000
        hideTimer.start()
      }
    } else {
      opened = false
    }
  }

  Timer { id: hideTimer; onTriggered: root.opened = false }

  Socket {
    id: daemon
    path: Quickshell.env("XDG_RUNTIME_DIR") + "/voicehitch/socket"
    parser: SplitParser { onRead: function(line) { root.receive(line) } }
    onConnectionStateChanged: {
      if (connected) {
        write('["watch"]\n')
        flush()
      } else {
        root.opened = false
      }
    }
  }

  // The daemon writes this file when it starts, after it opened its socket.
  FileView {
    id: state
    path: (Quickshell.env("XDG_STATE_HOME") || Quickshell.env("HOME") + "/.local/state") + "/voicehitch/bar.json"
    watchChanges: true
    printErrors: false
    onFileChanged: reload()
    onLoaded: {
      if (daemon.connected || text().indexOf('"stopped"') >= 0) return
      daemon.connected = false
      daemon.connected = true
    }
  }

  OverlayWindow {
    shown: root.opened
    shownKeyboardFocus: WlrKeyboardFocus.None
    WlrLayershell.namespace: "voicehitch-pill"
    mask: Region {}  // Clicks go to the window below.

    PillView {
      id: pill
      anchors.horizontalCenter: parent.horizontalCenter
      anchors.bottom: parent.bottom
      anchors.bottomMargin: Style.space(67)
      running: root.opened
      reduceMotion: Style.reduceMotion
      unit: Style.space(100) / 100
      fontFamily: Style.font.family
    }
  }
}
