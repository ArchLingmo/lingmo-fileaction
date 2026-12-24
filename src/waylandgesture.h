/*
 * SPDX-FileCopyrightText: 2026 LingmoOS Team
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
#pragma once

#include "gesture.h"

// Wayland: only the compositor sees drags and keys that belong to other apps.
// KWin's lingmo_draggesture plugin (lingmo-kwin-plugins) reports them on the
// session bus, only while something is being dragged. The files come with the
// drag itself when it enters the wheel.
class WaylandDragGesture : public DragGesture
{
    Q_OBJECT
public:
    explicit WaylandDragGesture(QObject *parent = nullptr);

    // false: the plugin isn't loaded (KWin was updated and it wasn't rebuilt, or another compositor)
    bool isValid() const override { return m_valid; }
    void nudgePointer() override;
    QString activeWindowClass() const override;
    QPoint pointerPosition() const override;

private Q_SLOTS:
    void onDragStarted();
    void onDragEnded(bool dropped);
    void onTapped(const QString &key, int held, int x, int y);
    void onKey(const QString &key);

private:
    QVariantMap context() const;

    bool m_valid = false;
};
