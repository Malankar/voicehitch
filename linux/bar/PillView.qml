pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Effects

// The recording pill of the Mac app (PillView in main.swift): a dark capsule with
// bars and a glow around it. It only draws; Pill.qml gives it its content.
Item {
  id: root

  // voice: the bars follow the voice. waiting: words spoken now are lost.
  // resting: a pause is about to end it. working: the text is on its way.
  // dot: a short message.
  property string bars: "working"
  // Pairs of a kind (text, dim, key, rephrase) and its words.
  property var items: []
  property bool running: false
  property bool reduceMotion: false
  property real unit: 1
  property string fontFamily: ""

  // The loudness of the voice from 0 to 1, as last heard and as shown.
  property real heard: 0
  property real heardAt: -10
  property real level: 0
  property real clock: 0
  property real shownAt: 0

  readonly property color red: "#ff5f57"
  readonly property color amber: "#ffc24b"
  readonly property bool listening: bars === "voice"
  readonly property real glow: listening ? (reduceMotion ? 0.6 : 0.3 + level * 0.7) : bars === "waiting" ? 0.35 : 0
  readonly property color glowColor: bars === "waiting" ? amber : red

  implicitWidth: capsule.width
  implicitHeight: 40 * unit

  function hear(height) {
    heard = height
    heardAt = clock
  }

  onBarsChanged: shownAt = clock
  onRunningChanged: if (running) { level = 0; shownAt = clock }

  FrameAnimation {
    running: root.running && root.bars !== "dot"
    onTriggered: {
      root.clock += frameTime
      var goal = 0
      if (root.listening) {
        if (root.clock - root.heardAt < 0.5) goal = root.heard
        // No level comes in: a calm movement shows that the recording goes on.
        else if (root.clock - Math.max(root.shownAt, root.heardAt) > 1)
          goal = root.reduceMotion ? 0.25 : 0.25 + 0.1 * Math.sin(root.clock * 2)
      }
      var step = goal > root.level ? 0.45 : 0.14  // For a 60th of a second.
      root.level += (goal - root.level) * (1 - Math.pow(1 - step, frameTime * 60))
    }
  }

  // How much bar `i` is higher than a dot.
  function barHeight(i) {
    var time = reduceMotion ? 0 : clock
    if (bars === "waiting" || bars === "working")
      return reduceMotion ? 0 : (bars === "waiting" ? 3 : 11) * Math.pow(Math.max(0, Math.sin(time * 5 - i * 0.45)), 3)
    // The middle bars are the highest, and neighbours differ a little.
    var place = 1 - Math.abs(i - 7) / 9.5
    return level * 24.6 * place * (0.6 + 0.4 * Math.sin(time * 11 + i * 1.9) * Math.cos(time * 6.1 - i * 2.3))
  }

  function mix(from, to, part) {
    return Qt.rgba(from.r + (to.r - from.r) * part, from.g + (to.g - from.g) * part, from.b + (to.b - from.b) * part, 1)
  }

  function barColor(i) {
    if (bars === "waiting") return amber
    if (bars === "resting") return Qt.rgba(1, 1, 1, 0.44)
    return i < 7 ? mix(Qt.color("#ff9a6b"), red, i / 7) : mix(red, Qt.color("#ff4f9a"), (i - 7) / 7)
  }

  RectangularShadow {
    anchors.fill: capsule
    offset.y: 5 * root.unit
    radius: capsule.radius
    blur: 18 * root.unit
    color: Qt.rgba(0, 0, 0, 0.4)
  }

  RectangularShadow {
    anchors.fill: capsule
    visible: root.glow > 0
    radius: capsule.radius
    blur: 30 * root.unit
    color: Qt.alpha(root.glowColor, 0.7 * (0.15 + root.glow * 0.85))
  }

  Rectangle {
    id: capsule
    anchors.centerIn: parent
    width: content.width + 30 * root.unit
    height: root.height
    radius: height / 2
    color: "#f70e0d12"
    border.width: 1
    border.color: root.glow > 0 ? Qt.alpha(root.glowColor, 0.3 + root.glow * 0.4) : Qt.rgba(1, 1, 1, 0.17)
    clip: true

    // Only while it is on the screen, so that a new pill opens at its full width.
    Behavior on width {
      enabled: root.running && !root.reduceMotion
      NumberAnimation { duration: 180; easing.type: Easing.OutCubic }
    }

    Row {
      id: content
      x: 15 * root.unit
      height: parent.height
      spacing: 10 * root.unit

      Rectangle {
        visible: root.bars === "dot"
        anchors.verticalCenter: parent.verticalCenter
        width: 8 * root.unit
        height: width
        radius: width / 2
        color: root.amber
      }

      Item {
        visible: root.bars !== "dot"
        width: 92 * root.unit
        height: parent.height
        Repeater {
          model: 15
          Rectangle {
            required property int index
            x: index * 88.6 / 14 * root.unit
            anchors.verticalCenter: parent.verticalCenter
            width: 3.4 * root.unit
            height: width + root.barHeight(index) * root.unit
            radius: width / 2
            color: root.barColor(index)
          }
        }
      }

      Repeater {
        model: root.items
        Rectangle {
          id: item
          required property var modelData
          readonly property string kind: modelData[0]
          readonly property bool key: kind === "key"
          anchors.verticalCenter: parent.verticalCenter
          width: label.implicitWidth + (key ? 12 * root.unit : 0)
          height: 20 * root.unit
          radius: 5.5 * root.unit
          color: key ? Qt.rgba(1, 1, 1, 0.15) : "transparent"
          Text {
            id: label
            anchors.centerIn: parent
            textFormat: Text.PlainText
            text: item.modelData[1]
            color: item.kind === "dim" ? Qt.rgba(1, 1, 1, 0.66) : item.kind === "rephrase" ? "#c9a6ff" : "white"
            font.family: root.fontFamily
            font.pixelSize: (item.key ? 11 : 13) * root.unit
            font.weight: item.key || item.kind === "rephrase" ? Font.DemiBold : Font.Medium
          }
        }
      }
    }
  }
}
