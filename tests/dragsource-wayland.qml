// The drag source for wayland-e2e.sh: the whole screen, the tile in the middle
// (a Wayland client can't choose its place, so fullscreen makes the coordinates known).
import QtQuick
import QtQuick.Window

Window {
    visibility: Window.FullScreen
    visible: true
    color: "#dfe6f2"
    title: "drag source"

    Rectangle {
        id: tile
        anchors.centerIn: parent
        width: 140; height: 100
        radius: 10
        color: "#2463eb"
        Text { anchors.centerIn: parent; color: "white"; text: "photo.png" }

        Drag.dragType: Drag.Automatic
        Drag.supportedActions: Qt.CopyAction | Qt.MoveAction
        Drag.proposedAction: Qt.CopyAction
        Drag.mimeData: ({ "text/uri-list": Qt.application.arguments[Qt.application.arguments.length - 1] + "\r\n" })
        Drag.active: area.drag.active
        Drag.onDragFinished: (action) => console.log("drag finished, action", action)

        MouseArea {
            id: area
            anchors.fill: parent
            drag.target: ghost
            drag.threshold: 4
        }
    }
    Item { id: ghost }
}
