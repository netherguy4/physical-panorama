import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents

ColumnLayout {
    id: editor

    required property var layout
    property bool busy: false
    property string error: ""
    property int selected: 0

    readonly property var initial: layout ? layout.outputs.map(output => ({
        name: output.name, rect: output.physical_position.concat(output.mm)
    })) : []
    property var screens: initial
    readonly property var origin: [
        Math.min(...screens.map(screen => screen.rect[0])),
        Math.min(...screens.map(screen => screen.rect[1]))
    ]
    readonly property var canvas: [
        Math.max(...screens.map(screen => screen.rect[0] + screen.rect[2])) - origin[0],
        Math.max(...screens.map(screen => screen.rect[1] + screen.rect[3])) - origin[1]
    ]

    signal save(var rectangles)
    signal cancel()

    function update(index, rect) {
        const next = screens.slice();
        next[index] = { name: next[index].name, rect: rect };
        screens = next;
    }

    function submit(reset) {
        const rectangles = {};
        for (const screen of screens) rectangles[screen.name] = reset ? null : screen.rect;
        save(rectangles);
    }

    spacing: Kirigami.Units.largeSpacing

    Kirigami.Heading {
        level: 4
        type: Kirigami.Heading.Type.Primary
        text: i18nc("@title", "Monitor Calibration")
    }

    DeskView {
        Layout.fillWidth: true
        canvas: editor.screens.length ? editor.canvas : [1, 1]
        screens: editor.screens.map(screen => ({
            name: screen.name,
            rect: [screen.rect[0] - editor.origin[0], screen.rect[1] - editor.origin[1], screen.rect[2], screen.rect[3]]
        }))
        editing: true
        busy: editor.busy
        selected: editor.selected
        onSelect: index => {
            monitorPicker.forceActiveFocus();
            editor.selected = index;
        }
        onMove: (index, dx, dy) => {
            const rect = editor.screens[index].rect.slice();
            rect[0] = Math.round((rect[0] + dx) * 100) / 100;
            rect[1] = Math.round((rect[1] + dy) * 100) / 100;
            editor.update(index, rect);
        }
    }

    PlasmaComponents.ComboBox {
        id: monitorPicker
        Layout.fillWidth: true
        enabled: !editor.busy
        model: editor.initial.map(screen => screen.name)
        currentIndex: editor.selected
        Accessible.name: i18nc("@label:listbox", "Monitor")
        onActivated: index => editor.selected = index
    }

    PlasmaComponents.Label {
        Layout.fillWidth: true
        wrapMode: Text.WordWrap
        text: i18n("Drag the monitors to match your desk. Measure the visible screen area, excluding the bezel.")
    }

    GridLayout {
        Layout.fillWidth: true
        columns: 2
        enabled: !editor.busy

        Repeater {
            id: fields
            model: [
                i18nc("@label:textbox", "Left (mm)"), i18nc("@label:textbox", "Top (mm)"),
                i18nc("@label:textbox", "Width (mm)"), i18nc("@label:textbox", "Height (mm)")
            ]

            delegate: ColumnLayout {
                required property int index
                required property string modelData
                readonly property alias acceptable: field.acceptableInput
                Layout.fillWidth: true
                Layout.preferredWidth: 1
                spacing: Kirigami.Units.smallSpacing

                PlasmaComponents.Label { text: parent.modelData }
                PlasmaComponents.TextField {
                    id: field
                    readonly property int coordinate: parent.index
                    Layout.fillWidth: true
                    Accessible.name: parent.modelData
                    inputMethodHints: Qt.ImhFormattedNumbersOnly
                    validator: DoubleValidator {
                        bottom: field.coordinate < 2 ? -Infinity : 0.01
                        decimals: 2
                        notation: DoubleValidator.StandardNotation
                    }
                    Binding on text {
                        when: !field.activeFocus
                        restoreMode: Binding.RestoreNone
                        value: editor.screens.length
                            ? Number(editor.screens[editor.selected].rect[field.coordinate]).toLocaleString(Qt.locale(), "f", 2) : ""
                    }
                    onTextEdited: {
                        if (!acceptableInput) return;
                        const rect = editor.screens[editor.selected].rect.slice();
                        rect[coordinate] = Number.fromLocaleString(Qt.locale(), text);
                        editor.update(editor.selected, rect);
                    }
                }
            }
        }
    }

    Kirigami.InlineMessage {
        Layout.fillWidth: true
        visible: editor.error !== ""
        type: Kirigami.MessageType.Error
        text: editor.error
    }

    RowLayout {
        Layout.fillWidth: true
        enabled: !editor.busy

        PlasmaComponents.Button {
            flat: true
            text: i18nc("@action:button", "Use Detected Layout")
            onClicked: editor.submit(true)
        }

        Item { Layout.fillWidth: true }

        PlasmaComponents.Button {
            text: i18nc("@action:button", "Cancel")
            onClicked: editor.cancel()
        }

        PlasmaComponents.Button {
            text: i18nc("@action:button", "Apply")
            enabled: editor.screens !== editor.initial
                && Array.from({ length: fields.count }, (_, index) => fields.itemAt(index)).every(field => field && field.acceptable)
            onClicked: editor.submit(false)
        }
    }
}
