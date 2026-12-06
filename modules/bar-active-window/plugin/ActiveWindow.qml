// The focused window's title on TWO lines, a clonedFrom copy of Omarchy's own
// omarchy.active-window widget (README.md beside this file has the behaviour
// and the setting; NOTICE carries Omarchy's MIT notice, which every copy of
// its code must). Deltas from the stock widget, and all of them
// (shell/plugins/bar/widgets/ActiveWindow.qml, Omarchy 4.6.0-1):
//   1. the stock character budget laid out on two caption-size lines
//      (lineWidth, wrapMode, maximumLineCount);
//   2. implicitWidth off contentWidth, the widest painted line, so a short
//      title takes only the room it needs (stock: Math.min of maxLabelWidth
//      and implicitWidth, one line);
//   3. source only, same behaviour: the stock widget's two identical close
//      branches (:55-58) merged into one `||`; re-apply it deliberately.
// moduleName stays "omarchy.active-window": built-in ids inside plugin code
// are stable IPC targets, and the manifest's clonedFrom is what maps this
// copy onto them — the rule omarchy-plugin-clone follows.
//
// Refresh, when an Omarchy release changes the widget (the parity test in
// ../test_bar_active_window.py turns red on a box with that release): diff the
// stock file against this one and re-apply the three deltas above.
import QtQuick
import Quickshell.Wayland
import qs.Commons
import qs.Commons as Commons
import qs.Ui

BarWidget {
  id: root
  moduleName: "omarchy.active-window"

  readonly property var toplevel: ToplevelManager.activeToplevel
  readonly property string title: toplevel ? (toplevel.title || toplevel.appId || "") : ""

  // The stock budget is `maxWidth` px of body-size text on one line (README ›
  // Settings). The same number of characters at caption size over two lines
  // needs maxWidth × caption/body ÷ 2 px per line.
  readonly property int maxLabelWidth: Number(setting("maxWidth", 280))
  readonly property bool tooltipHovered: visible && opacity > 0 && mouseArea.containsMouse
  readonly property real lineWidth: Math.max(
    24, Math.round(maxLabelWidth * Style.font.caption / Style.font.body / 2))

  visible: title !== "" && !vertical
  implicitWidth: visible ? Math.ceil(labelText.contentWidth) + Style.spacing.controlPaddingX * 2 : 0
  implicitHeight: barSize

  Behavior on implicitWidth {
    NumberAnimation { duration: Style.duration(180); easing.type: Easing.OutCubic }
  }

  Item {
    anchors.fill: parent
    anchors.leftMargin: Style.space(8)
    anchors.rightMargin: Style.space(8)
    clip: true

    Text {
      id: labelText
      textFormat: Text.PlainText
      anchors.verticalCenter: parent.verticalCenter
      anchors.left: parent.left
      width: root.lineWidth
      text: root.title
      color: root.bar ? root.bar.barForeground : Commons.Color.foreground
      font.family: root.bar ? root.bar.fontFamily : Style.font.family
      font.pixelSize: Style.font.caption
      wrapMode: Text.Wrap
      maximumLineCount: 2
      elide: Text.ElideRight
      opacity: 0.85
    }
  }

  MouseArea {
    id: mouseArea
    anchors.fill: parent
    hoverEnabled: true
    acceptedButtons: Qt.LeftButton | Qt.MiddleButton | Qt.RightButton
    cursorShape: Qt.PointingHandCursor

    onClicked: function(mouse) {
      if (!root.toplevel) return
      if (mouse.button === Qt.MiddleButton || mouse.button === Qt.RightButton) {
        root.toplevel.close()
      } else {
        root.toplevel.activate()
      }
    }
    onEntered: if (root.bar) root.bar.showTooltip(root, root.title)
    onExited: if (root.bar) root.bar.hideTooltip(root)
  }
}
