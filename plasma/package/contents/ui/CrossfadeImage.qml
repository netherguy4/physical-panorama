import QtQuick
import org.kde.kirigami as Kirigami

// Keeps the old crop visible until the new one has decoded, then fades it in.
Item {
    id: fader

    property url source
    property Image current: first

    function show(image) {
        if (image === current || image.source.toString() !== source.toString()) return;
        image.z = 1;
        current.z = 0;
        fade.target = image;
        current = image;
        fade.restart();
    }

    onSourceChanged: {
        if (source.toString() === "") {
            first.source = "";
            second.source = "";
            first.opacity = 1;
            current = first;
            return;
        }
        const next = current === first ? second : first;
        next.opacity = 0;
        next.source = source;
        if (next.status === Image.Ready) show(next);
    }

    NumberAnimation {
        id: fade
        property: "opacity"
        from: 0
        to: 1
        duration: Kirigami.Units.veryLongDuration
        easing.type: Easing.OutCubic
    }

    Image {
        id: first
        anchors.fill: parent
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
        cache: false
        sourceSize: Qt.size(Math.ceil(width * Screen.devicePixelRatio), Math.ceil(height * Screen.devicePixelRatio))
        onStatusChanged: if (status === Image.Ready) fader.show(first)
    }

    Image {
        id: second
        anchors.fill: parent
        opacity: 0
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
        cache: false
        sourceSize: first.sourceSize
        onStatusChanged: if (status === Image.Ready) fader.show(second)
    }
}
