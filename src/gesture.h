/*
 * SPDX-FileCopyrightText: 2026 LingmoOS Team
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
#pragma once

#include <QObject>
#include <QPoint>
#include <QStringList>

// The drag-and-tap gesture: while a file is being dragged, tapping Shift, Ctrl or
// Alt opens the wheel under the pointer. X11 and Wayland find out in different
// ways (x11gesture.h, waylandgesture.h); the modifiers keep working as copy/move
// in the app under the drag in both.
class DragGesture : public QObject
{
    Q_OBJECT
public:
    explicit DragGesture(QObject *parent = nullptr) : QObject(parent) {}

    virtual bool isValid() const = 0;
    bool dragActive() const { return m_dragActive; }

    // Asks the drag source for its files before the wheel gets the drag; answers with dragFiles()
    virtual void requestDragFiles() {}

    // The wheel just opened under a pointer that may be still: make it get the drag now
    virtual void nudgePointer() = 0;

    // WM_CLASS / app id of the active window, lower case
    virtual QString activeWindowClass() const = 0;

    // Global, logical
    virtual QPoint pointerPosition() const = 0;

    // a tap is a press and release within this time (Settings › Gestures, 300 ms by default)
    void setTapMs(int ms) { m_tapMs = ms; }

Q_SIGNALS:
    void tapped(const QString &key); // "shift", "ctrl", "alt"
    void keyDuringDrag(const QString &key); // "r", "escape", "tab", "1".."9"
    void dragStarted();
    void dragEnded();
    void dragFiles(const QStringList &paths);

protected:
    bool m_dragActive = false;
    int m_tapMs = 300;
};
