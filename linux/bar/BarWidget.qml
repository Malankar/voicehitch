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
  // The rest of what the daemon wrote, for the menu.
  property var saved: ({})
  property bool opened: false

  readonly property bool recording: dictation === "recording"
  readonly property bool busy: ["starting", "transcribing", "cancelling"].indexOf(dictation) >= 0
  readonly property string label: !recording ? "" : rephrase ? strings.t("rephrase") : handsFree ? strings.t("handsFree") : ""

  function open() { opened = true }
  function close() { opened = false }

  // Carries out a menu row. A setting that cannot be changed says why.
  function choose(command, wanted) {
    close()
    if (wanted === undefined) bar.run(command)
    else bar.run("answer=$(" + command + " " + wanted + " 2>&1); [ \"$answer\" = " + wanted + " ] || notify-send VoiceHitch \"$answer\"")
  }

  function read(text) {
    var saved = {}
    try { saved = JSON.parse(text) || {} } catch (error) {}
    dictation = String(saved.state || "stopped")
    handsFree = saved.handsFree === true
    rephrase = saved.rephrase === true
    voice = saved.voice === true
    root.saved = saved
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
        else root.opened = !root.opened
      } else {
        root.bar.run("voicehitch toggle")
      }
    }
  }

  PopupCard {
    id: menu
    anchorItem: root
    bar: root.bar
    owner: root
    open: root.opened
    contentWidth: menu.fittedContentWidth(Style.space(300))
    contentHeight: menu.fittedContentHeight(rows.implicitHeight)

    Column {
      id: rows
      anchors.fill: parent
      spacing: Style.space(2)

      Text {
        width: parent.width
        leftPadding: Style.spacing.controlPaddingX
        rightPadding: Style.spacing.controlPaddingX
        bottomPadding: Style.space(6)
        textFormat: Text.PlainText
        wrapMode: Text.Wrap
        text: root.saved.problem || strings.t("state." + root.dictation)
        color: Color.popups.text
        font.family: Style.font.family
        font.pixelSize: Style.font.body
        font.bold: true
      }

      PopupMenuRow {
        text: strings.t(root.recording ? "menu.stop" : "menu.start")
        visible: root.recording || root.dictation === "ready"
        onTriggered: root.choose("voicehitch toggle")
      }
      PopupMenuRow {
        text: strings.t("menu.copy")
        visible: root.saved.hasLast === true
        onTriggered: root.choose("voicehitch last | wl-copy --trim-newline")
      }
      PopupMenuRow {
        text: strings.t("menu.trust")
        visible: root.dictation === "needs trust"
        onTriggered: root.choose("voicehitch trust")
      }
      PopupMenuRow {
        text: strings.t("menu.restart")
        visible: !root.recording && !root.busy && root.dictation !== "ready"
        onTriggered: root.choose("voicehitch restart")
      }

      PanelSeparator {}
      PanelSectionHeader { text: strings.t("menu.provider"); leftPadding: Style.spacing.controlPaddingX }
      Repeater {
        model: [{ id: "claude", label: "Claude (Claude Code)" }, { id: "gemini", label: "Gemini (Antigravity CLI)" }]
        PopupMenuRow {
          required property var modelData
          text: modelData.label
          checked: root.saved.provider === modelData.id
          onTriggered: if (checked) root.close(); else root.choose("voicehitch provider", modelData.id)
        }
      }

      PanelSeparator {}
      Repeater {
        model: [{ name: "voice", key: "voiceOn" }, { name: "live", key: "live" }, { name: "translate", key: "translate" }]
        PopupMenuRow {
          required property var modelData
          text: strings.t("menu." + modelData.name)
          checked: root.saved[modelData.key] === true
          onTriggered: root.choose("voicehitch " + modelData.name, checked ? "off" : "on")
        }
      }

      PanelSeparator {}
      PopupMenuRow {
        text: strings.t("menu.microphone")
        onTriggered: root.choose("omarchy shell shell toggle omarchy.audio '{}'")
      }
    }
  }
}
