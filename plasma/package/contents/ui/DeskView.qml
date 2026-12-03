import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents

// The monitors at their physical sizes and positions, each showing its own crop.
Item {
    id: desk

    property var canvas: [1, 1]
    property var screens: []
    property bool busy: false
    property bool editing: false
    property int selected: -1

    signal select(int index)
    signal move(int index, real dx, real dy)
    property real maximumHeight: Kirigami.Units.gridUnit * 9

    readonly property real bezel: 2
    readonly property real factor: Math.max(0, Math.min((width - 2 * bezel) / canvas[0], (maximumHeight - 2 * bezel) / canvas[1]))

    implicitHeight: Math.ceil(canvas[1] * factor + 2 * bezel)

    Item {
        id: arrangement
        anchors.centerIn: parent
        width: desk.canvas[0] * desk.factor
        height: desk.canvas[1] * desk.factor
        opacity: desk.busy ? 0.55 : 1

        Behavior on opacity {
            NumberAnimation { duration: Kirigami.Units.longDuration; easing.type: Easing.OutCubic }
        }

        Repeater {
            // A count model keeps delegates (and their crossfades) alive across status refreshes.
            model: desk.screens.length

            delegate: Item {
                id: monitor

                required property int index
                readonly property var modelData: desk.screens[index]
                readonly property var rect: modelData.rect
                readonly property real inches: Math.sqrt(rect[2] * rect[2] + rect[3] * rect[3]) / 25.4

                x: rect[0] * desk.factor + mover.delta.x
                y: rect[1] * desk.factor + mover.delta.y
                z: mover.pressed ? 2 : index === desk.selected ? 1 : 0
                width: rect[2] * desk.factor
                height: rect[3] * desk.factor

                Accessible.role: Accessible.Graphic
                Accessible.name: i18nc("@info:tooltip connector and diagonal", "%1, %2″", modelData.name, inches.toFixed(1))

                // Real panels have a dark frame whatever the desktop theme.
                Rectangle {
                    anchors.fill: parent
                    anchors.margins: -desk.bezel
                    radius: desk.bezel + 1
                    color: monitor.index === desk.selected ? Kirigami.Theme.highlightColor : "#16181a"
                }

                // No crop yet: an unlit panel labelled with its connector.
                Rectangle {
                    anchors.fill: parent
                    visible: !monitor.modelData.image
                    color: "#2a2e32"

                    PlasmaComponents.Label {
                        anchors.centerIn: parent
                        width: Math.max(0, parent.width - Kirigami.Units.smallSpacing * 2)
                        horizontalAlignment: Text.AlignHCenter
                        elide: Text.ElideRight
                        font: Kirigami.Theme.smallFont
                        color: Qt.alpha("white", 0.7)
                        text: monitor.modelData.name
                    }
                }

                CrossfadeImage {
                    anchors.fill: parent
                    source: monitor.modelData.image ? "file://" + monitor.modelData.image : ""
                }

                MouseArea {
                    id: mover
                    anchors.fill: parent
                    enabled: desk.editing && !desk.busy
                    cursorShape: pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor

                    property point origin
                    property point delta: Qt.point(0, 0)

                    onPressed: mouse => {
                        origin = mapToItem(desk, mouse.x, mouse.y);
                        desk.select(monitor.index);
                    }
                    onPositionChanged: mouse => {
                        if (!pressed) return;
                        const point = mapToItem(desk, mouse.x, mouse.y);
                        delta = Qt.point(point.x - origin.x, point.y - origin.y);
                    }
                    onReleased: {
                        const dx = delta.x;
                        const dy = delta.y;
                        delta = Qt.point(0, 0);
                        if (desk.factor > 0 && (dx !== 0 || dy !== 0))
                            desk.move(monitor.index, dx / desk.factor, dy / desk.factor);
                    }
                    onCanceled: delta = Qt.point(0, 0)
                }

                HoverHandler { id: hover }

                Rectangle {
                    anchors.left: parent.left
                    anchors.bottom: parent.bottom
                    anchors.margins: Kirigami.Units.smallSpacing
                    width: Math.min(caption.implicitWidth + Kirigami.Units.smallSpacing * 2, monitor.width - Kirigami.Units.smallSpacing * 2)
                    height: caption.implicitHeight + Kirigami.Units.smallSpacing
                    radius: Kirigami.Units.cornerRadius
                    color: Qt.alpha("#16181a", 0.8)
                    opacity: hover.hovered && monitor.modelData.image ? 1 : 0
                    visible: opacity > 0

                    Behavior on opacity {
                        NumberAnimation { duration: Kirigami.Units.shortDuration }
                    }

                    PlasmaComponents.Label {
                        id: caption
                        anchors.centerIn: parent
                        width: Math.min(implicitWidth, parent.width - Kirigami.Units.smallSpacing * 2)
                        elide: Text.ElideRight
                        color: "white"
                        font: Kirigami.Theme.smallFont
                        text: monitor.Accessible.name
                    }
                }
            }
        }
    }

    PlasmaComponents.BusyIndicator {
        anchors.centerIn: parent
        visible: desk.busy
        running: visible
    }
}
