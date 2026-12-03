import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.components as PlasmaComponents
import org.kde.plasma.extras as PlasmaExtras
import org.kde.plasma.plasma5support as P5Support
import org.kde.kirigami as Kirigami

PlasmoidItem {
    id: root

    // The CLI owns configuration, geometry and wallpaper state.
    readonly property string cli: '"$HOME/.local/bin/physical-panorama"'
    readonly property var presets: [5, 15, 30, 60]

    property var status: null
    property var monitorLayout: null
    property string raw: ""         // last status line; unchanged polls keep bindings and crops untouched
    property var running: null      // operation in flight: {args, read}
    property var queue: []
    property string error: ""
    property var failed: null       // the action Retry repeats; null retries the status read
    property bool slow: false

    readonly property bool idle: running === null || running.read
    readonly property bool hasImages: status !== null && status.eligible > 0
    readonly property string mode: status === null ? ""
        : status.slideshow ? i18np("Slideshow: every %1 minute", "Slideshow: every %1 minutes", status.interval)
        : i18n("Slideshow paused")

    function quote(text) {
        return "'" + String(text).replace(/'/g, "'\\''") + "'";
    }

    function run(args) {
        queue = queue.concat([{ args: args, read: args[0] === "status" }]);
        next();
    }

    function refresh() {
        if (running === null && queue.length === 0) run(["status", "--json"]);
    }

    function next() {
        if (running !== null || queue.length === 0) return;
        running = queue[0];
        queue = queue.slice(1);
        const read = "timeout 10 " + cli + " status --json";
        const command = cli + " " + running.args.map(quote).join(" ");
        const action = running.args[0];
        executable.connectSource(running.read ? read
            : action === "layout" ? "timeout 15 " + command
            : action === "calibrate" ? "timeout 120 " + command
            : "timeout 120 " + command + " >/dev/null && " + read);
        slowTimer.restart();
    }

    function finished(code, stdout, stderr) {
        const operation = running;
        running = null;
        slow = false;
        if (code === 0) {
            try {
                if (operation.args[0] === "layout") {
                    monitorLayout = JSON.parse(stdout);
                } else if (operation.args[0] === "calibrate") {
                    monitorLayout = null;
                    refresh();
                } else {
                    const line = stdout.trim().split("\n").pop();
                    if (line !== raw) {
                        status = JSON.parse(line);
                        raw = line;
                    }
                }
                // Background reads keep an action's failure visible until Retry or another action.
                if (!operation.read || failed === null) {
                    error = "";
                    failed = null;
                }
            } catch (e) {
                error = i18n("Unreadable status from physical-panorama: %1", e.message);
                failed = null;
            }
        } else if (!operation.read || failed === null) {
            const reason = stderr.trim().split("\n").filter(line => line.trim() !== "").pop();
            error = code === 124 ? i18n("physical-panorama did not answer in time.")
                : code === 127 ? i18n("physical-panorama is not installed in ~/.local/bin.")
                : reason || i18n("physical-panorama exited with code %1.", code);
            failed = operation.read ? null : operation.args;
        }
        next();
    }

    function step(forward) {
        if (!idle || status === null || monitorLayout !== null) return;
        if (forward ? hasImages : status.can_previous) run([forward ? "next" : "previous"]);
    }

    function groupLabel(id) {
        return id === "all" ? i18nc("@item:inlistbox every image group", "All") : id;
    }

    function minutes(n) {
        return i18np("%1 minute", "%1 minutes", n);
    }

    P5Support.DataSource {
        id: executable
        engine: "executable"
        onNewData: (source, data) => {
            disconnectSource(source);
            root.finished(data["exit code"], data.stdout, data.stderr);
        }
    }

    Timer {
        id: slowTimer
        interval: 2000
        onTriggered: root.slow = root.running !== null && !root.running.read
    }

    Timer {
        interval: 5000
        repeat: true
        running: root.expanded
        triggeredOnStart: true
        onTriggered: root.refresh()
    }

    Component.onCompleted: refresh()

    Plasmoid.icon: Qt.resolvedUrl("../icons/panorama.svg")
    toolTipMainText: status && status.active && status.title ? status.title : i18n("Physical Panorama")
    toolTipSubText: status === null ? "" : mode + "\n" + i18n("Scroll or middle-click to switch")
    toolTipTextFormat: Text.PlainText

    compactRepresentation: MouseArea {
        id: compact

        property int wheel: 0

        hoverEnabled: true
        acceptedButtons: Qt.LeftButton | Qt.MiddleButton
        activeFocusOnTab: true
        Accessible.name: root.toolTipMainText
        Accessible.description: root.toolTipSubText
        Accessible.role: Accessible.Button
        Accessible.onPressAction: root.expanded = !root.expanded
        Keys.onPressed: event => {
            if ([Qt.Key_Space, Qt.Key_Enter, Qt.Key_Return, Qt.Key_Select].includes(event.key)) {
                root.expanded = !root.expanded;
                event.accepted = true;
            }
        }

        onClicked: mouse => {
            if (mouse.button === Qt.MiddleButton) root.step(true);
            else root.expanded = !root.expanded;
        }
        onWheel: event => {
            wheel += event.angleDelta.y;
            // One switch per notch; notches while an image renders are dropped, not queued.
            if (Math.abs(wheel) >= 120) {
                root.step(wheel < 0);
                wheel = 0;
            }
        }

        Kirigami.Icon {
            anchors.fill: parent
            source: Plasmoid.icon
            isMask: true
            color: Kirigami.Theme.textColor
            active: compact.containsMouse
            opacity: root.idle ? 1 : 0.5
        }

        PlasmaComponents.BusyIndicator {
            anchors.centerIn: parent
            width: Math.min(parent.width, parent.height) * 0.8
            height: width
            visible: !root.idle
            running: visible
        }
    }

    fullRepresentation: ColumnLayout {
        Layout.preferredWidth: Kirigami.Units.gridUnit * 22
        Layout.minimumWidth: Kirigami.Units.gridUnit * 18
        Layout.preferredHeight: implicitHeight
        Layout.minimumHeight: implicitHeight
        Layout.maximumHeight: implicitHeight
        spacing: Kirigami.Units.largeSpacing

        Loader {
            active: root.monitorLayout !== null
            visible: active
            Layout.fillWidth: true
            sourceComponent: MonitorEditor {
                layout: root.monitorLayout
                busy: !root.idle
                error: root.failed !== null ? root.error : ""
                onSave: rectangles => root.run(["calibrate", "--monitors", JSON.stringify(rectangles)])
                onCancel: {
                    root.monitorLayout = null;
                    root.error = "";
                    root.failed = null;
                    root.refresh();
                }
            }
        }

        ColumnLayout {
            visible: root.monitorLayout === null
            Layout.fillWidth: true
            spacing: Kirigami.Units.largeSpacing

            // Loading or a failed first read: nothing else is known yet.
            PlasmaComponents.BusyIndicator {
                visible: root.status === null && root.error === ""
                running: visible
                Layout.alignment: Qt.AlignHCenter
                Layout.margins: Kirigami.Units.gridUnit
                Accessible.name: i18n("Reading panorama status…")
            }

            PlasmaExtras.PlaceholderMessage {
                visible: root.status === null && root.error !== ""
                Layout.fillWidth: true
                Layout.margins: Kirigami.Units.largeSpacing
                iconName: "dialog-error"
                text: i18n("Could not read panorama status")
                explanation: root.error
                helpfulAction: QQC2.Action {
                    icon.name: "view-refresh"
                    text: i18n("Retry")
                    enabled: root.running === null
                    onTriggered: root.run(root.failed || ["status", "--json"])
                }
            }

            DeskView {
                visible: root.status !== null && root.status.screens.length > 0
                Layout.fillWidth: true
                canvas: root.status ? root.status.canvas : [1, 1]
                screens: root.status ? root.status.screens : []
                busy: !root.idle
            }

            ColumnLayout {
                visible: root.status !== null
                Layout.fillWidth: true
                spacing: Kirigami.Units.smallSpacing

                Kirigami.Heading {
                    Layout.fillWidth: true
                    level: 4
                    type: Kirigami.Heading.Type.Primary
                    wrapMode: Text.Wrap
                    maximumLineCount: 2
                    elide: Text.ElideRight
                    text: !root.status ? "" : !root.status.active ? i18n("No panorama applied")
                        : root.status.title || i18n("Untitled image")
                }
                PlasmaComponents.Label {
                    visible: root.hasImages
                    Layout.fillWidth: true
                    font: Kirigami.Theme.smallFont
                    opacity: 0.7
                    elide: Text.ElideRight
                    text: root.hasImages ? i18np("%1 image fits these monitors", "%1 images fit these monitors", root.status.eligible) : ""
                }
            }

            RowLayout {
                visible: root.status !== null
                Layout.fillWidth: true
                spacing: Kirigami.Units.smallSpacing

                PlasmaComponents.Button {
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    icon.name: "media-skip-backward"
                    text: i18nc("@action:button previous panorama", "Previous")
                    enabled: root.idle && root.status !== null && root.status.can_previous
                    onClicked: root.step(false)
                }
                PlasmaComponents.Button {
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    readonly property bool playing: root.status !== null && root.status.slideshow
                    icon.name: playing ? "media-playback-pause" : "media-playback-start"
                    text: playing ? i18nc("@action:button stop the slideshow", "Pause")
                                  : i18nc("@action:button start the slideshow", "Start")
                    enabled: root.idle && (root.hasImages || playing)
                    onClicked: root.run(playing ? ["static"] : ["slideshow", "--interval", root.status.interval])
                }
                PlasmaComponents.Button {
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    icon.name: "media-skip-forward"
                    text: i18nc("@action:button next panorama", "Next")
                    enabled: root.idle && root.hasImages
                    onClicked: root.step(true)
                }
            }

            PlasmaComponents.Label {
                visible: root.slow
                Layout.fillWidth: true
                wrapMode: Text.Wrap
                font: Kirigami.Theme.smallFont
                opacity: 0.7
                text: i18n("Preparing a new image can take up to two minutes.")
            }

            Kirigami.InlineMessage {
                Layout.fillWidth: true
                visible: root.status !== null && root.error !== ""
                type: Kirigami.MessageType.Error
                text: root.failed !== null ? i18n("The change was not applied: %1", root.error)
                                           : i18n("Could not read panorama status: %1", root.error)
                actions: Kirigami.Action {
                    icon.name: "view-refresh"
                    text: i18n("Retry")
                    enabled: root.idle
                    onTriggered: root.run(root.failed || ["status", "--json"])
                }
            }

            Kirigami.InlineMessage {
                Layout.fillWidth: true
                visible: root.status !== null && !root.hasImages && root.error === ""
                type: Kirigami.MessageType.Information
                text: i18n("No image in this group fits the current monitor layout. Choose another group.")
            }

            Kirigami.Separator {
                visible: root.status !== null
                Layout.fillWidth: true
            }

            GridLayout {
                visible: root.status !== null
                Layout.fillWidth: true
                columns: 2
                columnSpacing: Kirigami.Units.largeSpacing
                rowSpacing: Kirigami.Units.smallSpacing

                PlasmaComponents.Label {
                    Layout.alignment: Qt.AlignRight
                    text: i18nc("@label:listbox image group", "Group:")
                }
                PlasmaComponents.ComboBox {
                    id: groups
                    Layout.fillWidth: true
                    readonly property var entries: {
                        if (!root.status) return [];
                        const list = root.status.groups.slice();
                        if (!list.some(group => group.id === root.status.group)) list.push({ id: root.status.group, count: 0 });
                        return list.map(group => ({ id: group.id, text: i18nc("@item:inlistbox group name and image count", "%1 (%2)", root.groupLabel(group.id), group.count) }));
                    }
                    model: entries
                    textRole: "text"
                    valueRole: "id"
                    currentIndex: root.status ? entries.findIndex(entry => entry.id === root.status.group) : -1
                    Accessible.name: i18nc("@label:listbox image group", "Group")
                    onActivated: index => {
                        if (entries[index].id !== root.status.group) root.run(["configure", "--group", entries[index].id]);
                    }
                }

                PlasmaComponents.Label {
                    Layout.alignment: Qt.AlignRight
                    text: i18nc("@label:listbox slideshow interval", "Interval:")
                }
                PlasmaComponents.ComboBox {
                    Layout.fillWidth: true
                    readonly property var values: {
                        if (!root.status) return root.presets;
                        return root.presets.includes(root.status.interval) ? root.presets
                            : root.presets.concat([root.status.interval]).sort((a, b) => a - b);
                    }
                    model: values.map(n => root.minutes(n))
                    currentIndex: root.status ? values.indexOf(root.status.interval) : -1
                    Accessible.name: i18nc("@label:listbox slideshow interval", "Interval")
                    onActivated: index => {
                        if (values[index] !== root.status.interval) root.run(["configure", "--interval", values[index]]);
                    }
                }
            }

            PlasmaComponents.Button {
                Layout.alignment: Qt.AlignLeft
                flat: true
                icon.name: "preferences-desktop-display"
                text: i18nc("@action:button", "Calibrate Monitors…")
                enabled: root.idle
                onClicked: root.run(["layout"])
            }

            PlasmaComponents.Button {
                visible: root.status !== null && root.status.login_screen === false
                Layout.alignment: Qt.AlignLeft
                flat: true
                icon.name: "system-lock-screen"
                text: i18nc("@action:button", "Show on Login Screen…")
                enabled: root.idle
                QQC2.ToolTip.text: i18n("Asks for the administrator password once.")
                QQC2.ToolTip.visible: hovered
                QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
                onClicked: root.run(["login-screen"])
            }
        }
    }
}
