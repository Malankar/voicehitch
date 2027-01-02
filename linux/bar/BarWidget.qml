import QtQuick
import Quickshell
import Quickshell.Io
import qs.Commons
import qs.Ui

// The daemon writes its state to a file each time it changes, so nothing polls here.
BarWidget {
  id: root
  moduleName: "malankar.voicehitch"
  implicitWidth: button.implicitWidth
  implicitHeight: button.implicitHeight

  property string dictation: "stopped"
  property bool handsFree: false
  property bool rephrase: false
  property bool voice: false

  readonly property bool recording: dictation === "recording"
  readonly property bool busy: ["starting", "transcribing", "cancelling"].indexOf(dictation) >= 0
  readonly property string label: !recording ? "" : rephrase ? strings.t("rephrase") : handsFree ? strings.t("handsFree") : ""

  function read(text) {
    var saved = {}
    try { saved = JSON.parse(text) || {} } catch (error) {}
    dictation = String(saved.state || "stopped")
    handsFree = saved.handsFree === true
    rephrase = saved.rephrase === true
    voice = saved.voice === true
  }

  Translations { id: strings; directory: Qt.resolvedUrl("i18n") }

  FileView {
    path: (Quickshell.env("XDG_STATE_HOME") || Quickshell.env("HOME") + "/.local/state") + "/voicehitch/bar.json"
    watchChanges: true
    printErrors: false
    onLoaded: root.read(text())
    onLoadFailed: root.read("")
    onFileChanged: reload()
  }

  WidgetButton {
    id: button
    anchors.fill: parent
    bar: root.bar
    text: root.label && !vertical ? "󱑽 " + root.label : "󱑽"
    active: root.recording
    dimmed: !root.recording && root.dictation !== "ready"
    tooltipText: strings.t(root.recording ? "tip.recording" : root.busy ? "tip.busy" : root.dictation === "ready" ? (root.voice ? "tip.voice" : "tip.ready") : "tip.off")
    onPressed: function(mouseButton) {
      if (mouseButton === Qt.RightButton) {
        if (root.recording) root.bar.run("voicehitch rephrase")
      } else {
        root.bar.run("voicehitch toggle")
      }
    }
  }
}
